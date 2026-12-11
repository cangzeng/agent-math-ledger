"""Where did the expected answer come from?

An ADMISSIBLE card is a promise: run this, see that. The promise is only worth
what the *that* is worth. A command that exits 0 printing a phrase the author
invented passes every mechanical check and proves nothing.

So a slot carrying expected_output must also carry expected_output_provenance:

    {"source": "corpus" | "derivation" | "observed_stdout" | "registrar",
     "ref":    "<repo-relative path>|<repo path>#<task_id>",
     "quote":  "<verbatim excerpt; required when source=corpus>",
     "sha256_output":   "<sha256 of the expected_output string>",
     "sha256_evidence": "<sha256 of quote | of ref file | of the run-proof entry>",
     "note":   "<one line, optional>"}

Tiers:
  strict  corpus, derivation, registrar  -- the value has an external referent
  weak    observed_stdout                -- reproducible, but the phrase is the
                                            author's own; proves nothing about truth

Weak is a legal resting place, not a passing grade: it is a work order (replace
the template with a concrete value and cite it), never a closure.
"""
import hashlib, json, os

SOURCES = ('corpus', 'derivation', 'observed_stdout', 'registrar')
STRICT = ('corpus', 'derivation', 'registrar')


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_text(s):
    return hashlib.sha256((s or '').encode('utf-8')).hexdigest()


def _read(root, rel):
    p = os.path.join(root, rel.replace('/', os.sep))
    if not os.path.isfile(p):
        return None
    return open(p, 'rb').read()


def check(root, slot, expected_output, task_id, proofs=None):
    """-> (ok, reason, tier). ok=False means the card must not be ADMISSIBLE."""
    p = slot.get('expected_output_provenance')
    if not isinstance(p, dict):
        return (False, 'expected_output has no provenance: a phrase the author invented is not an answer', None)
    src = p.get('source')
    if src not in SOURCES:
        return (False, 'provenance source %r is not one of %s' % (src, ', '.join(SOURCES)), None)
    tier = 'strict' if src in STRICT else 'weak'
    if p.get('sha256_output') != sha256_text(expected_output):
        return (False, 'expected_output drifted from its provenance (sha256_output mismatch)', tier)
    ref = (p.get('ref') or '').strip()
    if not ref:
        return (False, 'provenance has no ref', tier)

    if src == 'corpus':
        quote = p.get('quote') or ''
        if not quote:
            return (False, 'corpus provenance without a verbatim quote', tier)
        if p.get('sha256_evidence') != sha256_text(quote):
            return (False, 'corpus provenance: sha256_evidence is not the sha of the quote', tier)
        body = _read(root, ref.split('#')[0])
        if body is None:
            return (False, 'corpus provenance points at a file that is not in this tree: %s' % ref, tier)
        if quote.encode('utf-8') not in body:
            return (False, 'corpus provenance: quote does not occur verbatim in %s' % ref, tier)

    elif src == 'derivation':
        body = _read(root, ref.split('#')[0])
        if body is None:
            return (False, 'derivation provenance points at a script not in this tree: %s' % ref, tier)
        if p.get('sha256_evidence') != sha256_bytes(body):
            return (False, 'derivation provenance: sha256_evidence is not the sha of %s (script changed)' % ref, tier)

    elif src == 'observed_stdout':
        ent_ref = ref.split('#')[-1]
        if ent_ref != task_id:
            return (False, 'observed_stdout provenance must name its own task_id (%s != %s)' % (ent_ref, task_id), tier)
        pr = (proofs or {}).get(task_id) or {}
        if not pr:
            return (False, 'observed_stdout provenance but no run-proof entry for %s' % task_id, tier)
        if pr.get('exit_code') != 0:
            return (False, 'observed_stdout provenance but the recorded run did not exit 0', tier)
        if p.get('sha256_evidence') != sha256_text(json.dumps(pr, sort_keys=True, ensure_ascii=False)):
            return (False, 'observed_stdout provenance: sha256_evidence does not match the run-proof entry', tier)

    else:  # registrar
        if not p.get('note'):
            return (False, 'registrar provenance needs a note naming who ratified it and where', tier)

    return (True, None, tier)
