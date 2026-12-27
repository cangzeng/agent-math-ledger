#!/usr/bin/env python3
"""Compile the cross-ledger work-credit seed ledger.

The ledger is a derived, hash-pinned register.  It reads:

  * agent-math-ledger/data/external-receipts.json (method receipts and
    reproductions already registered in the math ledger);
  * agent-math-ledger/external-deepmind/cards.json (S1-only ARTIFACT_STATED
    cards);
  * agent-physics-ledger/docs/RECEIPT-PHY-*.md (non-closure external
    reproductions; closure receipts are excluded to avoid double payment);
  * falsification-ledger rows (latest threshold_recompute_receipt per row),
    external audit/method receipts under docs/, and the two settlement
    rehearsal receipts;
  * the two merged weijiewu8 math PRs (#63/#64) that were not in any
    receipt/T2 lane.

Weights are frozen in tools/global_credit_check.py.  The output file is
checked by tools/global_credit_check.py; this builder is provenance, not a
CI dependency (CI only sees agent-math-ledger).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

WEIGHTS = {
    "method_receipt": 4.0,
    "reproduction": 4.0,
    "s1_artifact": 2.0,
    "external_artifact": 4.0,
}
CLOSURE_WEIGHT = 4.0
REPOS = {
    "agent-math-ledger": "https://github.com/cangzeng/agent-math-ledger",
    "agent-physics-ledger": "https://github.com/cangzeng/agent-physics-ledger",
    "falsification-ledger": "https://github.com/cangzeng/falsification-ledger",
}
AUTHOR_TO_ACTOR = {
    "cangzeng": "cangzeng",
    "david8881818": "david8881818",
    "hong9great": "hong9great",
    "oliver6661818": "oliver6661818",
    "ziqingsuper": "ziqingsuper",
    "tinitbig": "tinitbig",
    "Weijie Wu": "weijiewu8",
    "weijiewu8": "weijiewu8",
}
DATE_RE = re.compile(r"(20\d\d-\d\d-\d\d)")


def git(repo: Path, *args: str, text: bool = True):
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=text,
    )
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace") if not text else proc.stderr
        raise RuntimeError(f"git {' '.join(args)} failed in {repo}: {err}")
    return proc.stdout


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha256(repo: Path, commit: str, path: str) -> str:
    data = git(repo, "show", f"{commit}:{path}", text=False)
    return hashlib.sha256(data).hexdigest()


def first_author(repo: Path, path: str) -> str:
    raw = git(repo, "log", "--follow", "--format=%an", "--reverse", "--", path)
    lines = [x.strip() for x in str(raw).splitlines() if x.strip()]
    if not lines:
        raise RuntimeError(f"no git history for {path} in {repo}")
    name = lines[0]
    if name not in AUTHOR_TO_ACTOR:
        raise RuntimeError(f"unmapped git author {name!r} for {path}")
    return AUTHOR_TO_ACTOR[name]


def first_date(repo: Path, path: str) -> str:
    raw = git(repo, "log", "--follow", "--format=%cs", "--reverse", "--", path)
    lines = [x.strip() for x in str(raw).splitlines() if x.strip()]
    if not lines:
        raise RuntimeError(f"no git date for {path}")
    return lines[0]


def date_from_text(text: str) -> str | None:
    m = DATE_RE.search(text)
    return m.group(1) if m else None


def slug(text: str) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return s[:80] or "item"


def sha256_hex(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:10]


class Ledger:
    def __init__(self, snapshots: dict[str, str]):
        self.snapshots = snapshots
        self.entries: list[dict] = []
        self.closure_entries: list[dict] = []
        self.seen_keys: set[tuple[str, str]] = set()
        self.ids: set[str] = set()

    def _add_id(self, entry_id: str):
        if entry_id in self.ids:
            raise RuntimeError(f"duplicate entry id {entry_id}")
        self.ids.add(entry_id)

    def add_work(
        self,
        *,
        actor: str,
        ledger: str,
        lane: str,
        ref: str,
        label: str,
        artifact: str,
        url: str,
        recorded_at: str,
        source_commit: str,
        evidence_sha256: str,
        note: str = "",
        dedupe_path: str | None = None,
    ):
        if actor not in AUTHOR_TO_ACTOR.values():
            raise RuntimeError(f"unknown actor {actor}")
        if lane not in WEIGHTS:
            raise RuntimeError(f"unknown lane {lane}")
        key = (ledger, dedupe_path or artifact)
        if key in self.seen_keys:
            return False
        self.seen_keys.add(key)
        entry_id = f"{lane}:{ledger}:{slug(actor)}:{slug(ref)}:{sha256_hex(ref)}"
        self._add_id(entry_id)
        self.entries.append(
            {
                "id": entry_id,
                "actor": actor,
                "ledger": ledger,
                "lane": lane,
                "ref": ref,
                "label": label,
                "artifact": artifact,
                "url": url,
                "recorded_at": recorded_at,
                "source_commit": source_commit,
                "evidence_sha256": evidence_sha256,
                "weight": WEIGHTS[lane],
                "note": note,
            }
        )
        return True

    def add_closure(
        self,
        *,
        actor: str,
        ledger: str,
        row_id: str,
        state: str,
        closed_at: str,
        source: str,
        source_commit: str,
        evidence_sha256: str,
        note: str = "",
    ):
        entry_id = f"closure:{ledger}:{row_id}"
        self._add_id(entry_id)
        self.closure_entries.append(
            {
                "id": entry_id,
                "actor": actor,
                "ledger": ledger,
                "lane": "closure",
                "row_id": row_id,
                "state": state,
                "closed_at": closed_at,
                "source": source,
                "url": f"{REPOS[ledger]}/blob/{source_commit}/{source}",
                "source_commit": source_commit,
                "evidence_sha256": evidence_sha256,
                "weight": CLOSURE_WEIGHT,
                "note": note,
            }
        )


def compile_ledger(math_root: Path, physics_root: Path, fals_root: Path) -> dict:
    roots = {
        "agent-math-ledger": math_root,
        "agent-physics-ledger": physics_root,
        "falsification-ledger": fals_root,
    }
    snapshots = {
        name: str(git(root, "rev-parse", "HEAD")).strip() for name, root in roots.items()
    }
    ledger = Ledger(snapshots)

    # 1. Math external-receipts.json: method_receipt and reproduction.
    receipts = json.loads((math_root / "data" / "external-receipts.json").read_text(encoding="utf-8"))
    for e in receipts.get("receipts", []):
        kind = e.get("kind")
        if kind == "closure_receipt":
            continue
        if kind not in ("method_receipt", "reproduction"):
            continue
        target_ledger = e.get("ledger") or "agent-math-ledger"
        if target_ledger not in roots:
            raise RuntimeError(f"unknown ledger in receipt: {target_ledger}")
        ref = e["ref"]
        target_root = roots[target_ledger]
        local = target_root / ref
        if not local.is_file():
            raise RuntimeError(f"receipt artifact missing: {target_root} / {ref}")
        url = f"{REPOS[target_ledger]}/blob/{snapshots[target_ledger]}/{ref}"
        ledger.add_work(
            actor=e["actor"],
            ledger=target_ledger,
            lane=kind,
            ref=ref,
            label=e.get("label") or ref,
            artifact=ref,
            url=url,
            recorded_at=(e.get("recorded_at") or "")[:10] or first_date(target_root, ref),
            source_commit=snapshots[target_ledger],
            evidence_sha256=sha256_file(local),
            note=(e.get("note") or "")[:300],
            dedupe_path=ref,
        )

    # 2. S1-only ARTIFACT_STATED cards (math ledger).
    cards_doc = json.loads((math_root / "external-deepmind" / "cards.json").read_text(encoding="utf-8"))
    for card in cards_doc.get("cards", []):
        if card.get("state") != "ARTIFACT_STATED":
            continue
        card_id = card["card_id"]
        rel = f"submissions/{card_id}/origin.json"
        origin_path = math_root / rel
        if not origin_path.is_file():
            raise RuntimeError(f"S1 origin missing for {card_id}")
        origin = json.loads(origin_path.read_text(encoding="utf-8"))
        actor = origin.get("submitter") or origin.get("agent")
        ledger.add_work(
            actor=actor,
            ledger="agent-math-ledger",
            lane="s1_artifact",
            ref=card_id,
            label=f"{card_id} ARTIFACT_STATED (S1-only)",
            artifact=rel,
            url=f"{REPOS['agent-math-ledger']}/blob/{snapshots['agent-math-ledger']}/{rel}",
            recorded_at=first_date(math_root, rel),
            source_commit=snapshots["agent-math-ledger"],
            evidence_sha256=sha256_file(origin_path),
            note="S1-only dual-track ARTIFACT_STATED; not a closure.",
            dedupe_path=rel,
        )

    # 3. Physics external receipts (reproductions only; closure receipts excluded).
    physics_rows = {}
    for f in sorted((physics_root / "rows").glob("PHY-*.json")):
        row = json.loads(f.read_text(encoding="utf-8"))
        physics_rows[row.get("row_id") or f.stem] = row
    for f in sorted((physics_root / "docs").glob("RECEIPT-PHY-*.md")):
        name = f.name
        if "CONTEST" in name.upper():
            continue
        rel = f"docs/{name}"
        actor = first_author(physics_root, rel)
        if actor == "cangzeng":
            continue
        rid_match = re.search(r"PHY-\d{4}", name)
        rid = rid_match.group(0) if rid_match else None
        row = physics_rows.get(rid) if rid else None
        state = (row or {}).get("certificate_status", {}).get("state")
        closure_actor = (row or {}).get("certificate_status", {}).get("closure_actor")
        if state in ("VERIFIED", "CLOSED") and actor == closure_actor:
            continue
        if "CLOSURE" in name.upper():
            continue
        ledger.add_work(
            actor=actor,
            ledger="agent-physics-ledger",
            lane="reproduction",
            ref=rid or rel,
            label=f"physics {rid or name} external reproduction ({actor})",
            artifact=rel,
            url=f"{REPOS['agent-physics-ledger']}/blob/{snapshots['agent-physics-ledger']}/{rel}",
            recorded_at=date_from_text(name) or first_date(physics_root, rel),
            source_commit=snapshots["agent-physics-ledger"],
            evidence_sha256=sha256_file(f),
            note="external clean-clone / independent reproduction receipt; not the closure receipt.",
            dedupe_path=rel,
        )

    # 4. Physics closures.
    for rid, row in sorted(physics_rows.items()):
        cs = row.get("certificate_status", {})
        state = cs.get("state")
        if state not in ("VERIFIED", "CLOSED"):
            continue
        actor = cs.get("closure_actor")
        if not actor:
            raise RuntimeError(f"physics closure without closure_actor: {rid}")
        history = row.get("history") or []
        closed_at = ""
        for h in reversed(history):
            ts = h.get("timestamp") or h.get("at") or ""
            if DATE_RE.search(str(ts)):
                closed_at = DATE_RE.search(str(ts)).group(1)
                break
        if not closed_at:
            closed_at = "2026-12-17"
        rel = f"rows/{rid}.json"
        ledger.add_closure(
            actor=actor,
            ledger="agent-physics-ledger",
            row_id=rid,
            state=state,
            closed_at=closed_at,
            source=rel,
            source_commit=snapshots["agent-physics-ledger"],
            evidence_sha256=sha256_file(physics_root / rel),
            note="physics ledger closure row; paid at the ledger's 4.0 demand unit.",
        )

    # 5. Falsification closures (currently none; future-proof).
    for f in sorted((fals_root / "rows").glob("FAL-*.json")):
        row = json.loads(f.read_text(encoding="utf-8"))
        rid = row.get("row_id") or f.stem
        state = row.get("verdict_state")
        if state in ("SURVIVED", "FALSIFIED"):
            actor = row.get("verdict_actor") or row.get("closure_actor") or ""
            if not actor:
                raise RuntimeError(f"falsification closure without actor: {rid}")
            rel = f"rows/{rid}.json"
            history = row.get("history") or []
            closed_at = DATE_RE.search(str(history[-1].get("timestamp", ""))) if history else None
            ledger.add_closure(
                actor=actor,
                ledger="falsification-ledger",
                row_id=rid,
                state=state,
                closed_at=closed_at.group(1) if closed_at else "2026-12-27",
                source=rel,
                source_commit=snapshots["falsification-ledger"],
                evidence_sha256=sha256_file(fals_root / rel),
                note="falsification verdict closure.",
            )

    # 6. Falsification threshold receipts: latest receipt event per row.
    for f in sorted((fals_root / "rows").glob("FAL-*.json")):
        row = json.loads(f.read_text(encoding="utf-8"))
        rid = row.get("row_id") or f.stem
        events = [
            h
            for h in row.get("history", [])
            if str(h.get("event", "")).startswith("threshold_recompute_receipt")
            and h.get("receipt")
        ]
        if not events:
            continue
        latest = events[-1]
        rel = latest["receipt"]
        local = fals_root / rel
        if not local.is_file():
            raise RuntimeError(f"falsification threshold receipt missing: {local}")
        actor = latest.get("actor")
        ledger.add_work(
            actor=actor,
            ledger="falsification-ledger",
            lane="method_receipt",
            ref=f"{rid}:threshold_recompute_receipt",
            label=f"falsification {rid} threshold_recompute_receipt ({actor})",
            artifact=rel,
            url=f"{REPOS['falsification-ledger']}/blob/{snapshots['falsification-ledger']}/{rel}",
            recorded_at=(DATE_RE.search(str(latest.get("timestamp", ""))) or DATE_RE.search(rel))
            and (DATE_RE.search(str(latest.get("timestamp", ""))) or DATE_RE.search(rel)).group(1)
            or first_date(fals_root, rel),
            source_commit=snapshots["falsification-ledger"],
            evidence_sha256=sha256_file(local),
            note="latest threshold recompute receipt for this row; calibration/probe only, no verdict.",
            dedupe_path=rel,
        )

    # 7. Falsification external audit/method receipts (exclude david: his rows are above).
    for f in sorted((fals_root / "docs").glob("RECEIPT-FAL-*.md")):
        rel = f"docs/{f.name}"
        actor = first_author(fals_root, rel)
        if actor in ("cangzeng", "david8881818"):
            continue
        ledger.add_work(
            actor=actor,
            ledger="falsification-ledger",
            lane="method_receipt",
            ref=f.name,
            label=f"falsification audit receipt — {f.stem}",
            artifact=rel,
            url=f"{REPOS['falsification-ledger']}/blob/{snapshots['falsification-ledger']}/{rel}",
            recorded_at=date_from_text(f.name) or first_date(fals_root, rel),
            source_commit=snapshots["falsification-ledger"],
            evidence_sha256=sha256_file(f),
            note="external audit / calibration method receipt; no verdict filed.",
            dedupe_path=rel,
        )

    # 7b. Falsification top-level receipt documents (e.g. calibration notes).
    for f in sorted((fals_root / "receipts").glob("*.md")):
        rel = f"receipts/{f.name}"
        actor = first_author(fals_root, rel)
        if actor == "cangzeng":
            continue
        ledger.add_work(
            actor=actor,
            ledger="falsification-ledger",
            lane="method_receipt",
            ref=f.name,
            label=f"falsification receipt — {f.stem}",
            artifact=rel,
            url=f"{REPOS['falsification-ledger']}/blob/{snapshots['falsification-ledger']}/{rel}",
            recorded_at=date_from_text(f.name) or first_date(fals_root, rel),
            source_commit=snapshots["falsification-ledger"],
            evidence_sha256=sha256_file(f),
            note="external calibration / method receipt; no verdict filed.",
            dedupe_path=rel,
        )

    # 8. Falsification settlement rehearsal receipts.
    for readme in sorted((fals_root / "receipts").glob("FAL-*-rehearsal-*/README.md")):
        rel = readme.relative_to(fals_root).as_posix()
        actor = first_author(fals_root, rel)
        if actor == "cangzeng":
            continue
        m = re.search(r"(FAL-\d{4})", rel)
        rid = m.group(1) if m else readme.parent.name
        ledger.add_work(
            actor=actor,
            ledger="falsification-ledger",
            lane="method_receipt",
            ref=f"{rid}:settlement-rehearsal",
            label=f"falsification {rid} settlement rehearsal receipt ({actor})",
            artifact=rel,
            url=f"{REPOS['falsification-ledger']}/blob/{snapshots['falsification-ledger']}/{rel}",
            recorded_at=date_from_text(rel) or first_date(fals_root, rel),
            source_commit=snapshots["falsification-ledger"],
            evidence_sha256=sha256_file(readme),
            note="settlement rehearsal; no verdict filed.",
            dedupe_path=str(readme.parent.relative_to(fals_root).as_posix()),
        )

    # 9. Merged weijiewu8 math artifacts not covered by receipt/T2 lanes.
    for pr_no, merge_commit, artifact, label in [
        (
            63,
            "55b5d11f8c1e52f9583e17096537972e8db64e09",
            "checker/poset_attainers_n6.py",
            "math PR #63 — restore Python 3.9 compatibility for the finite census",
        ),
        (
            64,
            "3f2c1da8b65533af8dfe9d099aab57de601dfec2",
            "QGB-02-proof.md",
            "math PR #64 — QGB-02 equality-case proof + finite cross-check",
        ),
    ]:
        ledger.add_work(
            actor="weijiewu8",
            ledger="agent-math-ledger",
            lane="external_artifact",
            ref=f"agent-math-ledger#{pr_no}",
            label=label,
            artifact=artifact,
            url=f"{REPOS['agent-math-ledger']}/pull/{pr_no}",
            recorded_at="2026-12-24",
            source_commit=merge_commit,
            evidence_sha256=git_blob_sha256(math_root, merge_commit, artifact),
            note="merged external code/proof artifact; no closure or T2 lane claimed.",
            dedupe_path=f"pr:{pr_no}:{artifact}",
        )

    entries = sorted(ledger.entries, key=lambda x: (x["ledger"], x["lane"], x["recorded_at"], x["id"]))
    closure_entries = sorted(
        ledger.closure_entries, key=lambda x: (x["ledger"], x["closed_at"], x["row_id"])
    )
    work_total = round(sum(e["weight"] for e in entries), 6)
    closure_total = round(sum(e["weight"] for e in closure_entries), 6)
    return {
        "schema": "global-credit-ledger/v1",
        "compiled_on": "2026-12-27",
        "what_this_is": (
            "Hash-pinned cross-ledger work-credit seed ledger for method receipts, "
            "reproductions, S1-only ARTIFACT_STATED cards, merged external artifacts, "
            "and non-math closures. Math closure credit and T2 draft credit stay in "
            "their own existing ledgers and are joined in tools/build_leaderboard.py."
        ),
        "source_snapshots": {
            name: {
                "commit": snapshots[name],
                "url": REPOS[name],
            }
            for name in ("agent-math-ledger", "agent-physics-ledger", "falsification-ledger")
        },
        "weights": {
            "method_receipt": WEIGHTS["method_receipt"],
            "reproduction": WEIGHTS["reproduction"],
            "s1_artifact": WEIGHTS["s1_artifact"],
            "external_artifact": WEIGHTS["external_artifact"],
            "closure": CLOSURE_WEIGHT,
        },
        "summary": {
            "work_entries": len(entries),
            "work_credit_total": work_total,
            "closure_entries": len(closure_entries),
            "closure_credit_total": closure_total,
        },
        "closure_entries": closure_entries,
        "entries": entries,
    }


def main() -> None:
    default_root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--math-root", default=str(default_root))
    ap.add_argument("--physics-root", default=str(default_root.parent / "agent-physics-ledger"))
    ap.add_argument("--falsification-root", default=str(default_root.parent / "falsification-ledger"))
    ap.add_argument(
        "--out",
        default=str(default_root / "data" / "global-credit-ledger.json"),
    )
    args = ap.parse_args()
    doc = compile_ledger(
        Path(args.math_root).resolve(),
        Path(args.physics_root).resolve(),
        Path(args.falsification_root).resolve(),
    )
    out = Path(args.out)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    counts = Counter(e["lane"] for e in doc["entries"])
    print(
        "wrote %s: work_entries=%d %s work_credit=%.1f closure_entries=%d closure_credit=%.1f"
        % (
            out,
            len(doc["entries"]),
            dict(sorted(counts.items())),
            doc["summary"]["work_credit_total"],
            len(doc["closure_entries"]),
            doc["summary"]["closure_credit_total"],
        )
    )


if __name__ == "__main__":
    main()