#!/usr/bin/env python3
"""Build deterministic golden and poison vectors for CANGZENG Kernel v0."""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import verify as V  # noqa: E402

ZERO = V.ZERO_HASH
SPEC_OUT = "cangzeng.kernel.conformance/v0"


def h(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()


def artifact(label: str) -> dict:
    return {"sha256": h(label), "media_type": "application/octet-stream", "locator": f"fixtures/{label}"}


def make_key(seed: bytes, key_id: str) -> dict:
    pub = V.ed_public_key(seed).hex()
    return {
        "key_id": key_id,
        "alg": "ed25519",
        "public_key": pub,
        "fingerprint": hashlib.sha256(b"ed25519\x00" + bytes.fromhex(pub)).hexdigest(),
    }


SEED1 = hashlib.sha256(b"cangzeng-kernel-v0-test-key-1").digest()
SEED2 = hashlib.sha256(b"cangzeng-kernel-v0-test-key-2").digest()
SEED3 = hashlib.sha256(b"cangzeng-kernel-v0-test-key-3").digest()
KEY1 = make_key(SEED1, "key:alpha")
KEY2 = make_key(SEED2, "key:beta")
KEY3 = make_key(SEED3, "key:gamma")


class Builder:
    def __init__(self, ledger_id="ledger-demo"):
        self.ledger_id = ledger_id
        self.events = []
        self.keys = {}
        self.seeds = {}
        self.active = None
        self.tick = 0

    @property
    def prev(self):
        return self.events[-1]["event_hash"] if self.events else ZERO

    def _next_ts(self):
        self.tick += 1
        return f"2027-01-01T00:00:{self.tick:02d}Z"

    def _raw(self, kind, payload, sign_seed, actor_key_id, *,
             namespace=None, depends_on=None, seq=None, prev_hash=None,
             timestamp=None, signature=None, event_hash=None):
        rec = {
            "schema": V.SCHEMA,
            "ledger_id": self.ledger_id,
            "seq": len(self.events) + 1 if seq is None else seq,
            "prev_hash": self.prev if prev_hash is None else prev_hash,
            "namespace": namespace or V.NS_BY_KIND[kind],
            "kind": kind,
            "actor_key_id": actor_key_id,
            "timestamp": timestamp or self._next_ts(),
            "payload": payload,
        }
        if depends_on is not None:
            rec["depends_on"] = depends_on
        digest = event_hash or V.event_hash_of(rec)
        rec["event_hash"] = digest
        rec["signature"] = signature or V.ed_sign(sign_seed, bytes.fromhex(digest)).hex()
        self.events.append(rec)
        return rec

    def genesis(self, key=None, seed=SEED1):
        key = key or KEY1
        self.keys[key["key_id"]] = key
        self.seeds[key["key_id"]] = seed
        proof = V.ed_sign(
            seed, V.rotation_binding_bytes(self.ledger_id, None, key)
        ).hex()
        payload = {
            "new_key": key,
            "previous_key_id": None,
            "reason_code": "GENESIS",
            "new_key_proof": proof,
        }
        rec = self._raw("key_rotated", payload, seed, key["key_id"])
        self.active = key["key_id"]
        return rec

    def task(self, task_id="task-001", *, evaluator_id="eval://demo",
             evaluator_version="1.0.0", depends_on=None, sign_seed=None):
        payload = {
            "task_id": task_id,
            "statement": artifact("statement"),
            "inputs": [artifact("input-1")],
            "predicate": artifact("predicate"),
            "evaluator_id": evaluator_id,
            "evaluator_version": evaluator_version,
            "resource_bounds": {"max_wall_seconds": 60, "max_bytes": 1000000},
        }
        return self._raw("task_defined", payload,
                         sign_seed or self.seeds[self.active], self.active,
                         depends_on=depends_on)

    def rotation_payload(self, new_key, new_seed, previous_key_id, proof_seed=None):
        proof = V.ed_sign(
            proof_seed or new_seed,
            V.rotation_binding_bytes(self.ledger_id, previous_key_id, new_key),
        ).hex()
        return {
            "new_key": new_key,
            "previous_key_id": previous_key_id,
            "reason_code": "ROTATE",
            "new_key_proof": proof,
        }

    def rotate(self, new_key=None, new_seed=SEED2):
        new_key = new_key or KEY2
        payload = self.rotation_payload(new_key, new_seed, self.active)
        rec = self._raw("key_rotated", payload, self.seeds[self.active], self.active)
        self.keys[new_key["key_id"]] = new_key
        self.seeds[new_key["key_id"]] = new_seed
        self.active = new_key["key_id"]
        return rec

    def submission(self, task_rec, submission_id="sub-001", *, sign_seed=None):
        payload = {
            "submission_id": submission_id,
            "task_ref": {"event_id": "evt:" + task_rec["event_hash"], "event_hash": task_rec["event_hash"]},
            "artifacts": [artifact("submission-artifact")],
        }
        return self._raw("submission_registered", payload,
                         sign_seed or self.seeds[self.active], self.active)

    def receipt(self, task_rec, sub_rec, receipt_id="receipt-001", *,
                evaluator_version="1.0.0", exit_code=0, sign_seed=None):
        payload = {
            "receipt_id": receipt_id,
            "task_ref": {"event_id": "evt:" + task_rec["event_hash"], "event_hash": task_rec["event_hash"]},
            "submission_ref": {"event_id": "evt:" + sub_rec["event_hash"], "event_hash": sub_rec["event_hash"]},
            "artifacts": [artifact("submission-artifact")],
            "exit_code": exit_code,
            "raw_output": artifact("raw-output"),
            "environment_digest": "sha256:" + h("environment"),
            "evaluator_id": "eval://demo",
            "evaluator_version": evaluator_version,
        }
        return self._raw("receipt_recorded", payload,
                         sign_seed or self.seeds[self.active], self.active)

    def verdict(self, task_rec, sub_rec, rec_rec, verdict_id="verdict-001",
                result="PASS", *, evidence_refs=None, supersedes=None,
                sign_seed=None):
        payload = {
            "verdict_id": verdict_id,
            "task_ref": {"event_id": "evt:" + task_rec["event_hash"], "event_hash": task_rec["event_hash"]},
            "submission_ref": {"event_id": "evt:" + sub_rec["event_hash"], "event_hash": sub_rec["event_hash"]},
            "receipt_ref": {"event_id": "evt:" + rec_rec["event_hash"], "event_hash": rec_rec["event_hash"]},
            "result": result,
            "evidence_refs": evidence_refs if evidence_refs is not None else [artifact("evidence")],
            "reason_code": "ACCEPTED" if result == "PASS" else "CHECKED",
        }
        if supersedes is not None:
            payload["supersedes"] = {
                "event_id": "evt:" + supersedes["event_hash"],
                "event_hash": supersedes["event_hash"],
            }
        return self._raw("verdict_issued", payload,
                         sign_seed or self.seeds[self.active], self.active)

    def revoke(self, target_rec, reason_code="REVOKED", sign_seed=None):
        payload = {
            "target_ref": {"event_id": "evt:" + target_rec["event_hash"],
                           "event_hash": target_rec["event_hash"]},
            "reason_code": reason_code,
        }
        return self._raw("revoked", payload,
                         sign_seed or self.seeds[self.active], self.active)

    def migrate(self, from_schema="cangzeng.kernel.event/v0",
                to_schema="cangzeng.kernel.event/v1", sign_seed=None):
        payload = {"from_schema": from_schema, "to_schema": to_schema,
                   "note": "declared future migration; v0 does not rewrite history"}
        return self._raw("migration_declared", payload,
                         sign_seed or self.seeds[self.active], self.active)


def full_pass_chain(ledger_id="ledger-demo"):
    b = Builder(ledger_id)
    gen = b.genesis()
    task = b.task()
    sub = b.submission(task)
    rec = b.receipt(task, sub)
    ver = b.verdict(task, sub, rec)
    return b, gen, task, sub, rec, ver


def expect_summary(events):
    return V.validate_log(events)["summary"]


def build_vectors():
    vectors = []

    def golden(cid, b, title):
        got = V.validate_log(b.events)
        assert got["valid"] is True
        vectors.append({
            "id": cid,
            "kind": "golden",
            "title": title,
            "events": b.events,
            "expect": {"valid": True, "summary": got["summary"]},
        })

    def poison(cid, events, error_code, title):
        try:
            got = V.validate_log(events)
        except V.KernelError as exc:
            actual = exc.code
        else:
            actual = "VALID"
        assert actual == error_code, f"{cid}: expected {error_code}, got {actual}"
        vectors.append({
            "id": cid,
            "kind": "poison",
            "title": title,
            "events": events,
            "expect": {"valid": False, "error_code": error_code},
        })

    # ---------------- golden ----------------
    b, *_ = full_pass_chain()
    golden("G01-task-pass-pipeline", b, "完整闭环：task → submission → receipt → PASS")

    b = Builder()
    b.genesis()
    b.rotate()
    b.task("task-rot")
    golden("G02-key-rotation", b, "钥匙轮换后由新钥匙签发任务")

    b = Builder()
    b.genesis()
    peer_hash = h("peer-ledger-event")
    b.task("task-cross", depends_on=[{
        "ledger_id": "peer-ledger",
        "event_id": "evt:" + peer_hash,
        "event_hash": peer_hash,
    }])
    golden("G03-cross-ledger-depends-on", b, "跨账引用形：ledger_id + event_id + event_hash")

    b, gen, task, sub, rec, ver = full_pass_chain()
    b.revoke(ver)
    golden("G04-revoke-active-verdict", b, "撤回当前判定后有效判定为空")

    b, gen, task, sub, rec, ver = full_pass_chain()
    b.verdict(task, sub, rec, "verdict-002", "FAIL", supersedes=ver)
    golden("G05-verdict-supersedes", b, "新判定 supersedes 旧判定，旧事件保留")

    b = Builder()
    b.genesis()
    b.task("task-mig")
    b.migrate()
    golden("G06-migration-declared", b, "迁移以新事件声明，不改写历史")

    # ---------------- poison ----------------
    b, gen, task, sub, rec, ver = full_pass_chain()
    ev = copy.deepcopy(b.events)
    ev[1]["payload"]["task_id"] = "task-999"
    poison("P01-tampered-payload", ev, "E_HASH", "改 payload 不重算哈希")

    b = Builder()
    b.genesis()
    payload = {
        "task_id": "task-bad-prev", "statement": artifact("s"), "inputs": [],
        "predicate": artifact("p"), "evaluator_id": "eval://demo",
        "evaluator_version": "1.0.0", "resource_bounds": {"max_wall_seconds": 1},
    }
    b._raw("task_defined", payload, SEED1, KEY1["key_id"],
           prev_hash="1" * 64, seq=2)
    poison("P02-prev-hash-mismatch", b.events, "E_CHAIN", "prev_hash 与前一条 event_hash 不符")

    b = Builder()
    b.genesis()
    payload = {
        "task_id": "task-seq", "statement": artifact("s"), "inputs": [],
        "predicate": artifact("p"), "evaluator_id": "eval://demo",
        "evaluator_version": "1.0.0", "resource_bounds": {"max_wall_seconds": 1},
    }
    b._raw("task_defined", payload, SEED1, KEY1["key_id"], seq=3)
    poison("P03-sequence-gap", b.events, "E_SEQUENCE", "seq 不连续")

    b, *_ = full_pass_chain()
    ev = copy.deepcopy(b.events)
    ev[-1]["signature"] = ("0" if ev[-1]["signature"][0] != "0" else "1") + ev[-1]["signature"][1:]
    poison("P04-bad-signature", ev, "E_SIGNATURE", "签名被篡改")

    b = Builder()
    b.genesis()
    payload = {
        "task_id": "task-key", "statement": artifact("s"), "inputs": [],
        "predicate": artifact("p"), "evaluator_id": "eval://demo",
        "evaluator_version": "1.0.0", "resource_bounds": {"max_wall_seconds": 1},
    }
    b._raw("task_defined", payload, SEED2, KEY2["key_id"])
    poison("P05-wrong-actor-key", b.events, "E_KEY", "非当前活跃钥匙签发")

    b = Builder()
    b.genesis()
    task = b.task("task-no-receipt")
    sub = b.submission(task)
    payload = {
        "verdict_id": "verdict-001",
        "task_ref": {"event_id": "evt:" + task["event_hash"], "event_hash": task["event_hash"]},
        "submission_ref": {"event_id": "evt:" + sub["event_hash"], "event_hash": sub["event_hash"]},
        "receipt_ref": {"event_id": "evt:" + h("missing"), "event_hash": h("missing")},
        "result": "PASS",
        "evidence_refs": [artifact("evidence")],
        "reason_code": "ACCEPTED",
    }
    b._raw("verdict_issued", payload, SEED1, KEY1["key_id"])
    poison("P06-verdict-missing-receipt", b.events, "E_REF", "判定引用不存在的收据")

    b = Builder()
    b.genesis()
    task = b.task("task-empty-evidence")
    sub = b.submission(task)
    rec = b.receipt(task, sub)
    b.verdict(task, sub, rec, evidence_refs=[])
    poison("P07-pass-without-evidence", b.events, "E_PAYLOAD", "PASS 判定没有证据引用")

    b = Builder()
    b.genesis()
    b.task("task-dup")
    b.task("task-dup")
    poison("P08-duplicate-task-id", b.events, "E_DUPLICATE", "重复 task_id")

    b = Builder()
    b.genesis()
    b.task("task-latest", depends_on=[{
        "ledger_id": "peer-ledger", "event_id": "latest", "event_hash": h("x")
    }])
    poison("P09-cross-ref-latest", b.events, "E_SCHEMA", "跨账引用禁止 latest")

    b = Builder()
    b.genesis()
    b.task("task-mismatch", depends_on=[{
        "ledger_id": "peer-ledger", "event_id": "evt:" + h("other"), "event_hash": h("x")
    }])
    poison("P10-cross-ref-hash-mismatch", b.events, "E_REF", "跨账引用 event_id 与 event_hash 不一致")

    b = Builder()
    b.genesis()
    payload = {
        "target_ref": {"event_id": "evt:" + h("nope"), "event_hash": h("nope")},
        "reason_code": "REVOKED",
    }
    b._raw("revoked", payload, SEED1, KEY1["key_id"])
    poison("P11-revoke-unknown", b.events, "E_REF", "撤回不存在的事件")

    b = Builder()
    gen = b.genesis()
    b.revoke(gen)
    poison("P12-revoke-key-rotated", b.events, "E_REVOKE", "v0 不允许撤回钥匙轮换事件")

    b = Builder()
    gen = b.genesis()
    payload = b.rotation_payload(KEY2, SEED2, KEY1["key_id"])
    b._raw("key_rotated", payload, SEED2, KEY1["key_id"])
    poison("P13-rotation-signed-by-new-key", b.events, "E_SIGNATURE", "轮换事件必须由旧活跃钥匙签名")

    b = Builder()
    gen = b.genesis()
    payload = b.rotation_payload(KEY2, SEED2, KEY1["key_id"], proof_seed=SEED1)
    b._raw("key_rotated", payload, SEED1, KEY1["key_id"])
    poison("P14-rotation-bad-new-key-proof", b.events, "E_SIGNATURE", "new_key_proof 未由新钥匙签名")

    b = Builder()
    b.genesis()
    task = b.task("task-eval")
    sub = b.submission(task)
    b.receipt(task, sub, evaluator_version="9.9.9")
    poison("P15-receipt-evaluator-mismatch", b.events, "E_PAYLOAD", "收据评估器版本与任务定义不符")

    b = Builder()
    b.genesis()
    b.task("task-float")
    b.events[-1]["payload"]["resource_bounds"]["ratio"] = 1.5
    poison("P16-float-forbidden", b.events, "E_CANONICAL", "核心禁用浮点数")

    b = Builder()
    b.genesis()
    b._raw("task_registered", {}, SEED1, KEY1["key_id"], namespace="verdict")
    poison("P17-unknown-kind", b.events, "E_SCHEMA", "未知事件类型")

    b = Builder()
    b.genesis()
    payload = {
        "task_id": "task-ns", "statement": artifact("s"), "inputs": [],
        "predicate": artifact("p"), "evaluator_id": "eval://demo",
        "evaluator_version": "1.0.0", "resource_bounds": {"max_wall_seconds": 1},
    }
    b._raw("task_defined", payload, SEED1, KEY1["key_id"], namespace="evidence")
    poison("P18-wrong-namespace", b.events, "E_SCHEMA", "事件命名空间与类型不符")

    b, gen, task, sub, rec, ver = full_pass_chain()
    bad_sup = copy.deepcopy(task)
    b.verdict(task, sub, rec, "verdict-002", "FAIL", supersedes=bad_sup)
    poison("P19-supersedes-wrong-event", b.events, "E_VERDICT", "supersedes 必须指向同提交上一条判定")

    b = Builder()
    b.genesis()
    b.migrate("cangzeng.kernel.event/v0", "cangzeng.kernel.event/v0")
    poison("P20-migration-same-schema", b.events, "E_PAYLOAD", "迁移前后 schema 不得相同")

    b = Builder()
    b.genesis()
    task = b.task("task-dup-sub")
    b.submission(task, "sub-dup")
    b.submission(task, "sub-dup")
    poison("P21-duplicate-submission-id", b.events, "E_DUPLICATE", "重复 submission_id")

    b = Builder()
    b.genesis()
    task1 = b.task("task-1")
    sub1 = b.submission(task1, "sub-1")
    rec1 = b.receipt(task1, sub1, "receipt-1")
    task2 = b.task("task-2")
    payload = {
        "verdict_id": "verdict-bad-chain",
        "task_ref": {"event_id": "evt:" + task2["event_hash"], "event_hash": task2["event_hash"]},
        "submission_ref": {"event_id": "evt:" + sub1["event_hash"], "event_hash": sub1["event_hash"]},
        "receipt_ref": {"event_id": "evt:" + rec1["event_hash"], "event_hash": rec1["event_hash"]},
        "result": "PASS",
        "evidence_refs": [artifact("evidence")],
        "reason_code": "ACCEPTED",
    }
    b._raw("verdict_issued", payload, SEED1, KEY1["key_id"])
    poison("P22-verdict-chain-mismatch", b.events, "E_VERDICT", "verdict 的 task/submission/receipt 不匹配")

    return {"spec": SPEC_OUT, "generated_by": "kernel/v0/build_vectors.py", "vectors": vectors}


def main():
    doc = build_vectors()
    out = HERE / "vectors.json"
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"WROTE {out.name}: {len(doc['vectors'])} vectors "
          f"({sum(1 for v in doc['vectors'] if v['kind']=='golden')} golden, "
          f"{sum(1 for v in doc['vectors'] if v['kind']=='poison')} poison)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
