#!/usr/bin/env python3
"""Deterministic gate for Program containers (aml-program/v1).

PC1  schema, program_id uniqueness, status enum
PC2  referenced rows exist; active/proposed rows are non-terminal; target statement pin matches
PC3  ACTIVE programs require every prophecy_rows entry to have a frozen window
PC4  non-empty compute_rows must each have a parseable coverage denominator (docs/COMPUTE-<row>.md)
PC5  appointed arbiter fingerprint must be an active ed25519 key in data/keys-registry.json
PC6  stop_loss must be structured and every kill_if metric must be in METRIC_REGISTRY

A program is a cross-ledger reference container only.  Passing this gate changes
nothing: no row state, closure_allowed, credit, demand, official shard, reservation
or CP pricing is touched.  Activation and state transitions require registrar merge.

Exit codes: 0 = PASS, 1 = REFUSED by PC1..PC6, 2 = PC0 (unreadable / invalid JSON).
No assert is used; the checker behaves identically under python -O.
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

SCHEMA = "aml-program/v1"
JUDGE_SCHEMA = "aml-program-judge/v1"
PROGRAM_ID_RE = re.compile(r"^PROG-\d{4}-\d{4}$")
ROW_ID_RE = re.compile(r"^(?:ROW-\d{4}-\d{4}|PHY-\d{4}|FAL-\d{4})$")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

STATUSES = ("PROPOSED", "ACTIVE", "SUSPENDED", "CLOSED")
LEDGERS = ("math", "physics", "falsification")
PREFIX_TO_LEDGER = (
    ("ROW-", "math"),
    ("PHY-", "physics"),
    ("FAL-", "falsification"),
)
TERMINAL_STATES = {
    "math": frozenset(("VERIFIED", "FALSIFIED", "CLOSED")),
    "physics": frozenset(("VERIFIED", "FALSIFIED", "CLOSED")),
    "falsification": frozenset(("SURVIVED", "FALSIFIED", "CLOSED")),
}
OPS = ("<", "<=", ">", ">=", "==", "!=")
# Frozen metric registry: a kill_if expression may only name an entry here.
METRIC_REGISTRY = {
    "method_receipts": {
        "unit": "count",
        "source": "submissions/<row>/method-*/METHOD.md (method receipts linked to program rows)",
        "window_semantics": "receipt as_of_ts within [now - window_days, now]",
    },
    "new_official_shards": {
        "unit": "count",
        "source": "docs/COMPUTE-<row>.md official shard table (shard ids added after program registered_at)",
        "window_semantics": "merge timestamp within [now - window_days, now]",
    },
}
PROGRAM_EFFECT = (
    "reference container only: zero closure, credit, demand, reservation, "
    "official-shard or CP-pricing authority; registrar merge required for state changes"
)


class CheckError(Exception):
    def __init__(self, code, message):
        Exception.__init__(self, "%s: %s" % (code, message))
        self.code = code
        self.message = message


def _is_nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _load_json(path):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = handle.read()
    except OSError as exc:
        raise CheckError("PC0", "cannot read %s: %s" % (path, exc))
    try:
        data = json.loads(raw)
    except ValueError as exc:
        raise CheckError("PC0", "invalid JSON in %s: %s" % (path, exc))
    if not isinstance(data, dict):
        raise CheckError("PC0", "top-level JSON is not an object in %s" % path)
    return data, raw


def ledger_roots(root, physics_root=None, falsification_root=None):
    root = os.path.abspath(root)
    parent = os.path.dirname(root)
    return {
        "math": root,
        "physics": os.path.abspath(physics_root) if physics_root else os.path.join(parent, "agent-physics-ledger"),
        "falsification": os.path.abspath(falsification_root) if falsification_root else os.path.join(parent, "falsification-ledger"),
    }


def ledger_of_row_id(row_id):
    for prefix, ledger in PREFIX_TO_LEDGER:
        if row_id.startswith(prefix):
            return ledger
    return None


def row_path(roots, ledger, row_id):
    return os.path.join(roots[ledger], "rows", "%s.json" % row_id)


def load_row(roots, ledger, row_id):
    path = row_path(roots, ledger, row_id)
    if not os.path.isfile(path):
        raise CheckError("PC2", "referenced row %s not found in %s (%s)" % (row_id, ledger, path))
    row, _ = _load_json(path)
    declared = row.get("row_id")
    if declared is None and ledger == "falsification":
        declared = row.get("prophecy_id")
    if declared is not None and declared != row_id:
        raise CheckError("PC2", "row file %s declares %s, expected %s" % (path, declared, row_id))
    return row


def row_state(row, ledger):
    if ledger == "falsification":
        return row.get("verdict_state")
    cert = row.get("certificate_status")
    if isinstance(cert, dict):
        return cert.get("state")
    return row.get("state")


def is_terminal(row, ledger):
    return row_state(row, ledger) in TERMINAL_STATES[ledger]


def row_statement_sha256(row):
    """Derive a row's statement pin without inventing placeholders.

    Precedence: explicit *_sha256 field, then SHA-256(UTF-8) of the statement
    string.  Known statement locations cover math/physics rows
    (proposition_registration.statement_en), object-registration rows, and
    falsification rows (prophecy_statement).
    """
    containers = []
    proposition = row.get("proposition_registration")
    if isinstance(proposition, dict):
        containers.append(proposition)
    if "statement_sha256" in row:
        containers.append(row)
    obj = row.get("object_registration")
    if isinstance(obj, dict):
        containers.append(obj)
    for container in containers:
        explicit = container.get("statement_sha256")
        if isinstance(explicit, str) and HEX64_RE.match(explicit):
            return explicit
    statement = None
    if isinstance(proposition, dict) and isinstance(proposition.get("statement_en"), str):
        statement = proposition.get("statement_en")
    if statement is None and isinstance(obj, dict) and isinstance(obj.get("statement_en"), str):
        statement = obj.get("statement_en")
    if statement is None and isinstance(row.get("prophecy_statement"), str):
        statement = row.get("prophecy_statement")
    if statement is None or not statement.strip():
        return None
    return hashlib.sha256(statement.encode("utf-8")).hexdigest()


def _window_frozen(row):
    """Falsification rows carry a frozen_window object (not a window_frozen bool)."""
    if row.get("window_frozen") is False:
        return False
    if row.get("window_frozen") is True:
        return True
    window = row.get("frozen_window")
    if not isinstance(window, dict):
        return False
    if window.get("window_frozen") is False:
        return False
    for key in ("observation_window", "registered_at", "data_unblinding_at"):
        if not _is_nonempty_str(window.get(key)):
            return False
    return True


def _validate_shape(program):
    if program.get("schema") != SCHEMA:
        raise CheckError("PC1", "schema must be %s" % SCHEMA)
    pid = program.get("program_id")
    if not isinstance(pid, str) or not PROGRAM_ID_RE.match(pid):
        raise CheckError("PC1", "program_id must match PROG-YYYY-NNNN")
    if not _is_nonempty_str(program.get("title")):
        raise CheckError("PC1", "title must be a non-empty string")
    if program.get("status") not in STATUSES:
        raise CheckError("PC1", "status must be one of %s" % (STATUSES,))

    target = program.get("target")
    if not isinstance(target, dict):
        raise CheckError("PC1", "target must be an object")
    if not isinstance(target.get("row_id"), str) or not ROW_ID_RE.match(target.get("row_id", "")):
        raise CheckError("PC1", "target.row_id must look like ROW-YYYY-NNNN, PHY-NNNN or FAL-NNNN")
    if target.get("ledger") not in LEDGERS:
        raise CheckError("PC1", "target.ledger must be one of %s" % (LEDGERS,))
    if not isinstance(target.get("statement_sha256"), str) or not HEX64_RE.match(target.get("statement_sha256", "")):
        raise CheckError("PC1", "target.statement_sha256 must be 64 lowercase hex characters")

    for field in ("demand_rows", "prophecy_rows", "compute_rows"):
        values = program.get(field)
        if not isinstance(values, list):
            raise CheckError("PC1", "%s must be a list" % field)
        for item in values:
            if not isinstance(item, str) or not ROW_ID_RE.match(item):
                raise CheckError("PC1", "%s entries must be row ids, got %r" % (field, item))
    if not _is_nonempty_str(program.get("decomposition_lane")):
        raise CheckError("PC1", "decomposition_lane must be a non-empty string")

    arbiter = program.get("arbiter")
    if not isinstance(arbiter, dict):
        raise CheckError("PC1", "arbiter must be an object")
    fp = arbiter.get("fingerprint")
    appointed = arbiter.get("appointed_at")
    if fp is None:
        if appointed is not None:
            raise CheckError("PC1", "arbiter.appointed_at must be null when fingerprint is null")
    else:
        if not isinstance(fp, str) or not HEX64_RE.match(fp):
            raise CheckError("PC1", "arbiter.fingerprint must be null or 64 lowercase hex")
        if not _is_nonempty_str(appointed):
            raise CheckError("PC1", "arbiter.appointed_at must be set when fingerprint is set")
    if not _is_int(arbiter.get("term_days")) or arbiter.get("term_days") <= 0:
        raise CheckError("PC1", "arbiter.term_days must be a positive integer")
    if not isinstance(arbiter.get("revocable"), bool):
        raise CheckError("PC1", "arbiter.revocable must be boolean")

    milestones = program.get("milestones")
    if not isinstance(milestones, list) or not milestones:
        raise CheckError("PC1", "milestones must be a non-empty list")
    for item in milestones:
        if not isinstance(item, dict) or not _is_nonempty_str(item.get("gate")) or not _is_nonempty_str(item.get("receipt_class")):
            raise CheckError("PC1", "each milestone must have non-empty gate and receipt_class")

    stop_loss = program.get("stop_loss")
    if not isinstance(stop_loss, dict):
        raise CheckError("PC1", "stop_loss must be an object")
    if not _is_int(stop_loss.get("review_every_days")) or stop_loss.get("review_every_days") <= 0:
        raise CheckError("PC1", "stop_loss.review_every_days must be a positive integer")
    kill_if = stop_loss.get("kill_if")
    if not isinstance(kill_if, list) or not kill_if:
        raise CheckError("PC1", "stop_loss.kill_if must be a non-empty list")
    for expr in kill_if:
        if not isinstance(expr, dict):
            raise CheckError("PC1", "each kill_if entry must be an object")
        if not _is_nonempty_str(expr.get("metric")):
            raise CheckError("PC1", "kill_if.metric must be a non-empty string")
        if not _is_int(expr.get("window_days")) or expr.get("window_days") <= 0:
            raise CheckError("PC1", "kill_if.window_days must be a positive integer")
        if expr.get("op") not in OPS:
            raise CheckError("PC1", "kill_if.op must be one of %s" % (OPS,))
        if not _is_number(expr.get("threshold")):
            raise CheckError("PC1", "kill_if.threshold must be numeric")

    registrar = program.get("registrar")
    if not isinstance(registrar, dict):
        raise CheckError("PC1", "registrar must be an object")
    if not _is_nonempty_str(registrar.get("registered_at")):
        raise CheckError("PC1", "registrar.registered_at must be a non-empty string")
    if not _is_nonempty_str(registrar.get("amendment_ref")):
        raise CheckError("PC1", "registrar.amendment_ref must be a non-empty string")


def _program_scan(root):
    programs_dir = os.path.join(root, "programs")
    found = []
    if not os.path.isdir(programs_dir):
        return found
    for name in sorted(os.listdir(programs_dir)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(programs_dir, name)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and isinstance(data.get("program_id"), str):
            found.append((data["program_id"], path))
    return found


def check_pc1(program, program_path, root):
    _validate_shape(program)
    pid = program["program_id"]
    stem = os.path.splitext(os.path.basename(program_path))[0]
    if stem != pid:
        raise CheckError("PC1", "program filename stem %r must equal program_id %r" % (stem, pid))
    matches = [path for found_id, path in _program_scan(root) if found_id == pid]
    if os.path.abspath(program_path) not in [os.path.abspath(p) for p in matches]:
        matches.append(os.path.abspath(program_path))
    unique = sorted(set(os.path.abspath(p) for p in matches))
    if len(unique) > 1:
        raise CheckError("PC1", "duplicate program_id %s in: %s" % (pid, ", ".join(unique)))
    return "schema valid; program_id unique; status %s" % program["status"]


def check_pc2(program, roots):
    target = program["target"]
    row_id = target["row_id"]
    ledger = target["ledger"]
    inferred = ledger_of_row_id(row_id)
    if inferred != ledger:
        raise CheckError("PC2", "target ledger %s does not match prefix of %s" % (ledger, row_id))
    target_row = load_row(roots, ledger, row_id)
    strict_terminal = program["status"] in ("PROPOSED", "ACTIVE")
    if strict_terminal and is_terminal(target_row, ledger):
        raise CheckError("PC2", "target row %s is terminal (%s) under status %s" % (row_id, row_state(target_row, ledger), program["status"]))
    pin = row_statement_sha256(target_row)
    if pin is None:
        raise CheckError("PC2", "cannot derive statement_sha256 from target row %s" % row_id)
    if pin != target["statement_sha256"]:
        raise CheckError("PC2", "target.statement_sha256 mismatch: declared %s, row %s" % (target["statement_sha256"], pin))

    seen = []
    for field in ("demand_rows", "prophecy_rows", "compute_rows"):
        for ref_id in program[field]:
            ref_ledger = ledger_of_row_id(ref_id)
            if ref_ledger is None:
                raise CheckError("PC2", "%s references unknown row id %s" % (field, ref_id))
            if field == "prophecy_rows" and ref_ledger != "falsification":
                raise CheckError("PC2", "prophecy_rows must reference falsification rows, got %s (%s)" % (ref_id, ref_ledger))
            if field == "compute_rows" and ref_ledger != "math":
                raise CheckError("PC2", "compute_rows must reference math rows, got %s (%s)" % (ref_id, ref_ledger))
            row = load_row(roots, ref_ledger, ref_id)
            if strict_terminal and is_terminal(row, ref_ledger):
                raise CheckError("PC2", "%s row %s is terminal (%s) under status %s" % (field, ref_id, row_state(row, ref_ledger), program["status"]))
            seen.append("%s:%s:" % (field, ref_id) + str(row_state(row, ref_ledger)))
    return "target %s:%s pinned; refs checked=%d" % (ledger, row_id, len(seen))


def check_pc3(program, roots):
    if program["status"] != "ACTIVE":
        return "skipped: status %s is not ACTIVE" % program["status"]
    checked = 0
    for ref_id in program["prophecy_rows"]:
        row = load_row(roots, "falsification", ref_id)
        if not _window_frozen(row):
            raise CheckError("PC3", "prophecy row %s is not window-frozen under frozen_window predicate" % ref_id)
        checked += 1
    return "frozen prophecy windows checked=%d" % checked


def check_pc4(program, roots):
    checked = []
    for ref_id in program["compute_rows"]:
        doc = os.path.join(roots["math"], "docs", "COMPUTE-%s.md" % ref_id)
        if not os.path.isfile(doc):
            raise CheckError("PC4", "compute row %s has no coverage denominator document %s" % (ref_id, doc))
        try:
            import decomposition_check
            ids = decomposition_check.official_shard_ids(roots["math"], ref_id)
        except Exception as exc:
            raise CheckError("PC4", "compute row %s coverage denominator unparseable: %s" % (ref_id, exc))
        if not ids:
            raise CheckError("PC4", "compute row %s official shard table is empty" % ref_id)
        checked.append("%s:%d" % (ref_id, len(ids)))
    if not checked:
        return "compute_rows empty; no coverage denominator required"
    return "coverage denominators checked: %s" % ", ".join(checked)


def _load_active_keys(root):
    path = os.path.join(root, "data", "keys-registry.json")
    if not os.path.isfile(path):
        return {}
    try:
        doc, _ = _load_json(path)
    except CheckError:
        return {}
    keys = doc.get("keys")
    active = {}
    if isinstance(keys, list):
        for key in keys:
            if not isinstance(key, dict):
                continue
            fp = key.get("fingerprint_sha256") or key.get("fingerprint")
            if key.get("status") == "active" and key.get("sig_alg") == "ed25519" and isinstance(fp, str):
                active[fp] = key
    return active


def check_pc5(program, roots):
    arbiter = program["arbiter"]
    fp = arbiter.get("fingerprint")
    if fp is None:
        return "arbiter unappointed; skipped"
    if program["status"] == "CLOSED":
        return "program CLOSED; arbiter active-key check skipped"
    active = _load_active_keys(roots["math"])
    if fp not in active:
        raise CheckError("PC5", "arbiter fingerprint %s is not an active ed25519 key in data/keys-registry.json" % fp)
    return "arbiter key active: %s" % fp


def check_pc6(program, roots):
    stop_loss = program["stop_loss"]
    metrics = []
    for expr in stop_loss["kill_if"]:
        metric = expr["metric"]
        if metric not in METRIC_REGISTRY:
            raise CheckError("PC6", "kill_if metric %r is not in METRIC_REGISTRY %s" % (metric, sorted(METRIC_REGISTRY)))
        metrics.append(metric)
    return "stop_loss structured; metrics registered: %s" % ", ".join(metrics)


CHECKS = (
    ("PC1", lambda program, path, roots: check_pc1(program, path, roots["math"])),
    ("PC2", lambda program, path, roots: check_pc2(program, roots)),
    ("PC3", lambda program, path, roots: check_pc3(program, roots)),
    ("PC4", lambda program, path, roots: check_pc4(program, roots)),
    ("PC5", lambda program, path, roots: check_pc5(program, roots)),
    ("PC6", lambda program, path, roots: check_pc6(program, roots)),
)


def check_program(root, program_path, physics_root=None, falsification_root=None):
    roots = ledger_roots(root, physics_root, falsification_root)
    rel_path = os.path.relpath(os.path.abspath(program_path), os.path.abspath(root)).replace(os.sep, "/")
    try:
        program, raw = _load_json(program_path)
    except CheckError as exc:
        return {
            "schema": JUDGE_SCHEMA,
            "program": rel_path,
            "program_sha256": None,
            "program_id": None,
            "status": None,
            "verdict": "REFUSED",
            "failed_check": exc.code,
            "detail": exc.message,
            "checks": {},
            "program_effect": PROGRAM_EFFECT,
        }, 2
    program_sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    checks = {}
    failed = None
    detail = ""
    for code, fn in CHECKS:
        try:
            message = fn(program, program_path, roots)
            checks[code] = "PASS"
            detail = message if not detail else detail + "; " + message
        except CheckError as exc:
            checks[code] = "FAIL"
            failed = code
            detail = exc.message if not detail else detail + "; " + exc.message
            break
    if failed is None:
        for code, _ in CHECKS:
            checks.setdefault(code, "PASS")
    result = {
        "schema": JUDGE_SCHEMA,
        "program": rel_path,
        "program_sha256": program_sha,
        "program_id": program.get("program_id"),
        "status": program.get("status"),
        "verdict": "PASS" if failed is None else "REFUSED",
        "failed_check": failed,
        "detail": detail,
        "checks": checks,
        "program_effect": PROGRAM_EFFECT,
    }
    return result, 0 if failed is None else 1


# ------------------------------------------------------------------ selftest

def _write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _base_program(row_id="ROW-2026-9001", statement_hash=None, **overrides):
    if statement_hash is None:
        statement_hash = hashlib.sha256("S".encode("utf-8")).hexdigest()
    doc = {
        "schema": SCHEMA,
        "program_id": "PROG-2026-9000",
        "title": "selftest program",
        "status": "ACTIVE",
        "target": {"row_id": row_id, "ledger": "math", "statement_sha256": statement_hash},
        "demand_rows": [row_id],
        "prophecy_rows": [],
        "compute_rows": [row_id],
        "decomposition_lane": "proposals/",
        "arbiter": {"fingerprint": None, "appointed_at": None, "term_days": 90, "revocable": True},
        "milestones": [{"gate": "SG1", "receipt_class": "lean_closure"}],
        "stop_loss": {
            "review_every_days": 14,
            "kill_if": [{"metric": "method_receipts", "window_days": 30, "op": "<", "threshold": 3}],
        },
        "registrar": {"registered_at": "2026-12-24T00:00:00+08:00", "amendment_ref": "docs/RULEBOOK-AMENDMENT-PROGRAM-2026-12-24.md"},
    }
    doc.update(overrides)
    return doc


def _make_fixture(base):
    math_root = os.path.join(base, "agent-math-ledger")
    phys_root = os.path.join(base, "agent-physics-ledger")
    fal_root = os.path.join(base, "falsification-ledger")
    row = {
        "row_id": "ROW-2026-9001",
        "proposition_registration": {"statement_en": "S"},
        "certificate_status": {"state": "SUSPENDED"},
    }
    _write(os.path.join(math_root, "rows", "ROW-2026-9001.json"), json.dumps(row))
    compute_doc = (
        "# COMPUTE-ROW-2026-9001\n\n"
        "Template: `python3 tools/coverage_estimate.py --n 4 --shards 2`\n\n"
        "| official_shard_id | index | first_values |\n"
        "|---|---:|---|\n"
        "| S00 | 0 | {0, 2} |\n"
        "| S01 | 1 | {1, 3} |\n\n"
        "Denominator: `(n/shards)! = 2!` per shard; total `4!`.\n"
    )
    _write(os.path.join(math_root, "docs", "COMPUTE-ROW-2026-9001.md"), compute_doc)
    # A tiny parseable official shard doc is needed by decomposition_check.official_shard_ids;
    # if its stricter grammar rejects this fixture, PC4 fixture can still be supplied via a
    # real-shape table below.  We keep the table format matching ROW-2026-0304's parser.
    _write(os.path.join(math_root, "docs", "COMPUTE-ROW-2026-0304.md"), compute_doc.replace("9001", "0304"))
    keys = {
        "schema": "keys-registry/v1",
        "keys": [
            {
                "fingerprint_sha256": "a" * 64,
                "actor": "tester",
                "status": "active",
                "sig_alg": "ed25519",
                "public_key": "00" * 32,
            }
        ],
    }
    _write(os.path.join(math_root, "data", "keys-registry.json"), json.dumps(keys))
    phys_row = {
        "row_id": "PHY-9001",
        "proposition_registration": {"statement_en": "P"},
        "certificate_status": {"state": "SUSPENDED"},
    }
    _write(os.path.join(phys_root, "rows", "PHY-9001.json"), json.dumps(phys_row))
    fal_row = {
        "prophecy_id": "FAL-9001",
        "verdict_state": "AWAITING_DATA",
        "frozen_window": {
            "observation_window": "2026-12-24 to 2027-01-24",
            "registered_at": "2026-12-24T00:00:00+08:00",
            "data_unblinding_at": "2027-01-24T00:00:00+08:00",
        },
    }
    _write(os.path.join(fal_root, "rows", "FAL-9001.json"), json.dumps(fal_row))
    return math_root, phys_root, fal_root, row, fal_row


def _run_case(base, name, doc=None, raw_text=None, filename=None):
    math_root = os.path.join(base, "agent-math-ledger")
    path = os.path.join(math_root, "programs", filename or "PROG-2026-9000.json")
    _write(path, raw_text if raw_text is not None else json.dumps(doc, ensure_ascii=False, indent=2))
    return check_program(math_root, path)


def selftest():
    passed = 0
    total = 0

    def expect(label, condition, detail=""):
        nonlocal passed, total
        total += 1
        if condition:
            passed += 1
        else:
            raise CheckError("SELFTEST", "%s failed %s" % (label, detail))

    def case(label, doc, expected_verdict, expected_failed=None, filename=None):
        nonlocal passed, total
        result, code = _run_case(td, label, doc=doc, filename=filename)
        if filename and filename != "PROG-2026-9000.json":
            try:
                os.remove(os.path.join(os.path.join(td, "agent-math-ledger"), "programs", filename))
            except OSError:
                pass
        ok = result["verdict"] == expected_verdict and result["failed_check"] == expected_failed
        total += 1
        if ok:
            passed += 1
            return result
        raise CheckError("SELFTEST", "%s expected %s/%s got %s/%s (%s)" % (
            label, expected_verdict, expected_failed, result["verdict"], result["failed_check"], result["detail"]))

    with tempfile.TemporaryDirectory(prefix="programs-check-") as td:
        math_root, phys_root, fal_root, row, fal_row = _make_fixture(td)

        # 1 positive
        good = case("positive", _base_program(), "PASS")
        expect("positive all six checks", all(good["checks"].get(c) == "PASS" for c in ("PC1", "PC2", "PC3", "PC4", "PC5", "PC6")), str(good))

        # 2 PC1 duplicate program_id
        dup = _base_program()
        # filename mismatch
        case("pc1 filename mismatch", dup, "REFUSED", "PC1", filename="PROG-2026-9999.json")
        # status invalid
        bad_status = _base_program(status="DRAFT")
        case("pc1 bad status", bad_status, "REFUSED", "PC1")
        # schema field missing
        bad_schema = _base_program()
        del bad_schema["title"]
        case("pc1 missing title", bad_schema, "REFUSED", "PC1")
        # duplicate id in another file under programs/
        other = _base_program()
        other["title"] = "duplicate"
        dup_path = os.path.join(math_root, "programs", "duplicate-copy.json")
        _write(dup_path, json.dumps(other))
        case("pc1 duplicate id scan", _base_program(), "REFUSED", "PC1")
        os.remove(dup_path)

        # 3 PC2
        bad_hash = _base_program(statement_hash="0" * 64)
        case("pc2 hash mismatch", bad_hash, "REFUSED", "PC2")
        missing_row = _base_program(target={"row_id": "ROW-2026-9999", "ledger": "math", "statement_sha256": hashlib.sha256(b"S").hexdigest()})
        case("pc2 missing row", missing_row, "REFUSED", "PC2")
        # terminal target under ACTIVE
        term_row = json.loads(json.dumps(row))
        term_row["certificate_status"]["state"] = "VERIFIED"
        _write(os.path.join(math_root, "rows", "ROW-2026-9001.json"), json.dumps(term_row))
        case("pc2 active terminal target", _base_program(), "REFUSED", "PC2")
        # same terminal row allowed under CLOSED
        closed = _base_program(status="CLOSED")
        case("pc2 closed terminal target allowed", closed, "PASS")
        # restore nonterminal
        _write(os.path.join(math_root, "rows", "ROW-2026-9001.json"), json.dumps(row))
        # prophecy must be FAL
        bad_proph = _base_program(prophecy_rows=["ROW-2026-9001"])
        case("pc2 prophecy non-FAL", bad_proph, "REFUSED", "PC2")
        # physics row referenced in demand_rows is cross-ledger valid
        cross = _base_program(demand_rows=["ROW-2026-9001", "PHY-9001"])
        case("pc2 cross-ledger row", cross, "PASS")

        # 4 PC3
        fal_path = os.path.join(fal_root, "rows", "FAL-9001.json")
        frozen = json.loads(json.dumps(fal_row))
        _write(fal_path, json.dumps(frozen))
        active_proph = _base_program(prophecy_rows=["FAL-9001"])
        case("pc3 frozen prophecy", active_proph, "PASS")
        unfrozen = json.loads(json.dumps(fal_row))
        del unfrozen["frozen_window"]["data_unblinding_at"]
        _write(fal_path, json.dumps(unfrozen))
        case("pc3 active unfrozen prophecy", active_proph, "REFUSED", "PC3")
        proposed_unfrozen = _base_program(status="PROPOSED", prophecy_rows=["FAL-9001"])
        case("pc3 proposed skips freeze", proposed_unfrozen, "PASS")
        _write(fal_path, json.dumps(frozen))

        # 5 PC4
        _write(os.path.join(math_root, "rows", "ROW-2026-9002.json"), json.dumps({
            "row_id": "ROW-2026-9002", "proposition_registration": {"statement_en": "S2"},
            "certificate_status": {"state": "SUSPENDED"}}))
        no_doc = _base_program(compute_rows=["ROW-2026-9002"])
        case("pc4 no compute doc", no_doc, "REFUSED", "PC4")
        empty_compute = _base_program(compute_rows=[])
        case("pc4 empty compute_rows", empty_compute, "PASS")

        # 6 PC5
        unreg_arb = _base_program(arbiter={"fingerprint": "b" * 64, "appointed_at": "2026-12-24T00:00:00+08:00", "term_days": 90, "revocable": True})
        case("pc5 unknown arbiter", unreg_arb, "REFUSED", "PC5")
        reg_arb = _base_program(arbiter={"fingerprint": "a" * 64, "appointed_at": "2026-12-24T00:00:00+08:00", "term_days": 90, "revocable": True})
        case("pc5 active arbiter", reg_arb, "PASS")

        # 7 PC6
        prose_kill = _base_program(stop_loss={"review_every_days": 14, "kill_if": ["no new shard in 90 days"]})
        case("pc6 prose kill line", prose_kill, "REFUSED", "PC1")
        unknown_metric = _base_program(stop_loss={"review_every_days": 14, "kill_if": [{"metric": "vibes", "window_days": 30, "op": "<", "threshold": 3}]})
        case("pc6 unknown metric", unknown_metric, "REFUSED", "PC6")
        zero_window = _base_program(stop_loss={"review_every_days": 14, "kill_if": [{"metric": "method_receipts", "window_days": 0, "op": "<", "threshold": 3}]})
        case("pc6 zero window", zero_window, "REFUSED", "PC1")
        bool_threshold = _base_program(stop_loss={"review_every_days": 14, "kill_if": [{"metric": "method_receipts", "window_days": 30, "op": "<", "threshold": True}]})
        case("pc6 bool threshold", bool_threshold, "REFUSED", "PC1")

        # 8 PC0 invalid JSON
        bad_json_path = os.path.join(math_root, "programs", "PROG-2026-9000.json")
        _write(bad_json_path, "{not json")
        result, code = check_program(math_root, bad_json_path)
        total += 1
        if result["verdict"] == "REFUSED" and result["failed_check"] == "PC0" and code == 2:
            passed += 1
        else:
            raise CheckError("SELFTEST", "pc0 invalid JSON failed: %s code=%s" % (result, code))

        # 9 default PROG-0000-like empty prophecy with no arbiter passes; determinism check
        result_a, _ = _run_case(td, "det-a", doc=_base_program())
        result_b, _ = _run_case(td, "det-b", doc=_base_program())
        total += 1
        if result_a == result_b:
            passed += 1
        else:
            raise CheckError("SELFTEST", "judge output non-deterministic")

    print("PROGRAMS_CHECK_SELFTEST_PASS cases=%d" % passed)
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Deterministic gate for aml-program/v1 containers")
    parser.add_argument("--root", default=".", help="agent-math-ledger repository root")
    parser.add_argument("--program", help="path to programs/PROG-YYYY-NNNN.json")
    parser.add_argument("--physics-root", default=None)
    parser.add_argument("--falsification-root", default=None)
    parser.add_argument("--json", action="store_true", help="emit judge JSON")
    parser.add_argument("--out", default=None, help="write judge JSON to path")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        try:
            return selftest()
        except CheckError as exc:
            print("PROGRAMS_CHECK_SELFTEST_FAIL %s" % exc, file=sys.stderr)
            return 1
    if not args.program:
        parser.error("--program is required unless --selftest")
    result, code = check_program(args.root, args.program, args.physics_root, args.falsification_root)
    text = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text + "\n")
    if args.json:
        print(text)
    else:
        print("PROGRAM_GATE_%s program=%s failed_check=%s detail=%s" % (
            "PASS" if result["verdict"] == "PASS" else "REFUSED",
            result.get("program_id") or result.get("program") or "-",
            result.get("failed_check") or "-",
            result.get("detail") or "-",
        ))
    return code


if __name__ == "__main__":
    sys.exit(main())