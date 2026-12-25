#!/usr/bin/env python3
"""Validate the frozen ARTIFACT_OPEN batch manifest (read-only inventory).

The manifest is a historical snapshot. CI checks that it is internally
consistent and that every listed task still exists with the same acceptance
anchor. --strict-current additionally requires the manifest to equal the
current ARTIFACT_OPEN set in tasks.json (used when freezing, not in CI).
"""
import argparse
import copy
import hashlib
import json
import sys
import tempfile
from pathlib import Path

MANIFEST_REL = Path("data/artifact-open-manifest-2026-12-25.json")
DOC_REL = Path("docs/ARTIFACT-OPEN-BATCH-2026-12-25.md")
SCHEMA = "aml-artifact-open-manifest/v1"
MANIFEST_ID = "ARTIFACT-OPEN-2026-12-25"
CLASSES = ("artifact", "external", "recompute")


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def sha256_bytes(raw):
    return hashlib.sha256(raw).hexdigest()


def is_hex64(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def load_json(path, errors):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        errors.append(f"cannot read JSON {path}: {exc}")
        return None


def check_manifest(root, strict_current=False):
    root = Path(root)
    errors = []
    manifest = load_json(root / MANIFEST_REL, errors)
    if manifest is None:
        return errors
    tasks_doc = load_json(root / "tasks.json", errors)
    if tasks_doc is None:
        return errors

    if manifest.get("schema") != SCHEMA:
        errors.append(f"schema: expected {SCHEMA}, got {manifest.get('schema')!r}")
    if manifest.get("manifest_id") != MANIFEST_ID:
        errors.append(f"manifest_id: expected {MANIFEST_ID}, got {manifest.get('manifest_id')!r}")
    if manifest.get("source") != "tasks.json":
        errors.append("source: must be tasks.json")
    if not isinstance(manifest.get("frozen_at"), str) or not manifest["frozen_at"].endswith("Z"):
        errors.append("frozen_at: must be a UTC timestamp ending in Z")
    if not is_hex64(manifest.get("source_tasks_sha256")):
        errors.append("source_tasks_sha256: not a sha256 hex digest")
    if not is_hex64(manifest.get("manifest_sha256")):
        errors.append("manifest_sha256: not a sha256 hex digest")

    body = copy.deepcopy(manifest)
    claimed = body.pop("manifest_sha256", None)
    actual = sha256_bytes(canon(body))
    if claimed != actual:
        errors.append(f"manifest_sha256 mismatch: claimed={claimed} actual={actual}")

    tasks = manifest.get("tasks")
    if not isinstance(tasks, list):
        errors.append("tasks: must be a list")
        return errors

    ids = [t.get("task_id") for t in tasks if isinstance(t, dict)]
    if len(ids) != len(tasks):
        errors.append("tasks: every entry must be an object")
    if len(set(ids)) != len(ids):
        errors.append("tasks: duplicate task_id")
    if ids != sorted(ids):
        errors.append("tasks: entries must be sorted by task_id")

    if manifest.get("task_count") != len(tasks):
        errors.append(f"task_count: {manifest.get('task_count')} != {len(tasks)}")
    row_ids = {t.get("row_id") for t in tasks if isinstance(t, dict)}
    if manifest.get("row_count") != len(row_ids):
        errors.append(f"row_count: {manifest.get('row_count')} != {len(row_ids)}")

    counts = {c: sum(1 for t in tasks if isinstance(t, dict) and t.get("class") == c) for c in CLASSES}
    if manifest.get("class_counts") != counts:
        errors.append(f"class_counts: {manifest.get('class_counts')!r} != {counts!r}")
    modes = {}
    for t in tasks:
        if not isinstance(t, dict):
            continue
        key = t.get("acceptance_mode") or "null"
        modes[key] = modes.get(key, 0) + 1
    if manifest.get("acceptance_mode_counts") != dict(sorted(modes.items())):
        errors.append("acceptance_mode_counts mismatch")
    adm = {"false": 0, "true": 0}
    for t in tasks:
        if isinstance(t, dict):
            adm["true" if t.get("closure_admissible") else "false"] += 1
    if manifest.get("closure_admissible_counts") != adm:
        errors.append("closure_admissible_counts mismatch")
    for key, field in (
        ("acceptance_predicate_count", "acceptance_predicate"),
        ("acceptance_sha256_count", "acceptance_sha256"),
        ("statement_sha256_count", "statement_sha256"),
    ):
        n = sum(1 for t in tasks if isinstance(t, dict) and t.get(field))
        if manifest.get(key) != n:
            errors.append(f"{key}: {manifest.get(key)} != {n}")

    by_id = {c.get("task_id"): c for c in tasks_doc.get("cards", []) if isinstance(c, dict)}
    current_open = {c.get("task_id") for c in tasks_doc.get("cards", []) if c.get("state") == "ARTIFACT_OPEN"}

    if strict_current:
        raw_tasks = (root / "tasks.json").read_bytes()
        if sha256_bytes(raw_tasks) != manifest.get("source_tasks_sha256"):
            errors.append("strict-current: tasks.json bytes differ from source_tasks_sha256")
        if current_open != set(ids):
            errors.append(
                f"strict-current: ARTIFACT_OPEN set differs (manifest-only={len(set(ids)-current_open)}, current-only={len(current_open-set(ids))})"
            )

    seen = set()
    for i, t in enumerate(tasks):
        if not isinstance(t, dict):
            continue
        tid = t.get("task_id")
        tag = f"tasks[{i}] {tid}"
        if not isinstance(tid, str) or not tid.strip():
            errors.append(f"{tag}: bad task_id")
            continue
        if not is_hex64(t.get("card_sha256")):
            errors.append(f"{tag}: card_sha256 missing or invalid")
        cls = t.get("class")
        if cls not in CLASSES:
            errors.append(f"{tag}: unknown class {cls!r}")
        if not isinstance(t.get("closure_admissible"), bool):
            errors.append(f"{tag}: closure_admissible must be bool")
        if cls == "artifact":
            if not t.get("acceptance_mode") or not t.get("acceptance_predicate"):
                errors.append(f"{tag}: artifact requires acceptance_mode and acceptance_predicate")
            if not is_hex64(t.get("acceptance_sha256")):
                errors.append(f"{tag}: artifact requires acceptance_sha256")
        elif cls == "external":
            origin = t.get("origin") or {}
            if origin.get("source") != "OEIS" or not origin.get("source_id"):
                errors.append(f"{tag}: external requires OEIS origin with source_id")
            if not is_hex64(t.get("statement_sha256")):
                errors.append(f"{tag}: external requires statement_sha256")
        elif cls == "recompute":
            if not t.get("pinned_command") or not t.get("expected_output"):
                errors.append(f"{tag}: recompute requires pinned_command and expected_output")

        card = by_id.get(tid)
        if card is None:
            errors.append(f"{tag}: task_id not found in tasks.json")
            continue
        for field in ("row_id", "slot_id", "class", "acceptance_mode", "acceptance_sha256", "statement_sha256"):
            if t.get(field) != card.get(field):
                errors.append(f"{tag}: {field} changed vs tasks.json")
        if cls == "recompute" and (
            t.get("pinned_command") != card.get("pinned_command")
            or t.get("expected_output") != card.get("expected_output")
        ):
            errors.append(f"{tag}: recompute pinned command/output changed vs tasks.json")
        if strict_current and t.get("card_sha256") != sha256_bytes(canon(card)):
            errors.append(f"{tag}: card_sha256 does not match current card (strict-current)")
        seen.add(tid)

    # The frozen doc is part of the delivery and must quote the same digest/counts.
    doc_path = root / DOC_REL
    if not doc_path.exists():
        errors.append(f"missing doc {DOC_REL}")
    else:
        doc = doc_path.read_text(encoding="utf-8")
        for needle in (
            manifest.get("manifest_sha256", ""),
            manifest.get("source_tasks_sha256", ""),
            f"**{manifest.get('task_count')}** 张",
            f"**{manifest.get('row_count')}** 行",
        ):
            if needle and needle not in doc:
                errors.append(f"doc {DOC_REL} missing marker {needle!r}")

    if strict_current:
        extra = current_open - seen
        if extra:
            errors.append(f"strict-current: {len(extra)} ARTIFACT_OPEN tasks missing from manifest")
    return errors


def selftest():
    checks = 0
    errors = []

    def ok(name, cond):
        nonlocal checks
        checks += 1
        if not cond:
            errors.append(name)

    def card(tid, cls, *, mode=None, pred=None, asha=None, ssha=None, origin=None, cmd=None, out=None):
        c = {
            "task_id": tid,
            "row_id": tid.split("/")[0] if "/" in tid else tid,
            "slot_id": tid.split("/")[1] if "/" in tid else "T1",
            "class": cls,
            "state": "ARTIFACT_OPEN",
            "task": "Do the thing for " + tid,
            "acceptance_mode": mode,
            "acceptance_predicate": pred,
            "acceptance_sha256": asha,
            "statement_sha256": ssha,
            "origin": origin,
            "pinned_command": cmd,
            "expected_output": out,
            "submit": {"method": "pull_request"},
            "closure_admissible": cls == "recompute",
        }
        return c

    fixture = [
        card("ROW-1/A1", "artifact", mode="lean_build", pred="lake build exits 0", asha="a" * 64),
        card("EXT-OEIS-1", "external", ssha="b" * 64, origin={"source": "OEIS", "source_id": "A000001", "url": "https://oeis.org/A000001"}),
        card("ROW-2/T1", "recompute", cmd="python3 x.py", out="RESULT: PASS"),
    ]

    def write_case(tmp, cards, manifest_mut=None, doc_mut=None, reseal=False):
        root = Path(tmp)
        (root / "data").mkdir(exist_ok=True)
        (root / "docs").mkdir(exist_ok=True)
        tasks = {"cards": cards}
        raw = (json.dumps(tasks, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        (root / "tasks.json").write_bytes(raw)
        entries = []
        for c in sorted(cards, key=lambda x: x["task_id"]):
            entries.append(
                {
                    "task_id": c["task_id"],
                    "row_id": c["row_id"],
                    "slot_id": c["slot_id"],
                    "class": c["class"],
                    "task": c["task"],
                    "acceptance_mode": c.get("acceptance_mode"),
                    "acceptance_predicate": c.get("acceptance_predicate"),
                    "acceptance_sha256": c.get("acceptance_sha256"),
                    "statement_sha256": c.get("statement_sha256"),
                    "origin": c.get("origin"),
                    "pinned_command": c.get("pinned_command"),
                    "expected_output": c.get("expected_output"),
                    "submit": c.get("submit"),
                    "closure_admissible": c.get("closure_admissible"),
                    "card_sha256": sha256_bytes(canon(c)),
                }
            )
        modes = {}
        for e in entries:
            k = e["acceptance_mode"] or "null"
            modes[k] = modes.get(k, 0) + 1
        m = {
            "schema": SCHEMA,
            "manifest_id": MANIFEST_ID,
            "description": "fixture",
            "frozen_at": "2026-12-25T05:37:45Z",
            "source": "tasks.json",
            "source_tasks_sha256": sha256_bytes(raw),
            "task_count": len(entries),
            "row_count": len({e["row_id"] for e in entries}),
            "class_counts": {k: sum(1 for e in entries if e["class"] == k) for k in CLASSES},
            "acceptance_mode_counts": dict(sorted(modes.items())),
            "closure_admissible_counts": {
                "false": sum(1 for e in entries if not e["closure_admissible"]),
                "true": sum(1 for e in entries if e["closure_admissible"]),
            },
            "acceptance_predicate_count": sum(1 for e in entries if e["acceptance_predicate"]),
            "acceptance_sha256_count": sum(1 for e in entries if e["acceptance_sha256"]),
            "statement_sha256_count": sum(1 for e in entries if e["statement_sha256"]),
            "tasks": entries,
        }
        if manifest_mut:
            manifest_mut(m)
        if reseal:
            m.pop("manifest_sha256", None)
        m["manifest_sha256"] = sha256_bytes(canon(m))
        (root / MANIFEST_REL).write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        doc = (
            f"# fixture\n\n- manifest sha: `{m['manifest_sha256']}`\n"
            f"- tasks sha: `{m['source_tasks_sha256']}`\n- **{m['task_count']}** 张，**{m['row_count']}** 行\n"
        )
        if doc_mut:
            doc = doc_mut(doc)
        (root / DOC_REL).write_text(doc, encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        write_case(tmp, fixture)
        ok("good fixture strict-current", check_manifest(tmp, strict_current=True) == [])

    with tempfile.TemporaryDirectory() as tmp:
        write_case(tmp, fixture)
        p = Path(tmp) / MANIFEST_REL
        m = json.loads(p.read_text(encoding="utf-8"))
        m["manifest_sha256"] = "0" * 64
        p.write_text(json.dumps(m, ensure_ascii=False) + "\n", encoding="utf-8")
        ok("tampered digest rejected", any("manifest_sha256" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        write_case(tmp, fixture, manifest_mut=lambda m: m.__setitem__("task_count", 4))
        ok("wrong count rejected", any("task_count" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        def mutate(m):
            for t in m["tasks"]:
                if t["class"] == "artifact":
                    t["acceptance_sha256"] = "c" * 64
        write_case(tmp, fixture, manifest_mut=mutate, reseal=True)
        ok("anchor drift rejected", any("acceptance_sha256 changed" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        def mutate(m):
            m["tasks"][1]["task_id"] = "UNKNOWN-1"
            m["tasks"].sort(key=lambda x: x["task_id"])
        write_case(tmp, fixture, manifest_mut=mutate, reseal=True)
        ok("unknown id rejected", any("not found in tasks.json" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        def mutate(m):
            for t in m["tasks"]:
                if t["class"] == "artifact":
                    t["acceptance_predicate"] = None
        write_case(tmp, fixture, manifest_mut=mutate, reseal=True)
        ok("missing predicate rejected", any("requires acceptance_mode and acceptance_predicate" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        def mutate(m):
            m["tasks"].append(copy.deepcopy(m["tasks"][0]))
        write_case(tmp, fixture, manifest_mut=mutate, reseal=True)
        ok("duplicate id rejected", any("duplicate task_id" in e for e in check_manifest(tmp)))

    with tempfile.TemporaryDirectory() as tmp:
        mutable = copy.deepcopy(fixture)
        write_case(tmp, mutable)
        mutable[0]["state"] = "CLOSED"
        (Path(tmp) / "tasks.json").write_text(json.dumps({"cards": mutable}) + "\n", encoding="utf-8")
        ok("normal mode tolerates closures", not any("state" in e for e in check_manifest(tmp)))
        ok("strict mode catches closures", any("ARTIFACT_OPEN set differs" in e for e in check_manifest(tmp, strict_current=True)))

    with tempfile.TemporaryDirectory() as tmp:
        write_case(tmp, fixture, doc_mut=lambda d: d.replace("**3** 张", "**42** 张"))
        ok("stale doc count rejected", any("doc" in e for e in check_manifest(tmp)))

    if errors:
        print("ARTIFACT-OPEN-MANIFEST-SELFTEST FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print(f"ARTIFACT-OPEN-MANIFEST-SELFTEST OK {checks} checks")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--strict-current", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    if not args.check:
        ap.error("pass --check or --selftest")
    errors = check_manifest(args.root, strict_current=args.strict_current)
    if errors:
        print("ARTIFACT-OPEN-MANIFEST CHECK FAIL")
        for e in errors:
            print(" -", e)
        return 1
    m = json.loads((Path(args.root) / MANIFEST_REL).read_text(encoding="utf-8"))
    print(
        "ARTIFACT-OPEN-MANIFEST CHECK OK "
        f"tasks={m['task_count']} rows={m['row_count']} "
        f"artifact={m['class_counts']['artifact']} external={m['class_counts']['external']} recompute={m['class_counts']['recompute']} "
        f"sha={m['manifest_sha256'][:16]}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())