#!/usr/bin/env python3
"""Clean-room internal implementation A of the CANGZENG kernel v0 validator.

Built from kernel/v0/SPEC.md and the frozen vectors only. This file does not
read or import the reference verifier or the vector builder.

Usage:
  python kernel/v0/cleanroom/py_impl/validate.py --selftest
  python kernel/v0/cleanroom/py_impl/validate.py --vectors kernel/v0/vectors.json
"""
import argparse
import hashlib
import json
import re
import sys

# ---------------------------------------------------------------------------
# Minimal pure-Python Ed25519 (RFC 8032), used only for signature checks and
# the self-test.
# ---------------------------------------------------------------------------
P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = (-121665 * pow(121666, P - 2, P)) % P
SQRT_M1 = pow(2, (P - 1) // 4, P)
B_X = 15112221349535400772501151409588531511454012693041857206046113283949847762202
B_Y = 46316835694926478169428394003475163141307993866256225615783033603165251855960
BASE = (B_X, B_Y)


def _pt_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    t = (D * x1 * x2 * y1 * y2) % P
    x3 = ((x1 * y2 + x2 * y1) * pow((1 + t) % P, -1, P)) % P
    y3 = ((y1 * y2 + x1 * x2) * pow((1 - t) % P, -1, P)) % P
    return (x3, y3)


def _pt_mul(s, point):
    out = None
    addend = point
    while s > 0:
        if s & 1:
            out = _pt_add(out, addend)
        addend = _pt_add(addend, addend)
        s >>= 1
    return out


def _pt_encode(point):
    x, y = point
    encoded = y.to_bytes(32, "little")
    top = encoded[31] | ((x & 1) << 7)
    return encoded[:31] + bytes([top])


def _pt_decode(raw):
    if len(raw) != 32:
        return None
    y = int.from_bytes(raw, "little") & ((1 << 255) - 1)
    sign = raw[31] >> 7
    if y >= P:
        return None
    u = (y * y - 1) % P
    v = (D * y * y + 1) % P
    x2 = (u * pow(v, P - 2, P)) % P
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P != 0:
        x = (x * SQRT_M1) % P
    if (x * x - x2) % P != 0:
        return None
    if x == 0 and sign:
        return None
    if (x & 1) != sign:
        x = P - x
    return (x, y)


def ed25519_public_from_seed(seed):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= ~7
    a &= ~(1 << 255)
    a |= 1 << 254
    return _pt_encode(_pt_mul(a, BASE))


def ed25519_sign(seed, message):
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= ~7
    a &= ~(1 << 255)
    a |= 1 << 254
    prefix = h[32:]
    pub = _pt_encode(_pt_mul(a, BASE))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % L
    r_bytes = _pt_encode(_pt_mul(r, BASE))
    k = int.from_bytes(hashlib.sha512(r_bytes + pub + message).digest(), "little") % L
    s = (r + k * (a % L)) % L
    return r_bytes + s.to_bytes(32, "little")


def ed25519_verify(public_key_bytes, message, signature):
    if len(public_key_bytes) != 32 or len(signature) != 64:
        return False
    a_pt = _pt_decode(public_key_bytes)
    r_pt = _pt_decode(signature[:32])
    if a_pt is None or r_pt is None:
        return False
    s = int.from_bytes(signature[32:], "little")
    if s >= L:
        return False
    k = int.from_bytes(
        hashlib.sha512(signature[:32] + public_key_bytes + message).digest(),
        "little",
    ) % L
    lhs = _pt_mul(s, BASE)
    rhs = _pt_add(r_pt, _pt_mul(k, a_pt))
    return lhs is not None and rhs is not None and lhs[0] == rhs[0] and lhs[1] == rhs[1]


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
class VErr(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = code


HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
HEX128_RE = re.compile(r"^[0-9a-f]{128}$")
LEDGER_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
KEY_ID_RE = re.compile(r"^key:[a-z0-9][a-z0-9._-]{1,63}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$")
EVENT_ID_RE = re.compile(r"^evt:[0-9a-f]{64}$")
TIMESTAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
SCHEMA_RE = re.compile(r"^cangzeng\.kernel\.event/v[0-9]+$")
ENV_DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")
ZERO_HASH = "0" * 64

ALLOWED_TOP_KEYS = {
    "schema", "ledger_id", "seq", "prev_hash", "namespace", "kind",
    "actor_key_id", "timestamp", "payload", "depends_on", "signature",
    "event_hash",
}
REQUIRED_TOP_KEYS = ALLOWED_TOP_KEYS - {"depends_on"}
EVENT_NAMESPACE = {
    "key_rotated": "evidence",
    "revoked": "evidence",
    "migration_declared": "evidence",
    "task_defined": "verdict",
    "submission_registered": "verdict",
    "receipt_recorded": "verdict",
    "verdict_issued": "verdict",
}
PAYLOAD_FIELDS = {
    "task_defined": (
        {"task_id", "statement", "inputs", "predicate", "evaluator_id",
         "evaluator_version", "resource_bounds"},
        set(),
    ),
    "submission_registered": ({"submission_id", "task_ref", "artifacts"}, set()),
    "receipt_recorded": (
        {"receipt_id", "task_ref", "submission_ref", "artifacts", "exit_code",
         "raw_output", "environment_digest", "evaluator_id", "evaluator_version"},
        set(),
    ),
    "verdict_issued": (
        {"verdict_id", "task_ref", "submission_ref", "receipt_ref", "result",
         "evidence_refs", "reason_code"},
        {"supersedes"},
    ),
    "revoked": ({"target_ref", "reason_code"}, set()),
    "key_rotated": (
        {"new_key", "previous_key_id", "reason_code", "new_key_proof"}, set()
    ),
    "migration_declared": (
        {"from_schema", "to_schema"}, {"migration_artifact", "note"}
    ),
}


def _reject_floats(value):
    if isinstance(value, float):
        raise VErr("E_CANONICAL")
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise VErr("E_CANONICAL")
            _reject_floats(item)
    elif isinstance(value, list):
        for item in value:
            _reject_floats(item)


def _canonical_bytes(value):
    try:
        text = json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
            allow_nan=False,
        )
    except (TypeError, ValueError):
        raise VErr("E_CANONICAL")
    return text.encode("utf-8")


def _is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def _nonempty_str(value):
    return isinstance(value, str) and len(value) > 0


def _check_artifact(value):
    if not isinstance(value, dict):
        raise VErr("E_PAYLOAD")
    keys = set(value.keys())
    if not {"sha256", "media_type"}.issubset(keys) or not keys.issubset(
        {"sha256", "media_type", "locator"}
    ):
        raise VErr("E_PAYLOAD")
    sha = value.get("sha256")
    if not isinstance(sha, str) or not HEX64_RE.fullmatch(sha):
        raise VErr("E_PAYLOAD")
    if not _nonempty_str(value.get("media_type")):
        raise VErr("E_PAYLOAD")
    if "locator" in value and not _nonempty_str(value["locator"]):
        raise VErr("E_PAYLOAD")


def _check_artifact_list(value, allow_empty=False):
    if not isinstance(value, list):
        raise VErr("E_PAYLOAD")
    if not allow_empty and not value:
        raise VErr("E_PAYLOAD")
    for item in value:
        _check_artifact(item)


def _check_key_object(value):
    if not isinstance(value, dict):
        raise VErr("E_KEY")
    if set(value.keys()) != {"key_id", "alg", "public_key", "fingerprint"}:
        raise VErr("E_KEY")
    key_id = value.get("key_id")
    if not isinstance(key_id, str) or not KEY_ID_RE.fullmatch(key_id):
        raise VErr("E_KEY")
    if value.get("alg") != "ed25519":
        raise VErr("E_KEY")
    pub = value.get("public_key")
    fp = value.get("fingerprint")
    if not isinstance(pub, str) or not HEX64_RE.fullmatch(pub):
        raise VErr("E_KEY")
    if not isinstance(fp, str) or not HEX64_RE.fullmatch(fp):
        raise VErr("E_KEY")
    expected_fp = hashlib.sha256(b"ed25519\x00" + bytes.fromhex(pub)).hexdigest()
    if fp != expected_fp:
        raise VErr("E_KEY")


def _parse_event_ref(value):
    if not isinstance(value, dict) or set(value.keys()) != {"event_id", "event_hash"}:
        raise VErr("E_REF")
    event_id = value.get("event_id")
    event_hash = value.get("event_hash")
    if not isinstance(event_id, str) or not EVENT_ID_RE.fullmatch(event_id):
        raise VErr("E_REF")
    if not isinstance(event_hash, str) or not HEX64_RE.fullmatch(event_hash):
        raise VErr("E_REF")
    if event_id != "evt:" + event_hash:
        raise VErr("E_REF")
    return event_hash


def _signature_ok(public_key_hex, message_bytes, signature_hex):
    if not isinstance(signature_hex, str) or not HEX128_RE.fullmatch(signature_hex):
        return False
    if not isinstance(public_key_hex, str) or not HEX64_RE.fullmatch(public_key_hex):
        return False
    try:
        return ed25519_verify(
            bytes.fromhex(public_key_hex),
            message_bytes,
            bytes.fromhex(signature_hex),
        )
    except Exception:
        return False


class LedgerState:
    def __init__(self):
        self.ledger_id = None
        self.events = []
        self.by_hash = {}
        self.revoked_hashes = []
        self.keys = {}
        self.active_key_id = None
        self.active_key_obj = None
        self.task_ids = []
        self.submission_ids = []
        self.receipt_ids = []
        self.verdict_ids = []
        self.migrations = []
        self.submission_task_hash = {}
        self.receipt_submission_hash = {}
        self.receipt_task_hash = {}
        self.verdicts_by_submission = {}

    def _resolve_ref_record(self, ref, expected_kind=None):
        target_hash = _parse_event_ref(ref)
        target = self.by_hash.get(target_hash)
        if target is None or target["revoked"]:
            raise VErr("E_REF")
        if expected_kind is not None and target["kind"] != expected_kind:
            raise VErr("E_REF")
        return target

    def _validate_payload_shape(self, kind, payload):
        if not isinstance(payload, dict):
            raise VErr("E_PAYLOAD")
        required, optional = PAYLOAD_FIELDS[kind]
        keys = set(payload.keys())
        if not required.issubset(keys) or not keys.issubset(required | optional):
            raise VErr("E_PAYLOAD")

        if kind == "task_defined":
            task_id = payload.get("task_id")
            if not isinstance(task_id, str) or not ID_RE.fullmatch(task_id):
                raise VErr("E_PAYLOAD")
            _check_artifact(payload.get("statement"))
            _check_artifact(payload.get("predicate"))
            _check_artifact_list(payload.get("inputs"), allow_empty=True)
            if not _nonempty_str(payload.get("evaluator_id")):
                raise VErr("E_PAYLOAD")
            if not _nonempty_str(payload.get("evaluator_version")):
                raise VErr("E_PAYLOAD")
            bounds = payload.get("resource_bounds")
            if not isinstance(bounds, dict) or not bounds:
                raise VErr("E_PAYLOAD")
        elif kind == "submission_registered":
            sid = payload.get("submission_id")
            if not isinstance(sid, str) or not ID_RE.fullmatch(sid):
                raise VErr("E_PAYLOAD")
            _parse_event_ref(payload.get("task_ref"))
            _check_artifact_list(payload.get("artifacts"))
        elif kind == "receipt_recorded":
            rid = payload.get("receipt_id")
            if not isinstance(rid, str) or not ID_RE.fullmatch(rid):
                raise VErr("E_PAYLOAD")
            _parse_event_ref(payload.get("task_ref"))
            _parse_event_ref(payload.get("submission_ref"))
            _check_artifact_list(payload.get("artifacts"))
            if not _is_int(payload.get("exit_code")):
                raise VErr("E_PAYLOAD")
            _check_artifact(payload.get("raw_output"))
            env = payload.get("environment_digest")
            if not isinstance(env, str) or not ENV_DIGEST_RE.fullmatch(env):
                raise VErr("E_PAYLOAD")
            if not _nonempty_str(payload.get("evaluator_id")):
                raise VErr("E_PAYLOAD")
            if not _nonempty_str(payload.get("evaluator_version")):
                raise VErr("E_PAYLOAD")
        elif kind == "verdict_issued":
            vid = payload.get("verdict_id")
            if not isinstance(vid, str) or not ID_RE.fullmatch(vid):
                raise VErr("E_PAYLOAD")
            _parse_event_ref(payload.get("task_ref"))
            _parse_event_ref(payload.get("submission_ref"))
            _parse_event_ref(payload.get("receipt_ref"))
            if payload.get("result") not in ("PASS", "FAIL", "UNDECIDED"):
                raise VErr("E_PAYLOAD")
            ev_refs = payload.get("evidence_refs")
            if not isinstance(ev_refs, list):
                raise VErr("E_PAYLOAD")
            for item in ev_refs:
                _check_artifact(item)
            if not _nonempty_str(payload.get("reason_code")):
                raise VErr("E_PAYLOAD")
            if "supersedes" in payload:
                _parse_event_ref(payload["supersedes"])
        elif kind == "revoked":
            _parse_event_ref(payload.get("target_ref"))
            if not _nonempty_str(payload.get("reason_code")):
                raise VErr("E_PAYLOAD")
        elif kind == "key_rotated":
            _check_key_object(payload.get("new_key"))
            prev = payload.get("previous_key_id")
            if prev is not None and not isinstance(prev, str):
                raise VErr("E_PAYLOAD")
            if not _nonempty_str(payload.get("reason_code")):
                raise VErr("E_PAYLOAD")
            proof = payload.get("new_key_proof")
            if not isinstance(proof, str) or not HEX128_RE.fullmatch(proof):
                raise VErr("E_PAYLOAD")
        elif kind == "migration_declared":
            fs = payload.get("from_schema")
            ts = payload.get("to_schema")
            if not isinstance(fs, str) or not SCHEMA_RE.fullmatch(fs):
                raise VErr("E_PAYLOAD")
            if not isinstance(ts, str) or not SCHEMA_RE.fullmatch(ts):
                raise VErr("E_PAYLOAD")
            if "migration_artifact" in payload:
                _check_artifact(payload["migration_artifact"])
            if "note" in payload and not _nonempty_str(payload["note"]):
                raise VErr("E_PAYLOAD")

    def _check_depends_on(self, depends_on):
        if not isinstance(depends_on, list):
            raise VErr("E_SCHEMA")
        for ref in depends_on:
            if not isinstance(ref, dict):
                raise VErr("E_SCHEMA")
            if set(ref.keys()) != {"ledger_id", "event_id", "event_hash"}:
                raise VErr("E_SCHEMA")
            ledger_id = ref.get("ledger_id")
            if not isinstance(ledger_id, str) or not LEDGER_RE.fullmatch(ledger_id):
                raise VErr("E_SCHEMA")
            event_id = ref.get("event_id")
            event_hash = ref.get("event_hash")
            if not isinstance(event_id, str) or not EVENT_ID_RE.fullmatch(event_id):
                raise VErr("E_SCHEMA")
            if not isinstance(event_hash, str) or not HEX64_RE.fullmatch(event_hash):
                raise VErr("E_SCHEMA")
            if event_id != "evt:" + event_hash:
                raise VErr("E_REF")
            if ledger_id == self.ledger_id:
                if event_hash not in self.by_hash:
                    raise VErr("E_REF")

    def apply_event(self, event):
        if not isinstance(event, dict):
            raise VErr("E_SCHEMA")
        _reject_floats(event)

        keys = set(event.keys())
        if not REQUIRED_TOP_KEYS.issubset(keys) or not keys.issubset(ALLOWED_TOP_KEYS):
            raise VErr("E_SCHEMA")
        if event.get("schema") != "cangzeng.kernel.event/v0":
            raise VErr("E_SCHEMA")
        ledger_id = event.get("ledger_id")
        if not isinstance(ledger_id, str) or not LEDGER_RE.fullmatch(ledger_id):
            raise VErr("E_SCHEMA")
        if self.ledger_id is None:
            self.ledger_id = ledger_id
        elif ledger_id != self.ledger_id:
            raise VErr("E_SCHEMA")

        seq = event.get("seq")
        if not _is_int(seq) or seq < 1:
            raise VErr("E_SEQUENCE")
        expected_seq = len(self.events) + 1
        if seq != expected_seq:
            raise VErr("E_SEQUENCE")

        kind = event.get("kind")
        namespace = event.get("namespace")
        if not isinstance(kind, str) or kind not in EVENT_NAMESPACE:
            raise VErr("E_SCHEMA")
        if namespace != EVENT_NAMESPACE[kind]:
            raise VErr("E_SCHEMA")

        timestamp = event.get("timestamp")
        if not isinstance(timestamp, str) or not TIMESTAMP_RE.fullmatch(timestamp):
            raise VErr("E_SCHEMA")
        actor = event.get("actor_key_id")
        if not isinstance(actor, str) or not KEY_ID_RE.fullmatch(actor):
            raise VErr("E_SCHEMA")

        prev_hash = event.get("prev_hash")
        if not isinstance(prev_hash, str) or not HEX64_RE.fullmatch(prev_hash):
            raise VErr("E_CHAIN")
        expected_prev = ZERO_HASH if seq == 1 else self.events[-1]["hash"]
        if prev_hash != expected_prev:
            raise VErr("E_CHAIN")

        payload = event.get("payload")
        self._validate_payload_shape(kind, payload)
        if "depends_on" in event:
            self._check_depends_on(event["depends_on"])

        if "event_hash" not in event or not isinstance(event["event_hash"], str) or not HEX64_RE.fullmatch(event["event_hash"]):
            raise VErr("E_HASH")
        unsigned = {k: v for k, v in event.items() if k not in ("signature", "event_hash")}
        computed_hash = hashlib.sha256(_canonical_bytes(unsigned)).hexdigest()
        if computed_hash != event["event_hash"]:
            raise VErr("E_HASH")

        if not isinstance(event.get("signature"), str) or not HEX128_RE.fullmatch(event["signature"]):
            raise VErr("E_SIGNATURE")

        # Genesis event
        if seq == 1:
            if kind != "key_rotated":
                raise VErr("E_KEY")
            new_key = payload["new_key"]
            if payload.get("previous_key_id") is not None:
                raise VErr("E_KEY")
            if actor != new_key["key_id"]:
                raise VErr("E_KEY")
            if not _signature_ok(new_key["public_key"], bytes.fromhex(event["event_hash"]), event["signature"]):
                raise VErr("E_SIGNATURE")
            proof_obj = {
                "ledger_id": ledger_id,
                "previous_key_id": None,
                "new_key": new_key,
            }
            if not _signature_ok(new_key["public_key"], _canonical_bytes(proof_obj), payload["new_key_proof"]):
                raise VErr("E_SIGNATURE")
            if new_key["key_id"] in self.keys:
                raise VErr("E_KEY")
            self.keys[new_key["key_id"]] = new_key
            self.active_key_id = new_key["key_id"]
            self.active_key_obj = new_key
            rec = {"hash": event["event_hash"], "kind": kind, "payload": payload, "seq": seq, "revoked": False}
            self.events.append(rec)
            self.by_hash[rec["hash"]] = rec
            return

        if self.active_key_obj is None:
            raise VErr("E_KEY")
        if actor != self.active_key_id:
            raise VErr("E_KEY")
        if not _signature_ok(self.active_key_obj["public_key"], bytes.fromhex(event["event_hash"]), event["signature"]):
            raise VErr("E_SIGNATURE")

        if kind == "key_rotated":
            new_key = payload["new_key"]
            if payload.get("previous_key_id") != self.active_key_id:
                raise VErr("E_KEY")
            if new_key["key_id"] in self.keys:
                raise VErr("E_KEY")
            proof_obj = {
                "ledger_id": ledger_id,
                "previous_key_id": payload["previous_key_id"],
                "new_key": new_key,
            }
            if not _signature_ok(new_key["public_key"], _canonical_bytes(proof_obj), payload["new_key_proof"]):
                raise VErr("E_SIGNATURE")
            self.keys[new_key["key_id"]] = new_key
            self.active_key_id = new_key["key_id"]
            self.active_key_obj = new_key
        elif kind == "task_defined":
            task_id = payload["task_id"]
            if task_id in self.task_ids:
                raise VErr("E_DUPLICATE")
            self.task_ids.append(task_id)
        elif kind == "submission_registered":
            sid = payload["submission_id"]
            if sid in self.submission_ids:
                raise VErr("E_DUPLICATE")
            task = self._resolve_ref_record(payload["task_ref"], "task_defined")
            self.submission_ids.append(sid)
            self.submission_task_hash[sid] = task["hash"]
        elif kind == "receipt_recorded":
            rid = payload["receipt_id"]
            if rid in self.receipt_ids:
                raise VErr("E_DUPLICATE")
            task = self._resolve_ref_record(payload["task_ref"], "task_defined")
            submission = self._resolve_ref_record(payload["submission_ref"], "submission_registered")
            sid = submission["payload"]["submission_id"]
            if self.submission_task_hash.get(sid) != task["hash"]:
                raise VErr("E_VERDICT")
            if payload["evaluator_id"] != task["payload"]["evaluator_id"] or payload["evaluator_version"] != task["payload"]["evaluator_version"]:
                raise VErr("E_PAYLOAD")
            self.receipt_ids.append(rid)
            self.receipt_submission_hash[rid] = submission["hash"]
            self.receipt_task_hash[rid] = task["hash"]
        elif kind == "verdict_issued":
            vid = payload["verdict_id"]
            if vid in self.verdict_ids:
                raise VErr("E_DUPLICATE")
            task = self._resolve_ref_record(payload["task_ref"], "task_defined")
            submission = self._resolve_ref_record(payload["submission_ref"], "submission_registered")
            receipt = self._resolve_ref_record(payload["receipt_ref"], "receipt_recorded")
            sid = submission["payload"]["submission_id"]
            rid = receipt["payload"]["receipt_id"]
            if (
                self.submission_task_hash.get(sid) != task["hash"]
                or self.receipt_task_hash.get(rid) != task["hash"]
                or self.receipt_submission_hash.get(rid) != submission["hash"]
            ):
                raise VErr("E_VERDICT")
            result = payload["result"]
            if result in ("PASS", "FAIL") and not payload["evidence_refs"]:
                raise VErr("E_PAYLOAD")
            previous = self.verdicts_by_submission.get(sid, [])
            if not previous:
                if "supersedes" in payload:
                    raise VErr("E_VERDICT")
            else:
                if "supersedes" not in payload:
                    raise VErr("E_VERDICT")
                sup_hash = _parse_event_ref(payload["supersedes"])
                if sup_hash != previous[-1] or sup_hash not in self.by_hash:
                    raise VErr("E_VERDICT")
                sup_rec = self.by_hash[sup_hash]
                if sup_rec["kind"] != "verdict_issued":
                    raise VErr("E_VERDICT")
            self.verdict_ids.append(vid)
            self.verdicts_by_submission.setdefault(sid, []).append(event["event_hash"])
        elif kind == "revoked":
            target_hash = _parse_event_ref(payload["target_ref"])
            target = self.by_hash.get(target_hash)
            if target is None:
                raise VErr("E_REF")
            if target["kind"] not in (
                "task_defined", "submission_registered", "receipt_recorded", "verdict_issued"
            ):
                raise VErr("E_REVOKE")
            if target["revoked"]:
                raise VErr("E_REVOKE")
            target["revoked"] = True
            self.revoked_hashes.append(target_hash)
        elif kind == "migration_declared":
            if payload["from_schema"] == payload["to_schema"]:
                raise VErr("E_PAYLOAD")
            self.migrations.append({
                "from_schema": payload["from_schema"],
                "to_schema": payload["to_schema"],
            })

        rec = {"hash": event["event_hash"], "kind": kind, "payload": payload, "seq": seq, "revoked": False}
        self.events.append(rec)
        self.by_hash[rec["hash"]] = rec

    def summary(self):
        active_verdicts = {}
        for sid in self.submission_ids:
            sub_rec = None
            # locate submission record through event list
            for rec in self.events:
                if rec["kind"] == "submission_registered" and rec["payload"].get("submission_id") == sid:
                    sub_rec = rec
                    break
            if sub_rec is None or sub_rec["revoked"]:
                continue
            task_hash = self.submission_task_hash.get(sid)
            task_rec = self.by_hash.get(task_hash)
            if task_rec is None or task_rec["revoked"]:
                continue
            chosen = None
            for vhash in reversed(self.verdicts_by_submission.get(sid, [])):
                vrec = self.by_hash.get(vhash)
                if vrec is None or vrec["revoked"]:
                    continue
                # find linked receipt from verdict payload
                receipt_hash = vrec["payload"]["receipt_ref"]["event_hash"]
                rrec = self.by_hash.get(receipt_hash)
                if rrec is None or rrec["revoked"]:
                    continue
                chosen = vrec
                break
            if chosen is not None:
                active_verdicts[sid] = {
                    "verdict_id": chosen["payload"]["verdict_id"],
                    "result": chosen["payload"]["result"],
                }
        return {
            "ledger_id": self.ledger_id,
            "events": len(self.events),
            "active_key_id": self.active_key_id,
            "task_ids": list(self.task_ids),
            "submission_ids": list(self.submission_ids),
            "receipt_ids": list(self.receipt_ids),
            "verdict_ids": list(self.verdict_ids),
            "active_verdicts": active_verdicts,
            "revoked_event_hashes": list(self.revoked_hashes),
            "migrations": list(self.migrations),
        }


def validate_events(events):
    try:
        if not isinstance(events, list) or not events:
            raise VErr("E_SCHEMA")
        state = LedgerState()
        for event in events:
            state.apply_event(event)
        return True, state.summary(), None
    except VErr as exc:
        return False, None, exc.code


def run_vectors(path):
    with open(path, "r", encoding="utf-8") as fh:
        doc = json.load(fh)
    results = []
    for vec in doc.get("vectors", []):
        ok, summary, err = validate_events(vec.get("events"))
        if ok:
            results.append({"id": vec.get("id"), "valid": True, "summary": summary})
        else:
            results.append({"id": vec.get("id"), "valid": False, "error_code": err})
    return {"implementation": "py-cleanroom-v0", "results": results}


def selftest():
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    pub_expected = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    sig_expected = (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    pub = ed25519_public_from_seed(seed)
    sig = ed25519_sign(seed, b"")
    ok = (
        pub.hex() == pub_expected
        and sig.hex() == sig_expected
        and ed25519_verify(pub, b"", sig)
        and not ed25519_verify(pub, b"x", sig)
    )
    print("ED25519_RFC8032_VECTOR_1 %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--vectors")
    parser.add_argument("--selftest", action="store_true")
    args = parser.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.vectors:
        parser.error("--vectors or --selftest required")
    out = run_vectors(args.vectors)
    sys.stdout.write(json.dumps(out, ensure_ascii=False, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
