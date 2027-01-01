#!/usr/bin/env python3
"""CANGZENG Kernel v0 reference verifier and Ed25519 reference helper.

This is a self-contained, stdlib-only reference implementation for
`kernel/v0/SPEC.md`. It is deliberately small and readable; it is a
conformance reference, not a hardened production signer.

Run:
  python kernel/v0/verify.py --selftest
  python kernel/v0/verify.py --vectors kernel/v0/vectors.json
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

SCHEMA = "cangzeng.kernel.event/v0"
ZERO_HASH = "0" * 64
NS_BY_KIND = {
    "key_rotated": "evidence",
    "revoked": "evidence",
    "migration_declared": "evidence",
    "task_defined": "verdict",
    "submission_registered": "verdict",
    "receipt_recorded": "verdict",
    "verdict_issued": "verdict",
}
HEX64 = re.compile(r"^[0-9a-f]{64}$")
LEDGER_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
KEY_ID = re.compile(r"^key:[a-z0-9][a-z0-9._-]{1,63}$")
OBJ_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}$")
EVENT_ID = re.compile(r"^evt:[0-9a-f]{64}$")
SCHEMA_VERSION = re.compile(r"^cangzeng\.kernel\.event/v[0-9]+$")
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")


class KernelError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def fail(code: str, message: str):
    raise KernelError(code, message)


# ---------------------------------------------------------------------------
# Ed25519 (pure Python reference; verified against RFC 8032 test vector 1)
# ---------------------------------------------------------------------------
P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = (-121665 * pow(121666, P - 2, P)) % P
I = pow(2, (P - 1) // 4, P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    x = pow(xx, (P + 3) // 8, P)
    if (x * x - xx) % P != 0:
        x = (x * I) % P
    if x % 2 != 0:
        x = P - x
    return x


BY = 4 * pow(5, P - 2, P) % P
BX = _xrecover(BY)
BASE = (BX, BY)


def _ed_add(p1, p2):
    x1, y1 = p1
    x2, y2 = p2
    den = D * x1 * x2 * y1 * y2 % P
    x3 = (x1 * y2 + x2 * y1) * pow(1 + den, P - 2, P) % P
    y3 = (y1 * y2 + x1 * x2) * pow(1 - den, P - 2, P) % P
    return (x3, y3)


def _scalarmult(pt, e: int):
    if e == 0:
        return (0, 1)
    q = _scalarmult(pt, e // 2)
    q = _ed_add(q, q)
    if e & 1:
        q = _ed_add(q, pt)
    return q


def _encode_point(pt) -> bytes:
    x, y = pt
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _decode_point(raw: bytes):
    if len(raw) != 32:
        return None
    val = int.from_bytes(raw, "little")
    sign = val >> 255
    y = val & ((1 << 255) - 1)
    if y >= P:
        return None
    x = _xrecover(y)
    if x & 1 != sign:
        x = P - x
    if (-x * x + y * y - 1 - D * x * x * y * y) % P != 0:
        return None
    return (x, y)


def _secret_expand(seed: bytes):
    if len(seed) != 32:
        raise ValueError("ed25519 seed must be 32 bytes")
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], "little")
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def ed_public_key(seed: bytes) -> bytes:
    a, _ = _secret_expand(seed)
    return _encode_point(_scalarmult(BASE, a))


def ed_sign(seed: bytes, message: bytes) -> bytes:
    a, prefix = _secret_expand(seed)
    pub = _encode_point(_scalarmult(BASE, a))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % L
    r_enc = _encode_point(_scalarmult(BASE, r))
    k = int.from_bytes(hashlib.sha512(r_enc + pub + message).digest(), "little") % L
    s = (r + k * a) % L
    return r_enc + s.to_bytes(32, "little")


def ed_verify(pub: bytes, message: bytes, sig: bytes) -> bool:
    if len(pub) != 32 or len(sig) != 64:
        return False
    a_pt = _decode_point(pub)
    r_pt = _decode_point(sig[:32])
    if a_pt is None or r_pt is None:
        return False
    s = int.from_bytes(sig[32:], "little")
    if s >= L:
        return False
    k = int.from_bytes(hashlib.sha512(sig[:32] + pub + message).digest(), "little") % L
    lhs = _scalarmult(BASE, s)
    rhs = _ed_add(r_pt, _scalarmult(a_pt, k))
    return lhs == rhs


def ed_selftest() -> None:
    seed = bytes.fromhex("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
    want_pk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a"
    want_sig = (
        "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
        "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"
    )
    pk = ed_public_key(seed).hex()
    sig = ed_sign(seed, b"").hex()
    if pk != want_pk:
        raise AssertionError(f"RFC8032 public key mismatch: {pk}")
    if sig != want_sig:
        raise AssertionError(f"RFC8032 signature mismatch: {sig}")
    if not ed_verify(bytes.fromhex(pk), b"", bytes.fromhex(sig)):
        raise AssertionError("RFC8032 verify failed")
    if ed_verify(bytes.fromhex(pk), b"x", bytes.fromhex(sig)):
        raise AssertionError("RFC8032 negative verify failed")


# ---------------------------------------------------------------------------
# Canonical JSON and basic validators
# ---------------------------------------------------------------------------
def _check_json_value(v):
    if v is None or isinstance(v, bool) or isinstance(v, str):
        return
    if isinstance(v, int):
        return
    if isinstance(v, float):
        fail("E_CANONICAL", "floating-point numbers are forbidden in kernel v0")
    if isinstance(v, list):
        for item in v:
            _check_json_value(item)
        return
    if isinstance(v, dict):
        for k, val in v.items():
            if not isinstance(k, str):
                fail("E_CANONICAL", "object keys must be strings")
            _check_json_value(val)
        return
    fail("E_CANONICAL", f"unsupported JSON type: {type(v).__name__}")


def canonical_bytes(obj) -> bytes:
    _check_json_value(obj)
    text = json.dumps(
        obj,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )
    return text.encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _reject_duplicate_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            fail("E_CANONICAL", f"duplicate JSON key: {key}")
        out[key] = value
    return out


def strict_loads(raw: str):
    return json.loads(raw, object_pairs_hook=_reject_duplicate_keys)


def _is_nonempty_str(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _validate_artifact(obj):
    if not isinstance(obj, dict):
        fail("E_PAYLOAD", "artifact must be an object")
    allowed = {"sha256", "media_type", "locator"}
    if set(obj) - allowed or not {"sha256", "media_type"} <= set(obj):
        fail("E_PAYLOAD", "artifact fields invalid")
    if not isinstance(obj["sha256"], str) or not HEX64.match(obj["sha256"]):
        fail("E_PAYLOAD", "artifact sha256 must be 64 lowercase hex")
    if not _is_nonempty_str(obj["media_type"]):
        fail("E_PAYLOAD", "artifact media_type must be non-empty")
    if "locator" in obj and not _is_nonempty_str(obj["locator"]):
        fail("E_PAYLOAD", "artifact locator must be non-empty when present")


def _validate_event_ref(ref):
    if not isinstance(ref, dict) or set(ref) != {"event_id", "event_hash"}:
        fail("E_REF", "event_ref must have exactly event_id and event_hash")
    if not isinstance(ref["event_id"], str) or not EVENT_ID.match(ref["event_id"]):
        fail("E_REF", "event_id must be evt:<64 lowercase hex>")
    if not isinstance(ref["event_hash"], str) or not HEX64.match(ref["event_hash"]):
        fail("E_REF", "event_hash must be 64 lowercase hex")
    if ref["event_id"] != "evt:" + ref["event_hash"]:
        fail("E_REF", "event_id does not match event_hash")


def _validate_cross_ref(ref):
    if not isinstance(ref, dict) or set(ref) != {"ledger_id", "event_id", "event_hash"}:
        fail("E_SCHEMA", "cross-ledger ref must have exactly ledger_id, event_id, event_hash")
    if not isinstance(ref["ledger_id"], str) or not LEDGER_ID.match(ref["ledger_id"]):
        fail("E_SCHEMA", "cross-ledger ref ledger_id invalid")
    if not isinstance(ref["event_id"], str) or not EVENT_ID.match(ref["event_id"]):
        fail("E_SCHEMA", "cross-ledger ref event_id invalid")
    if not isinstance(ref["event_hash"], str) or not HEX64.match(ref["event_hash"]):
        fail("E_SCHEMA", "cross-ledger ref event_hash invalid")
    if ref["event_id"] != "evt:" + ref["event_hash"]:
        fail("E_REF", "cross-ledger ref event_id does not match event_hash")


def _validate_key(key):
    if not isinstance(key, dict) or set(key) != {"key_id", "alg", "public_key", "fingerprint"}:
        fail("E_KEY", "key object must have key_id, alg, public_key, fingerprint")
    if not isinstance(key["key_id"], str) or not KEY_ID.match(key["key_id"]):
        fail("E_KEY", "key_id invalid")
    if key["alg"] != "ed25519":
        fail("E_KEY", "v0 supports alg=ed25519 only")
    if not isinstance(key["public_key"], str) or not HEX64.match(key["public_key"]):
        fail("E_KEY", "public_key must be 32-byte lowercase hex (64 chars)")
    try:
        raw = bytes.fromhex(key["public_key"])
    except ValueError:
        fail("E_KEY", "public_key is not valid hex")
    if len(raw) != 32 or _decode_point(raw) is None:
        fail("E_KEY", "public_key is not a valid ed25519 point")
    want_fp = sha256_hex(b"ed25519\x00" + raw)
    if key["fingerprint"] != want_fp:
        fail("E_KEY", "fingerprint does not match ed25519 public key")


def _validate_payload(kind: str, payload):
    if not isinstance(payload, dict):
        fail("E_PAYLOAD", "payload must be an object")

    def exact(required, optional=()):
        keys = set(payload)
        req = set(required)
        opt = set(optional)
        if not req <= keys or keys - req - opt:
            fail("E_PAYLOAD", f"{kind} payload fields invalid")

    if kind == "task_defined":
        exact(
            [
                "task_id", "statement", "inputs", "predicate",
                "evaluator_id", "evaluator_version", "resource_bounds",
            ]
        )
        if not isinstance(payload["task_id"], str) or not OBJ_ID.match(payload["task_id"]):
            fail("E_PAYLOAD", "task_id invalid")
        _validate_artifact(payload["statement"])
        if not isinstance(payload["inputs"], list):
            fail("E_PAYLOAD", "inputs must be a list")
        for a in payload["inputs"]:
            _validate_artifact(a)
        _validate_artifact(payload["predicate"])
        if not _is_nonempty_str(payload["evaluator_id"]):
            fail("E_PAYLOAD", "evaluator_id must be non-empty")
        if not _is_nonempty_str(payload["evaluator_version"]):
            fail("E_PAYLOAD", "evaluator_version must be non-empty")
        if not isinstance(payload["resource_bounds"], dict) or not payload["resource_bounds"]:
            fail("E_PAYLOAD", "resource_bounds must be a non-empty object")

    elif kind == "submission_registered":
        exact(["submission_id", "task_ref", "artifacts"])
        if not isinstance(payload["submission_id"], str) or not OBJ_ID.match(payload["submission_id"]):
            fail("E_PAYLOAD", "submission_id invalid")
        _validate_event_ref(payload["task_ref"])
        if not isinstance(payload["artifacts"], list) or not payload["artifacts"]:
            fail("E_PAYLOAD", "artifacts must be a non-empty list")
        for a in payload["artifacts"]:
            _validate_artifact(a)

    elif kind == "receipt_recorded":
        exact(
            [
                "receipt_id", "task_ref", "submission_ref", "artifacts",
                "exit_code", "raw_output", "environment_digest",
                "evaluator_id", "evaluator_version",
            ]
        )
        if not isinstance(payload["receipt_id"], str) or not OBJ_ID.match(payload["receipt_id"]):
            fail("E_PAYLOAD", "receipt_id invalid")
        _validate_event_ref(payload["task_ref"])
        _validate_event_ref(payload["submission_ref"])
        if not isinstance(payload["artifacts"], list) or not payload["artifacts"]:
            fail("E_PAYLOAD", "artifacts must be a non-empty list")
        for a in payload["artifacts"]:
            _validate_artifact(a)
        if not _is_int(payload["exit_code"]):
            fail("E_PAYLOAD", "exit_code must be an integer")
        _validate_artifact(payload["raw_output"])
        if not isinstance(payload["environment_digest"], str) or not DIGEST.match(payload["environment_digest"]):
            fail("E_PAYLOAD", "environment_digest must be sha256:<64 hex>")
        if not _is_nonempty_str(payload["evaluator_id"]):
            fail("E_PAYLOAD", "evaluator_id must be non-empty")
        if not _is_nonempty_str(payload["evaluator_version"]):
            fail("E_PAYLOAD", "evaluator_version must be non-empty")

    elif kind == "verdict_issued":
        exact(
            [
                "verdict_id", "task_ref", "submission_ref", "receipt_ref",
                "result", "evidence_refs", "reason_code",
            ],
            optional=["supersedes"],
        )
        if not isinstance(payload["verdict_id"], str) or not OBJ_ID.match(payload["verdict_id"]):
            fail("E_PAYLOAD", "verdict_id invalid")
        _validate_event_ref(payload["task_ref"])
        _validate_event_ref(payload["submission_ref"])
        _validate_event_ref(payload["receipt_ref"])
        if payload["result"] not in ("PASS", "FAIL", "UNDECIDED"):
            fail("E_PAYLOAD", "result must be PASS/FAIL/UNDECIDED")
        if not isinstance(payload["evidence_refs"], list):
            fail("E_PAYLOAD", "evidence_refs must be a list")
        for a in payload["evidence_refs"]:
            _validate_artifact(a)
        if payload["result"] in ("PASS", "FAIL") and not payload["evidence_refs"]:
            fail("E_PAYLOAD", "PASS/FAIL requires at least one evidence_ref")
        if not _is_nonempty_str(payload["reason_code"]):
            fail("E_PAYLOAD", "reason_code must be non-empty")
        if "supersedes" in payload:
            _validate_event_ref(payload["supersedes"])

    elif kind == "revoked":
        exact(["target_ref", "reason_code"])
        _validate_event_ref(payload["target_ref"])
        if not _is_nonempty_str(payload["reason_code"]):
            fail("E_PAYLOAD", "reason_code must be non-empty")

    elif kind == "key_rotated":
        exact(["new_key", "previous_key_id", "reason_code", "new_key_proof"])
        _validate_key(payload["new_key"])
        if payload["previous_key_id"] is not None:
            if not isinstance(payload["previous_key_id"], str) or not KEY_ID.match(payload["previous_key_id"]):
                fail("E_PAYLOAD", "previous_key_id must be key:<id> or null")
        if not _is_nonempty_str(payload["reason_code"]):
            fail("E_PAYLOAD", "reason_code must be non-empty")
        proof = payload["new_key_proof"]
        if not isinstance(proof, str) or not re.match(r"^[0-9a-f]{128}$", proof):
            fail("E_PAYLOAD", "new_key_proof must be 128 lowercase hex")

    elif kind == "migration_declared":
        exact(["from_schema", "to_schema"], optional=["migration_artifact", "note"])
        if not isinstance(payload["from_schema"], str) or not SCHEMA_VERSION.match(payload["from_schema"]):
            fail("E_PAYLOAD", "from_schema invalid")
        if not isinstance(payload["to_schema"], str) or not SCHEMA_VERSION.match(payload["to_schema"]):
            fail("E_PAYLOAD", "to_schema invalid")
        if payload["from_schema"] == payload["to_schema"]:
            fail("E_PAYLOAD", "from_schema and to_schema must differ")
        if "migration_artifact" in payload:
            _validate_artifact(payload["migration_artifact"])
        if "note" in payload and not _is_nonempty_str(payload["note"]):
            fail("E_PAYLOAD", "note must be non-empty when present")
    else:
        fail("E_SCHEMA", f"unknown event kind: {kind}")


UNSIGNED_REQUIRED = {
    "schema", "ledger_id", "seq", "prev_hash", "namespace", "kind",
    "actor_key_id", "timestamp", "payload",
}
RECORD_KEYS = UNSIGNED_REQUIRED | {"signature", "event_hash"}
RECORD_OPTIONAL = {"depends_on"}


def unsigned_event(record: dict) -> dict:
    return {k: v for k, v in record.items() if k not in ("signature", "event_hash")}


def event_hash_of(record: dict) -> str:
    return sha256_hex(canonical_bytes(unsigned_event(record)))


def rotation_binding_bytes(ledger_id: str, previous_key_id, new_key: dict) -> bytes:
    return canonical_bytes({
        "ledger_id": ledger_id,
        "previous_key_id": previous_key_id,
        "new_key": new_key,
    })


def validate_log(records: list) -> dict:
    if not isinstance(records, list):
        fail("E_SCHEMA", "log must be a list of records")
    state = {
        "ledger_id": None,
        "active_key_id": None,
        "keys": {},
        "events": {},
        "tasks": {},
        "submissions": {},
        "receipts": {},
        "verdicts": {},
        "latest_verdict": {},
        "revoked": set(),
        "migrations": [],
    }
    prev_hash = ZERO_HASH
    for idx, rec in enumerate(records, start=1):
        if not isinstance(rec, dict):
            fail("E_SCHEMA", "record must be an object")
        keys = set(rec)
        if not UNSIGNED_REQUIRED <= keys or "signature" not in keys or "event_hash" not in keys:
            fail("E_SCHEMA", "record missing required envelope fields")
        if keys - RECORD_KEYS - RECORD_OPTIONAL:
            fail("E_SCHEMA", "record has unknown top-level fields")
        if rec["schema"] != SCHEMA:
            fail("E_SCHEMA", "unsupported event schema")
        if not isinstance(rec["ledger_id"], str) or not LEDGER_ID.match(rec["ledger_id"]):
            fail("E_SCHEMA", "ledger_id invalid")
        if state["ledger_id"] is None:
            state["ledger_id"] = rec["ledger_id"]
        elif rec["ledger_id"] != state["ledger_id"]:
            fail("E_SCHEMA", "all events in one log must share ledger_id")
        if not _is_int(rec["seq"]) or rec["seq"] != idx:
            fail("E_SEQUENCE", f"seq must be contiguous starting at 1; expected {idx}")
        if not isinstance(rec["prev_hash"], str) or not HEX64.match(rec["prev_hash"]):
            fail("E_CHAIN", "prev_hash must be 64 hex")
        if rec["prev_hash"] != prev_hash:
            fail("E_CHAIN", "prev_hash does not match previous event_hash")
        kind = rec["kind"]
        if not isinstance(kind, str) or kind not in NS_BY_KIND:
            fail("E_SCHEMA", f"unknown or invalid kind: {kind!r}")
        if rec["namespace"] != NS_BY_KIND[kind]:
            fail("E_SCHEMA", "namespace does not match kind")
        if not isinstance(rec["actor_key_id"], str) or not KEY_ID.match(rec["actor_key_id"]):
            fail("E_SCHEMA", "actor_key_id invalid")
        if not isinstance(rec["timestamp"], str) or not TIMESTAMP.match(rec["timestamp"]):
            fail("E_SCHEMA", "timestamp must be YYYY-MM-DDTHH:MM:SSZ")
        try:
            datetime.datetime.strptime(rec["timestamp"], "%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            fail("E_SCHEMA", "timestamp is not a valid UTC date-time")
        if "depends_on" in rec:
            if not isinstance(rec["depends_on"], list):
                fail("E_SCHEMA", "depends_on must be a list")
            for ref in rec["depends_on"]:
                _validate_cross_ref(ref)
        _validate_payload(kind, rec["payload"])
        computed = event_hash_of(rec)
        if not isinstance(rec["event_hash"], str) or rec["event_hash"] != computed:
            fail("E_HASH", "event_hash does not match canonical unsigned event")
        if not isinstance(rec["signature"], str) or not re.match(r"^[0-9a-f]{128}$", rec["signature"]):
            fail("E_SIGNATURE", "signature must be 128 lowercase hex")
        sig = bytes.fromhex(rec["signature"])
        try:
            sig_digest = bytes.fromhex(computed)
        except ValueError:
            fail("E_HASH", "event_hash is not valid hex")

        # Identity / signature checks.
        if idx == 1:
            if kind != "key_rotated":
                fail("E_KEY", "first event must be a key_rotated genesis event")
            payload = rec["payload"]
            if payload["previous_key_id"] is not None:
                fail("E_KEY", "genesis key_rotated must have previous_key_id=null")
            new_key = payload["new_key"]
            if rec["actor_key_id"] != new_key["key_id"]:
                fail("E_KEY", "genesis actor_key_id must equal new_key.key_id")
            pub = bytes.fromhex(new_key["public_key"])
            if not ed_verify(pub, sig_digest, sig):
                fail("E_SIGNATURE", "genesis event signature does not verify with new key")
            binding = rotation_binding_bytes(rec["ledger_id"], None, new_key)
            if not ed_verify(pub, binding, bytes.fromhex(payload["new_key_proof"])):
                fail("E_SIGNATURE", "genesis new_key_proof does not verify with new key")
            state["keys"][new_key["key_id"]] = new_key
            state["active_key_id"] = new_key["key_id"]
        else:
            active = state["keys"][state["active_key_id"]]
            if rec["actor_key_id"] != active["key_id"]:
                fail("E_KEY", "actor_key_id is not the active key")
            pub = bytes.fromhex(active["public_key"])
            if not ed_verify(pub, sig_digest, sig):
                fail("E_SIGNATURE", "event signature does not verify with active key")
            if kind == "key_rotated":
                payload = rec["payload"]
                new_key = payload["new_key"]
                if payload["previous_key_id"] != active["key_id"]:
                    fail("E_KEY", "previous_key_id must equal active key_id")
                if new_key["key_id"] in state["keys"]:
                    fail("E_KEY", "new_key.key_id already registered")
                new_pub = bytes.fromhex(new_key["public_key"])
                binding = rotation_binding_bytes(
                    rec["ledger_id"], payload["previous_key_id"], new_key
                )
                if not ed_verify(new_pub, binding, bytes.fromhex(payload["new_key_proof"])):
                    fail("E_SIGNATURE", "new_key_proof does not verify with new key")
                state["keys"][new_key["key_id"]] = new_key
                state["active_key_id"] = new_key["key_id"]

        # depends_on: validate local resolution; external refs stay opaque.
        for ref in rec.get("depends_on", []):
            if ref["ledger_id"] == state["ledger_id"]:
                target = state["events"].get(ref["event_hash"])
                if target is None:
                    fail("E_DEPENDENCY", "same-ledger depends_on target not found earlier")
                if target["event_id"] != ref["event_id"]:
                    fail("E_DEPENDENCY", "same-ledger depends_on event_id mismatch")
            # Cross-ledger refs are opaque: shape checked, no fetch, no "latest".

        def resolve(ref, expected_kinds, code="E_REF"):
            target = state["events"].get(ref["event_hash"])
            if target is None:
                fail(code, "referenced event not found earlier in this ledger")
            if target["kind"] not in expected_kinds:
                fail(code, f"referenced event kind {target['kind']} not allowed here")
            if target["event_hash"] in state["revoked"]:
                fail(code, "referenced event is revoked")
            return target

        payload = rec["payload"]
        if kind == "task_defined":
            tid = payload["task_id"]
            if tid in state["tasks"]:
                fail("E_DUPLICATE", f"duplicate task_id: {tid}")
            state["tasks"][tid] = {
                "event_hash": computed,
                "evaluator_id": payload["evaluator_id"],
                "evaluator_version": payload["evaluator_version"],
            }
        elif kind == "submission_registered":
            sid = payload["submission_id"]
            if sid in state["submissions"]:
                fail("E_DUPLICATE", f"duplicate submission_id: {sid}")
            tgt = resolve(payload["task_ref"], {"task_defined"})
            task_id = None
            for tid, info in state["tasks"].items():
                if info["event_hash"] == tgt["event_hash"]:
                    task_id = tid
                    break
            if task_id is None:
                fail("E_REF", "task_ref does not point to a registered task")
            state["submissions"][sid] = {"event_hash": computed, "task_id": task_id}
        elif kind == "receipt_recorded":
            rid = payload["receipt_id"]
            if rid in state["receipts"]:
                fail("E_DUPLICATE", f"duplicate receipt_id: {rid}")
            tgt_task = resolve(payload["task_ref"], {"task_defined"})
            tgt_sub = resolve(payload["submission_ref"], {"submission_registered"})
            task_id = next(
                (tid for tid, info in state["tasks"].items()
                 if info["event_hash"] == tgt_task["event_hash"]), None
            )
            sub_id = next(
                (sid for sid, info in state["submissions"].items()
                 if info["event_hash"] == tgt_sub["event_hash"]), None
            )
            if task_id is None or sub_id is None or state["submissions"][sub_id]["task_id"] != task_id:
                fail("E_REF", "task/submission references do not agree")
            tinfo = state["tasks"][task_id]
            if (payload["evaluator_id"] != tinfo["evaluator_id"]
                    or payload["evaluator_version"] != tinfo["evaluator_version"]):
                fail("E_PAYLOAD", "receipt evaluator does not match task evaluator binding")
            state["receipts"][rid] = {
                "event_hash": computed,
                "task_id": task_id,
                "submission_id": sub_id,
            }
        elif kind == "verdict_issued":
            vid = payload["verdict_id"]
            if vid in state["verdicts"]:
                fail("E_DUPLICATE", f"duplicate verdict_id: {vid}")
            tgt_task = resolve(payload["task_ref"], {"task_defined"})
            tgt_sub = resolve(payload["submission_ref"], {"submission_registered"})
            tgt_rec = resolve(payload["receipt_ref"], {"receipt_recorded"})
            task_id = next(
                (tid for tid, info in state["tasks"].items()
                 if info["event_hash"] == tgt_task["event_hash"]), None
            )
            sub_id = next(
                (sid for sid, info in state["submissions"].items()
                 if info["event_hash"] == tgt_sub["event_hash"]), None
            )
            rec_id = next(
                (rid for rid, info in state["receipts"].items()
                 if info["event_hash"] == tgt_rec["event_hash"]), None
            )
            if task_id is None or sub_id is None or rec_id is None:
                fail("E_REF", "verdict references could not be resolved")
            if (state["submissions"][sub_id]["task_id"] != task_id
                    or state["receipts"][rec_id]["task_id"] != task_id
                    or state["receipts"][rec_id]["submission_id"] != sub_id):
                fail("E_VERDICT", "verdict task/submission/receipt chain does not agree")
            prev_v = state["latest_verdict"].get(sub_id)
            sup = payload.get("supersedes")
            if prev_v is None:
                if sup is not None:
                    fail("E_VERDICT", "supersedes present without a previous verdict")
            else:
                if sup is None:
                    fail("E_VERDICT", "supersedes required when a previous verdict exists")
                prev_event_hash = state["verdicts"][prev_v]["event_hash"]
                if sup["event_hash"] != prev_event_hash:
                    fail("E_VERDICT", "supersedes must reference the latest previous verdict")
            state["verdicts"][vid] = {
                "event_hash": computed,
                "task_id": task_id,
                "submission_id": sub_id,
                "receipt_id": rec_id,
            }
            state["latest_verdict"][sub_id] = vid
        elif kind == "revoked":
            target_hash = payload["target_ref"]["event_hash"]
            tgt = state["events"].get(target_hash)
            if tgt is None:
                fail("E_REF", "revoked target not found earlier in this ledger")
            if tgt["kind"] not in (
                "task_defined", "submission_registered", "receipt_recorded", "verdict_issued"
            ):
                fail("E_REVOKE", "v0 may revoke task/submission/receipt/verdict events only")
            if target_hash in state["revoked"]:
                fail("E_REVOKE", "target already revoked")
            state["revoked"].add(target_hash)
        elif kind == "migration_declared":
            state["migrations"].append({
                "event_hash": computed,
                "from_schema": payload["from_schema"],
                "to_schema": payload["to_schema"],
            })

        state["events"][computed] = {
            "seq": idx,
            "kind": kind,
            "event_id": "evt:" + computed,
            "event_hash": computed,
        }
        prev_hash = computed

    # Summary: effective verdicts require the latest verdict and its whole
    # task/submission/receipt chain to be unrevoked.
    active = {}
    for sid, vid in sorted(state["latest_verdict"].items()):
        vinfo = state["verdicts"][vid]
        if vinfo["event_hash"] in state["revoked"]:
            continue
        if state["submissions"][sid]["event_hash"] in state["revoked"]:
            continue
        if state["tasks"][vinfo["task_id"]]["event_hash"] in state["revoked"]:
            continue
        if state["receipts"][vinfo["receipt_id"]]["event_hash"] in state["revoked"]:
            continue
        rec = None
        for record in records:
            if record["event_hash"] == vinfo["event_hash"]:
                rec = record
                break
        active[sid] = {"verdict_id": vid, "result": rec["payload"]["result"]}

    return {
        "valid": True,
        "summary": {
            "ledger_id": state["ledger_id"],
            "events": len(records),
            "active_key_id": state["active_key_id"],
            "task_ids": sorted(state["tasks"]),
            "submission_ids": sorted(state["submissions"]),
            "receipt_ids": sorted(state["receipts"]),
            "verdict_ids": sorted(state["verdicts"]),
            "active_verdicts": dict(active),
            "revoked_event_hashes": sorted(state["revoked"]),
            "migrations": [
                {"from_schema": m["from_schema"], "to_schema": m["to_schema"]}
                for m in state["migrations"]
            ],
        },
    }


def run_vectors(path: Path) -> bool:
    doc = strict_loads(path.read_text(encoding="utf-8"))
    if doc.get("spec") != "cangzeng.kernel.conformance/v0":
        raise AssertionError("bad conformance spec id")
    cases = doc.get("vectors")
    if not isinstance(cases, list) or not cases:
        raise AssertionError("no vectors")
    ok = True
    for case in cases:
        cid = case["id"]
        expect = case["expect"]
        try:
            got = validate_log(case["events"])
        except KernelError as exc:
            got = {"valid": False, "error_code": exc.code, "message": exc.message}
        if expect["valid"]:
            match = got.get("valid") is True and got.get("summary") == expect["summary"]
        else:
            match = got.get("valid") is False and got.get("error_code") == expect["error_code"]
        print(("PASS " if match else "FAIL ") + cid)
        if not match:
            ok = False
            print("  expected:", json.dumps(expect, ensure_ascii=False, sort_keys=True))
            print("  got:     ", json.dumps(got, ensure_ascii=False, sort_keys=True))
    return ok


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--vectors", type=Path)
    args = ap.parse_args(argv)
    if args.selftest:
        ed_selftest()
        print("ED25519_RFC8032_VECTOR_1 PASS")
        return 0
    if args.vectors:
        ok = run_vectors(args.vectors)
        return 0 if ok else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
