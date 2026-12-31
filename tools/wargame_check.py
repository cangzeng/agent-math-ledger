#!/usr/bin/env python3
"""wargame_check.py — Phase 0 war-game orchestrator (non-scoring).

This is a pure orchestrator, not a detector and not a second home for checker
selftests. For each PROMOTED candidate it copies a sandbox, runs the declared
baseline command on the clean copy, applies the declared mutation script, runs
the same command again, and requires the declared non-zero exit code and marker.

Run:
  python3 tools/wargame_check.py --selftest
  python3 tools/wargame_check.py --root . --check
  python3 tools/wargame_check.py --root . --run [--json]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

REGISTRY_REL = "data/war-games.json"
PROGRAM_REL = "docs/WAR-GAME-PROGRAM.md"
SCHEMA = "war-games/v1"
METRIC_NAME = "预注册剧本通过率（n/n）"
DEDUP_VALUES = ("PENDING", "DUPLICATE_EXISTING", "PROMOTED", "REJECTED")
REQUIRED_CANDIDATE_KEYS = (
    "id", "threat", "baseline", "mutation", "expected_failure",
    "dedup_status", "source_anchor",
)
COPY_IGNORE = shutil.ignore_patterns(
    ".git", "upstream", "__pycache__", "*.pyc", ".pytest_cache"
)
ID_RE = re.compile(r"^WG-\d{3}$")


class WargameError(Exception):
    """Registry shape or orchestration contract violation."""


def _is_nonempty_str(value) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _safe_rel_path(value) -> bool:
    if not _is_nonempty_str(value):
        return False
    p = pathlib.Path(value)
    if p.is_absolute():
        return False
    return not any(part == ".." for part in p.parts)


def _tail(text: str, limit: int = 1200) -> str:
    text = (text or "").strip()
    return text[-limit:]


def validate_candidate(candidate, index: int = 0) -> None:
    where = f"candidates[{index}]"
    if not isinstance(candidate, dict):
        raise WargameError(f"{where}: object required")
    for key in REQUIRED_CANDIDATE_KEYS:
        if key not in candidate:
            raise WargameError(f"{where}: missing required field {key}")
    cid = candidate.get("id")
    if not isinstance(cid, str) or not ID_RE.match(cid):
        raise WargameError(f"{where}: id must match WG-NNN")
    if not _is_nonempty_str(candidate.get("threat")):
        raise WargameError(f"{cid}: threat must be non-empty string")
    if not _is_nonempty_str(candidate.get("source_anchor")):
        raise WargameError(f"{cid}: source_anchor must be non-empty string")
    status = candidate.get("dedup_status")
    if status not in DEDUP_VALUES:
        raise WargameError(f"{cid}: dedup_status must be one of {DEDUP_VALUES}")

    mutation = candidate.get("mutation")
    if not isinstance(mutation, dict):
        raise WargameError(f"{cid}: mutation must be an object")
    if not _is_nonempty_str(mutation.get("description")):
        raise WargameError(f"{cid}: mutation.description must be non-empty")
    script = mutation.get("script")
    if script is not None and not _safe_rel_path(script):
        raise WargameError(f"{cid}: mutation.script must be a relative repo path")
    args = mutation.get("args", [])
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        raise WargameError(f"{cid}: mutation.args must be a list of strings")

    expected = candidate.get("expected_failure")
    if not isinstance(expected, dict):
        raise WargameError(f"{cid}: expected_failure must be an object")
    if not _is_nonempty_str(expected.get("layer")):
        raise WargameError(f"{cid}: expected_failure.layer must be non-empty")

    baseline = candidate.get("baseline")
    if status != "PROMOTED":
        if baseline is not None and not isinstance(baseline, dict):
            raise WargameError(f"{cid}: baseline must be null or an object")
        if expected.get("exit_code") is not None:
            code = expected["exit_code"]
            if type(code) is not int or code == 0:
                raise WargameError(f"{cid}: expected_failure.exit_code must be null or non-zero int")
        if expected.get("marker") is not None and not _is_nonempty_str(expected["marker"]):
            raise WargameError(f"{cid}: expected_failure.marker must be null or non-empty string")
        return

    # PROMOTED candidates must be complete enough for a real sandboxed run.
    if not isinstance(baseline, dict):
        raise WargameError(f"{cid}: PROMOTED requires a baseline object")
    command = baseline.get("command")
    if not isinstance(command, list) or not command or not all(
        _is_nonempty_str(a) for a in command
    ):
        raise WargameError(f"{cid}: baseline.command must be a non-empty argv list")
    if type(baseline.get("expect_exit")) is not int or baseline["expect_exit"] != 0:
        raise WargameError(f"{cid}: baseline.expect_exit must be 0")
    if not _safe_rel_path(script) or not script.endswith(".py"):
        raise WargameError(f"{cid}: PROMOTED requires mutation.script as a .py repo path")
    if not _is_nonempty_str(expected.get("marker")):
        raise WargameError(f"{cid}: PROMOTED requires expected_failure.marker")
    code = expected.get("exit_code")
    if type(code) is not int or code <= 0:
        raise WargameError(f"{cid}: PROMOTED requires positive expected_failure.exit_code")


def validate_registry(doc) -> None:
    if not isinstance(doc, dict):
        raise WargameError("registry: top-level JSON must be an object")
    if doc.get("schema") != SCHEMA:
        raise WargameError(f"registry: schema must be {SCHEMA}")
    if not _is_nonempty_str(doc.get("program")):
        raise WargameError("registry: program path required")
    if not _is_nonempty_str(doc.get("phase")):
        raise WargameError("registry: phase required")
    if not _is_nonempty_str(doc.get("as_of")):
        raise WargameError("registry: as_of required")
    if doc.get("metric_name") != METRIC_NAME:
        raise WargameError(f"registry: metric_name must be {METRIC_NAME!r}")
    if "检出率" in doc.get("metric_name", ""):
        raise WargameError("registry: metric must not be named 检出率")
    economics = doc.get("unmeasurable_economics")
    if not isinstance(economics, list) or not economics:
        raise WargameError("registry: unmeasurable_economics must be a non-empty list")
    seen_metrics = set()
    for i, item in enumerate(economics):
        if not isinstance(item, dict):
            raise WargameError(f"unmeasurable_economics[{i}]: object required")
        if not _is_nonempty_str(item.get("id")):
            raise WargameError(f"unmeasurable_economics[{i}]: id required")
        if item["id"] in seen_metrics:
            raise WargameError(f"unmeasurable_economics[{i}]: duplicate id")
        seen_metrics.add(item["id"])
        if item.get("status") != "UNMEASURED":
            raise WargameError(
                f"unmeasurable_economics[{i}]: status must remain UNMEASURED"
            )
    candidates = doc.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise WargameError("registry: candidates must be a non-empty list")
    if type(doc.get("candidate_count")) is not int or doc["candidate_count"] != len(candidates):
        raise WargameError("registry: candidate_count must equal len(candidates)")
    seen_ids = set()
    for i, candidate in enumerate(candidates):
        validate_candidate(candidate, i)
        cid = candidate["id"]
        if cid in seen_ids:
            raise WargameError(f"registry: duplicate candidate id {cid}")
        seen_ids.add(cid)


def load_registry(root: pathlib.Path) -> dict:
    path = root / REGISTRY_REL
    if not path.is_file():
        raise WargameError(f"missing {REGISTRY_REL}")
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise WargameError(f"registry parse error: {exc}") from exc
    validate_registry(doc)
    return doc


def check_repo(root: pathlib.Path) -> dict:
    doc = load_registry(root)
    if doc.get("program") != PROGRAM_REL:
        raise WargameError(f"registry.program must be {PROGRAM_REL}")
    if not (root / PROGRAM_REL).is_file():
        raise WargameError(f"missing {PROGRAM_REL}")
    return doc


def _run(cmd, cwd, timeout):
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=False,
    )


def run_sandboxed(root: pathlib.Path, candidate: dict, timeout: float = 120.0) -> dict:
    validate_candidate(candidate)
    cid = candidate["id"]
    if candidate["dedup_status"] != "PROMOTED":
        raise WargameError(
            f"{cid}: dedup_status is {candidate['dedup_status']}; only PROMOTED can run"
        )
    root = pathlib.Path(root).resolve()
    if not root.is_dir():
        raise WargameError(f"root is not a directory: {root}")
    result = {
        "id": cid,
        "dedup_status": "PROMOTED",
        "status": "ERROR",
        "expected_layer": candidate["expected_failure"]["layer"],
        "expected_exit_code": candidate["expected_failure"]["exit_code"],
        "baseline_exit_code": None,
        "mutation_exit_code": None,
        "post_mutation_exit_code": None,
        "marker_found": False,
        "detail": "",
    }
    with tempfile.TemporaryDirectory(prefix="wargame-") as td:
        sandbox = pathlib.Path(td) / "repo"
        shutil.copytree(root, sandbox, ignore=COPY_IGNORE)
        baseline = candidate["baseline"]
        command = [
            arg.replace("{root}", str(sandbox)) for arg in baseline["command"]
        ]
        try:
            base = _run(command, sandbox, timeout)
        except subprocess.TimeoutExpired:
            result["status"] = "TIMEOUT"
            result["detail"] = "baseline timed out"
            return result
        result["baseline_exit_code"] = base.returncode
        if base.returncode != baseline["expect_exit"]:
            result["status"] = "BASELINE_FAILED"
            result["detail"] = _tail(base.stdout + "\n" + base.stderr)
            return result

        script = (sandbox / candidate["mutation"]["script"]).resolve()
        try:
            script.relative_to(sandbox.resolve())
        except ValueError:
            result["status"] = "MUTATION_ERROR"
            result["detail"] = "mutation script escapes sandbox"
            return result
        if not script.is_file():
            result["status"] = "MUTATION_ERROR"
            result["detail"] = f"mutation script missing in sandbox: {candidate['mutation']['script']}"
            return result
        mutation_cmd = [
            sys.executable, str(script), "--root", str(sandbox),
            *candidate["mutation"].get("args", []),
        ]
        try:
            mut = _run(mutation_cmd, sandbox, timeout)
        except subprocess.TimeoutExpired:
            result["status"] = "TIMEOUT"
            result["detail"] = "mutation timed out"
            return result
        result["mutation_exit_code"] = mut.returncode
        if mut.returncode != 0:
            result["status"] = "MUTATION_ERROR"
            result["detail"] = _tail(mut.stdout + "\n" + mut.stderr) or "mutation exited non-zero"
            return result

        try:
            post = _run(command, sandbox, timeout)
        except subprocess.TimeoutExpired:
            result["status"] = "TIMEOUT"
            result["detail"] = "post-mutation run timed out"
            return result
        result["post_mutation_exit_code"] = post.returncode
        output = (post.stdout or "") + "\n" + (post.stderr or "")
        marker = candidate["expected_failure"]["marker"]
        result["marker_found"] = marker in output
        if post.returncode == 0:
            result["status"] = "UNDETECTED"
            result["detail"] = _tail(output)
        elif post.returncode != result["expected_exit_code"]:
            result["status"] = "WRONG_FAILURE_LAYER"
            result["detail"] = _tail(output)
        elif not result["marker_found"]:
            result["status"] = "WRONG_FAILURE_LAYER"
            result["detail"] = _tail(output)
        else:
            result["status"] = "DETECTED"
        return result


def run_registry(root: pathlib.Path, timeout: float = 120.0) -> dict:
    doc = load_registry(root)
    results = []
    for candidate in doc["candidates"]:
        if candidate["dedup_status"] == "PROMOTED":
            results.append(run_sandboxed(root, candidate, timeout))
        else:
            results.append({
                "id": candidate["id"],
                "dedup_status": candidate["dedup_status"],
                "status": "SKIPPED_" + candidate["dedup_status"],
                "expected_layer": candidate["expected_failure"]["layer"],
            })
    promoted = sum(1 for c in doc["candidates"] if c["dedup_status"] == "PROMOTED")
    executed = sum(1 for r in results if r["dedup_status"] == "PROMOTED")
    detected = sum(1 for r in results if r["status"] == "DETECTED")
    failed = executed - detected
    return {
        "schema": "wargame-runs/v1",
        "registry_schema": SCHEMA,
        "candidate_count": len(doc["candidates"]),
        "promoted": promoted,
        "executed": executed,
        "skipped": len(doc["candidates"]) - executed,
        "detected": detected,
        "failed": failed,
        "metric_name": METRIC_NAME,
        "pass_rate": f"{detected}/{promoted}",
        "results": results,
    }


def selftest() -> None:
    checks = []

    def check_case(name, cond):
        checks.append((name, bool(cond)))

    base_program = """{
  "schema": "war-games/v1",
  "program": "docs/WAR-GAME-PROGRAM.md",
  "phase": "PHASE0_SKELETON",
  "as_of": "2026-12-31",
  "candidate_count": 1,
  "metric_name": "预注册剧本通过率（n/n）",
  "unmeasurable_economics": [
    {"id": "real_stake_same_operator_collusion", "status": "UNMEASURED", "note": "t"}
  ],
  "candidates": [
    {
      "id": "WG-001",
      "threat": "fixture threat",
      "baseline": null,
      "mutation": {"script": null, "description": "fixture plan"},
      "expected_failure": {"layer": "fixture layer", "exit_code": null, "marker": null},
      "dedup_status": "PENDING",
      "source_anchor": "fixture anchor"
    }
  ]
}"""

    with tempfile.TemporaryDirectory(prefix="wargame-selftest-") as td:
        fixture = pathlib.Path(td) / "fixture"
        fixture.mkdir()
        (fixture / "state.txt").write_text("clean", encoding="utf-8")
        (fixture / "docs").mkdir()
        (fixture / "docs" / "WAR-GAME-PROGRAM.md").write_text("fixture policy\n", encoding="utf-8")
        (fixture / "data").mkdir()
        (fixture / "check.py").write_text(
            "import argparse, pathlib, sys\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--root', default='.')\n"
            "a = p.parse_args()\n"
            "s = (pathlib.Path(a.root) / 'state.txt').read_text(encoding='utf-8')\n"
            "if s == 'clean':\n"
            "    print('OK clean')\n"
            "    sys.exit(0)\n"
            "print('FAIL expected mutant detected')\n"
            "sys.exit(3)\n",
            encoding="utf-8",
        )
        (fixture / "mutate.py").write_text(
            "import argparse, pathlib\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--root', default='.')\n"
            "a = p.parse_args()\n"
            "(pathlib.Path(a.root) / 'state.txt').write_text('tampered', encoding='utf-8')\n",
            encoding="utf-8",
        )
        (fixture / "noop_mutate.py").write_text(
            "import argparse, pathlib\n"
            "p = argparse.ArgumentParser()\n"
            "p.add_argument('--root', default='.')\n"
            "a = p.parse_args()\n"
            "(pathlib.Path(a.root) / 'state.txt').write_text('clean', encoding='utf-8')\n",
            encoding="utf-8",
        )
        (fixture / "crash_mutate.py").write_text(
            "import sys\nprint('mutator failed')\nsys.exit(7)\n",
            encoding="utf-8",
        )

        good = {
            "id": "WG-001",
            "threat": "fixture threat",
            "baseline": {
                "command": [sys.executable, "check.py", "--root", "{root}"],
                "expect_exit": 0,
            },
            "mutation": {"script": "mutate.py", "description": "tamper fixture state"},
            "expected_failure": {
                "layer": "fixture checker", "exit_code": 3, "marker": "FAIL expected mutant detected",
            },
            "dedup_status": "PROMOTED",
            "source_anchor": "fixture anchor",
        }

        def make(**overrides):
            c = json.loads(json.dumps(good))
            c.update(overrides)
            return c

        # 1. Promoted candidate contract succeeds.
        r = run_sandboxed(fixture, good)
        check_case("promoted candidate DETECTED", r["status"] == "DETECTED")
        # 2. Original fixture is not polluted by the sandbox run.
        check_case(
            "source fixture unchanged after sandbox run",
            (fixture / "state.txt").read_text(encoding="utf-8") == "clean",
        )
        # 3. Baseline must pass before mutation; otherwise BASELINE_FAILED.
        r = run_sandboxed(fixture, make(baseline={
            "command": [sys.executable, "-c", "import sys; print('BROKEN'); sys.exit(9)"],
            "expect_exit": 0,
        }))
        check_case("failing baseline rejected", r["status"] == "BASELINE_FAILED")
        # 4. Mutation that changes nothing is UNDETECTED.
        r = run_sandboxed(fixture, make(mutation={
            "script": "noop_mutate.py", "description": "no-op mutation",
        }))
        check_case("unchanged mutation UNDETECTED", r["status"] == "UNDETECTED")
        # 5. Wrong expected exit code is WRONG_FAILURE_LAYER.
        r = run_sandboxed(fixture, make(expected_failure={
            "layer": "fixture checker", "exit_code": 1, "marker": "FAIL expected mutant detected",
        }))
        check_case("wrong exit code rejected", r["status"] == "WRONG_FAILURE_LAYER")
        # 6. Missing expected marker is WRONG_FAILURE_LAYER even with right exit code.
        r = run_sandboxed(fixture, make(expected_failure={
            "layer": "fixture checker", "exit_code": 3, "marker": "OTHER MARKER",
        }))
        check_case("missing marker rejected", r["status"] == "WRONG_FAILURE_LAYER")
        # 7. Mutation script failure is MUTATION_ERROR.
        r = run_sandboxed(fixture, make(mutation={
            "script": "crash_mutate.py", "description": "crashing mutator",
        }))
        check_case("crashing mutator MUTATION_ERROR", r["status"] == "MUTATION_ERROR")
        # 8. Missing mutation script is MUTATION_ERROR.
        r = run_sandboxed(fixture, make(mutation={
            "script": "missing.py", "description": "missing mutator",
        }))
        check_case("missing mutator MUTATION_ERROR", r["status"] == "MUTATION_ERROR")
        # 9. PENDING candidates cannot execute.
        pending = make(dedup_status="PENDING", baseline=None, mutation={
            "script": None, "description": "pending only",
        })
        try:
            run_sandboxed(fixture, pending)
            rejected = False
        except WargameError:
            rejected = True
        check_case("PENDING candidate refused by runner", rejected)

        # Structural poison cases.
        def poison(mutator, label):
            doc = json.loads(base_program)
            mutator(doc)
            try:
                validate_registry(doc)
            except WargameError:
                check_case(label, True)
                return
            check_case(label, False)

        poison(lambda d: d.update(schema="war-games/v0"), "wrong schema rejected")
        poison(lambda d: d["candidates"][0].pop("expected_failure"), "missing field rejected")
        poison(lambda d: d["candidates"][0].update(dedup_status="MAYBE"), "bad dedup state rejected")
        poison(lambda d: d.update(candidate_count=2), "candidate_count mismatch rejected")
        poison(lambda d: d.update(metric_name="检出率"), "forbidden metric name rejected")
        poison(lambda d: d["unmeasurable_economics"][0].update(status="MEASURED"), "economics status locked rejected")
        poison(
            lambda d: d["candidates"].append(json.loads(json.dumps(d["candidates"][0]))),
            "duplicate candidate id rejected",
        )
        poison(
            lambda d: d["candidates"][0].update(dedup_status="PROMOTED", baseline=None),
            "PROMOTED without baseline rejected",
        )
        poison(
            lambda d: d["candidates"][0].update(
                dedup_status="PROMOTED", baseline={"command": ["python", "x"], "expect_exit": 0},
                mutation={"script": "../escape.py", "description": "escape"},
                expected_failure={"layer": "x", "exit_code": 1, "marker": "FAIL"},
            ),
            "path traversal mutation rejected",
        )
        poison(
            lambda d: d["candidates"][0].update(
                dedup_status="PROMOTED", baseline={"command": ["python", "x"], "expect_exit": 0},
                mutation={"script": "mutate.py", "description": "x"},
                expected_failure={"layer": "x", "exit_code": 1, "marker": ""},
            ),
            "PROMOTED empty marker rejected",
        )

        # 10. run_registry skips non-promoted candidates and runs promoted ones.
        reg = json.loads(base_program)
        reg["candidate_count"] = 4
        c_promoted = json.loads(json.dumps(good))
        c_promoted["id"] = "WG-001"
        c_pending = json.loads(json.dumps(pending))
        c_pending["id"] = "WG-002"
        c_dupe = json.loads(json.dumps(pending))
        c_dupe["id"] = "WG-003"
        c_dupe["dedup_status"] = "DUPLICATE_EXISTING"
        c_rej = json.loads(json.dumps(pending))
        c_rej["id"] = "WG-004"
        c_rej["dedup_status"] = "REJECTED"
        reg["candidates"] = [c_promoted, c_pending, c_dupe, c_rej]
        (fixture / "data" / "war-games.json").write_text(
            json.dumps(reg, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        report = run_registry(fixture, timeout=30)
        check_case(
            "registry run executes only PROMOTED",
            report["executed"] == 1 and report["detected"] == 1 and report["skipped"] == 3,
        )
        check_case(
            "registry run reports n/n metric, not detection rate",
            report["metric_name"] == METRIC_NAME and report["pass_rate"] == "1/1",
        )

    failed = [name for name, ok in checks if not ok]
    if failed:
        raise AssertionError("selftest failed: " + "; ".join(failed))
    print(f"PASS wargame-orchestrator selftest ({len(checks)} cases)")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Phase 0 war-game orchestrator (non-scoring)")
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--timeout", type=float, default=120.0)
    args = ap.parse_args(argv)
    try:
        if args.selftest:
            selftest()
            return 0
        root = pathlib.Path(args.root).resolve()
        if args.check:
            doc = check_repo(root)
            counts = {s: 0 for s in DEDUP_VALUES}
            for c in doc["candidates"]:
                counts[c["dedup_status"]] += 1
            print(
                "PASS war-games registry "
                f"schema={SCHEMA} candidates={len(doc['candidates'])} "
                f"pending={counts['PENDING']} promoted={counts['PROMOTED']}"
            )
            return 0
        if args.run:
            report = run_registry(root, timeout=args.timeout)
            if args.json:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            else:
                print(
                    "wargame run: "
                    f"promoted={report['promoted']} executed={report['executed']} "
                    f"detected={report['detected']} skipped={report['skipped']} "
                    f"{METRIC_NAME}={report['pass_rate']}"
                )
            return 0 if report["failed"] == 0 else 1
        ap.error("choose --selftest, --check, or --run")
    except (WargameError, AssertionError, json.JSONDecodeError) as exc:
        print(f"FAIL wargame-check: {exc}", file=sys.stderr)
        return 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
