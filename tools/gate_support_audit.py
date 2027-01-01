#!/usr/bin/env python3
"""gate_support_audit.py -- syntactic evidence-field overlap of CI gates.

This is a read-only, deliberately modest audit.  It parses the named steps of
.github/workflows/backend-gate.yml, finds the repository scripts each step
invokes, and records which predefined evidence-field tokens appear in those
scripts' source.  It is therefore a syntactic support proxy, not a proof that
two gates are semantically dependent, and not a replacement for the declared
correlation matrix in tools/gate_correlation_audit.py.

Use it to expose gates that read exactly the same evidence fields, or features
that no gate reads.  No credit, row, receipt, or workflow is changed.

Usage:
  python tools/gate_support_audit.py --root . --write
  python tools/gate_support_audit.py --root . --check
  python tools/gate_support_audit.py --selftest
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict

from coverage_moment_audit import audit_coverage


WORKFLOW_REL = ".github/workflows/backend-gate.yml"
REPORT_REL = "data/gate-support-audit.json"
SCHEMA = "aml-gate-support-audit/v1"

# Feature vocabulary is intentionally explicit and small.  A token only says
# "this script's source mentions this field name"; it does not assert the field
# is consumed correctly on every path.
FEATURES = [
    ("row_id", ["row_id"]),
    ("slot_id", ["slot_id"]),
    ("task_id", ["task_id"]),
    ("class_id_version", ["class_id", "class_version"]),
    ("actor", ["actor"]),
    ("origin_json", ["origin.json"]),
    ("source_anchor", ["source_anchor"]),
    ("acceptance_sha256", ["acceptance_sha256"]),
    ("expected_output", ["expected_output"]),
    ("output_digest", ["sha256_output", "stdout_sha256", "stderr_sha256"]),
    ("script_digest", ["script_sha256", "pinned_sha256", "checker_sha256"]),
    ("evidence_digest", ["sha256_evidence", "evidence_sha256"]),
    ("receipt", ["receipt"]),
    ("run_proof", ["run-proof", "run_proof"]),
    ("probe_spec", ["probe_spec"]),
    ("probe_receipt", ["probe_receipt", "probe-receipt"]),
    ("decay_event", ["decay-event", "decay_event"]),
    ("window_w", ["window_w"]),
    ("threshold_q", ["threshold_q", "success_threshold"]),
    ("cost_cap", ["cost_cap"]),
    ("incorporate_commit", ["incorporate_commit"]),
    ("thanks_reason_code", ["reason_code"]),
    ("suggestion_fingerprint", ["suggestion_id", "fingerprint"]),
    ("ledger_row", ["rows/"]),
    ("class_assignment", ["task_assignments", "decay-classes"]),
    ("gate_registry", ["gate_registry", "gate-registry"]),
    ("score_credit", ["credit", "leaderboard"]),
]

SCRIPT_RE = re.compile(r"(?<![\w./-])((?:tools|checker)/[\w./-]+\.py)\b")
NAME_RE = re.compile(r"^\s*-\s+name:\s*(.+?)\s*$")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def extract_steps(text):
    lines = text.splitlines()
    hits = []
    for i, line in enumerate(lines):
        m = NAME_RE.match(line)
        if m and line.startswith("      "):
            hits.append((i, m.group(1)))
    steps = []
    for idx, (start, name) in enumerate(hits):
        end = hits[idx + 1][0] if idx + 1 < len(hits) else len(lines)
        chunk = "\n".join(lines[start:end])
        scripts = sorted(set(SCRIPT_RE.findall(chunk)))
        steps.append({
            "name": name,
            "scripts": scripts,
            "informational": "continue-on-error: true" in chunk,
        })
    return steps


def feature_set_for(texts):
    low = "\n".join(texts).lower()
    out = set()
    for feat, aliases in FEATURES:
        if any(a.lower() in low for a in aliases):
            out.add(feat)
    return out


def gf2_rank(rows, ncols):
    basis = {}
    for row in rows:
        vec = row
        while vec:
            pivot = vec.bit_length() - 1
            if pivot in basis:
                vec ^= basis[pivot]
            else:
                basis[pivot] = vec
                break
    return len(basis)


def build_report(root):
    wf_path = os.path.join(root, WORKFLOW_REL)
    with open(wf_path, encoding="utf-8") as f:
        wf_text = f.read()
    steps = extract_steps(wf_text)
    feat_index = {name: i for i, (name, _) in enumerate(FEATURES)}
    gates = []
    scripts_used = {}
    missing_scripts = []
    for st in steps:
        texts = []
        hashes = {}
        for rel in st["scripts"]:
            p = os.path.join(root, rel)
            if not os.path.exists(p):
                missing_scripts.append({"gate": st["name"], "script": rel})
                continue
            b = open(p, "rb").read()
            scripts_used[rel] = sha256_bytes(b)
            hashes[rel] = scripts_used[rel]
            texts.append(b.decode("utf-8", "replace"))
        if not st["scripts"]:
            continue
        feats = sorted(feature_set_for(texts))
        gates.append({
            "name": st["name"],
            "scripts": st["scripts"],
            "script_sha256": hashes,
            "informational": st["informational"],
            "features": feats,
            "feature_count": len(feats),
        })

    groups = defaultdict(list)
    for g in gates:
        if g["features"]:
            groups[tuple(g["features"])].append(g["name"])
    duplicates = [
        {"features": list(fs), "gates": names, "count": len(names)}
        for fs, names in groups.items() if len(names) > 1
    ]
    duplicates.sort(key=lambda x: (-x["count"], x["features"]))

    pairs = []
    for i in range(len(gates)):
        a = set(gates[i]["features"])
        if not a:
            continue
        for j in range(i + 1, len(gates)):
            b = set(gates[j]["features"])
            if not b:
                continue
            inter = a & b
            union = a | b
            jac = len(inter) / float(len(union)) if union else 0.0
            pairs.append({
                "a": gates[i]["name"],
                "b": gates[j]["name"],
                "jaccard": round(jac, 4),
                "shared_count": len(inter),
                "shared": sorted(inter),
            })
    pairs.sort(key=lambda x: (-x["jaccard"], -x["shared_count"], x["a"], x["b"]))

    feature_usage = Counter()
    for g in gates:
        feature_usage.update(g["features"])
    vectors = []
    for g in gates:
        vec = 0
        for f in g["features"]:
            vec |= 1 << feat_index[f]
        vectors.append(vec)

    report = {
        "schema": SCHEMA,
        "derived_only": True,
        "sources": {
            WORKFLOW_REL: sha256_bytes(wf_text.encode("utf-8")),
            "scripts": dict(sorted(scripts_used.items())),
        },
        "definition": {
            "proxy": "script source contains at least one alias token for the field",
            "not_a_proof": "syntactic presence is not semantic consumption or independence",
            "complement": "declared family correlation lives in data/gate-reliability.json",
            "mutates_credit": False,
        },
        "feature_vocabulary": {name: aliases for name, aliases in FEATURES},
        "summary": {
            "named_steps": len([s for s in steps]),
            "script_steps": len(gates),
            "informational_script_steps": sum(1 for g in gates if g["informational"]),
            "featureless_script_steps": sum(1 for g in gates if not g["features"]),
            "distinct_scripts": len(scripts_used),
            "distinct_nonempty_signatures": len(groups),
            "duplicate_signature_groups": len(duplicates),
            "support_span_dimension_gf2": gf2_rank(vectors, len(FEATURES)),
            "features_never_seen": sorted(set(feat_index) - set(feature_usage)),
        },
        "feature_usage": dict(sorted(feature_usage.items())),
        "coverage_moments": audit_coverage(
            sorted(feat_index.keys()),
            [g["features"] for g in gates],
        ),
        "duplicate_signature_groups": duplicates,
        "pairwise_overlap_top": pairs[:15],
        "missing_scripts": missing_scripts,
        "gates": gates,
    }
    return report


def canonical_bytes(report):
    return (json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode("utf-8")


def run_selftest():
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, ".github", "workflows"))
        os.makedirs(os.path.join(td, "tools"))
        with open(os.path.join(td, "tools", "a.py"), "w", encoding="utf-8") as f:
            f.write("x = 'row_id stdout_sha256'\n")
        with open(os.path.join(td, "tools", "b.py"), "w", encoding="utf-8") as f:
            f.write("y = 'row_id stdout_sha256'\n")
        with open(os.path.join(td, "tools", "c.py"), "w", encoding="utf-8") as f:
            f.write("z = 'row_id probe_spec'\n")
        wf = """name: t
jobs:
  j:
    steps:
      - name: one
        run: python tools/a.py
      - name: two
        run: python tools/b.py
      - name: three
        run: python tools/c.py
        continue-on-error: true
"""
        with open(os.path.join(td, ".github", "workflows", "backend-gate.yml"), "w", encoding="utf-8") as f:
            f.write(wf)
        rep = build_report(td)
        assert rep["summary"]["script_steps"] == 3, rep["summary"]
        assert rep["summary"]["duplicate_signature_groups"] == 1, rep["duplicate_signature_groups"]
        assert rep["summary"]["informational_script_steps"] == 1
        assert rep["summary"]["support_span_dimension_gf2"] == 2, rep["summary"]
        assert rep["summary"]["featureless_script_steps"] == 0
        assert canonical_bytes(rep) == canonical_bytes(build_report(td))
    print("GATE_SUPPORT_SELFTEST PASS")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return run_selftest()
    rep = build_report(args.root)
    out = canonical_bytes(rep)
    target = os.path.join(args.root, REPORT_REL)
    if args.write:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as f:
            f.write(out)
        print("GATE_SUPPORT WROTE %s gates=%d duplicate_groups=%d span_gf2=%d" % (
            REPORT_REL, rep["summary"]["script_steps"],
            rep["summary"]["duplicate_signature_groups"],
            rep["summary"]["support_span_dimension_gf2"]))
        return 0
    if args.check:
        if not os.path.exists(target):
            print("GATE_SUPPORT FAIL missing %s" % REPORT_REL, file=sys.stderr)
            return 1
        if open(target, "rb").read() != out:
            print("GATE_SUPPORT FAIL committed report differs; run --write", file=sys.stderr)
            return 1
        print("GATE_SUPPORT PASS gates=%d duplicate_groups=%d span_gf2=%d" % (
            rep["summary"]["script_steps"],
            rep["summary"]["duplicate_signature_groups"],
            rep["summary"]["support_span_dimension_gf2"]))
        return 0
    sys.stdout.write(out.decode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
