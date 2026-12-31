#!/usr/bin/env python3
"""F6 finite decision table shape checker.

This checker enforces information-level shape only: it verifies that the
template and the worked example agree on schema, that support systems are a
complete enumeration of sum_{k=1..limit} C(m,k), that precision is exact
rational/integer (never float), that the three-state outcome set is complete,
and that UNDECIDED is not coerced to PASS.  It does not attempt any
mathematical proof and must not be cited as one.

Run:
  python3 tools/finite_decision_table_check.py --selftest
  python3 tools/finite_decision_table_check.py --root . --check
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import sys
from pathlib import Path
from typing import Any

TEMPLATE_REL = "docs/FINITE-DECISION-TABLE.md"
EXAMPLE_REL = "data/finite-decision-table-example.json"
SCHEMA = "aml-finite-decision-table/v1"
REQUIRED_OUTCOMES = {"PASS", "FAIL", "UNDECIDED"}
ALLOWED_PRECISION = {"exact_rational", "integer"}


class ShapeError(Exception):
    pass


def fail(msg: str) -> None:
    raise ShapeError(msg)


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def choose(n: int, k: int) -> int:
    return math.comb(n, k)


def expected_support_count(m: int, limit: int) -> int:
    return sum(choose(m, k) for k in range(1, limit + 1))


def validate_table(tbl: Any) -> None:
    if not isinstance(tbl, dict):
        fail("finite decision table must be a JSON object")
    if tbl.get("schema") != SCHEMA:
        fail(f"schema must be {SCHEMA}")
    for key in ("table_id", "rule_id", "title", "complexity_bound"):
        if not isinstance(tbl.get(key), str) or not tbl[key].strip():
            fail(f"{key} must be a non-empty string")
    if "TODO" in tbl["complexity_bound"].upper():
        fail("complexity_bound cannot be TODO")
    variables = tbl.get("variables")
    if (not isinstance(variables, list) or not variables
            or not all(isinstance(v, str) and v.strip() for v in variables)
            or len(set(variables)) != len(variables)):
        fail("variables must be a non-empty list of unique non-empty strings")
    m = tbl.get("m")
    r = tbl.get("support_rank")
    limit = tbl.get("support_size_limit")
    for name, val in (("m", m), ("support_rank", r), ("support_size_limit", limit)):
        if isinstance(val, bool) or not isinstance(val, int):
            fail(f"{name} must be int")
    if m != len(variables) or m < 1:
        fail("m must equal len(variables) and be >= 1")
    if not (1 <= r <= m):
        fail("support_rank must satisfy 1 <= r <= m")
    if not (1 <= limit <= m):
        fail("support_size_limit must satisfy 1 <= limit <= m")
    if r > limit:
        fail("support_rank must not exceed support_size_limit")
    support = tbl.get("support_systems")
    if not isinstance(support, list) or not support:
        fail("support_systems must be a non-empty list")
    seen: set[tuple[str, ...]] = set()
    normalized: list[tuple[str, ...]] = []
    for item in support:
        if not isinstance(item, list) or not item:
            fail("each support system must be a non-empty list")
        if not all(isinstance(v, str) and v in variables for v in item):
            fail("support system references unknown variable")
        if len(set(item)) != len(item):
            fail("support system has duplicate variable")
        if len(item) > limit:
            fail("support system exceeds support_size_limit")
        t = tuple(item)
        if t in seen:
            fail(f"duplicate support system: {item}")
        seen.add(t)
        normalized.append(t)
    expected_count = expected_support_count(m, limit)
    if tbl.get("enumerated_support_count") != expected_count:
        fail(f"enumerated_support_count must equal C(m,<=limit) = {expected_count}")
    if len(normalized) != expected_count:
        fail(f"support_systems length {len(normalized)} != expected {expected_count}")
    precision = tbl.get("solution_precision")
    if precision not in ALLOWED_PRECISION:
        fail(f"solution_precision must be one of {sorted(ALLOWED_PRECISION)}")
    outcomes = tbl.get("outcomes")
    if not isinstance(outcomes, list) or set(outcomes) != REQUIRED_OUTCOMES or len(outcomes) != 3:
        fail("outcomes must be exactly PASS, FAIL, UNDECIDED")
    sem = tbl.get("outcome_semantics")
    if not isinstance(sem, dict) or set(sem.keys()) != REQUIRED_OUTCOMES:
        fail("outcome_semantics must define exactly PASS, FAIL, UNDECIDED")
    if any(not isinstance(sem[k], str) or not sem[k].strip() for k in REQUIRED_OUTCOMES):
        fail("outcome_semantics values must be non-empty strings")
    if tbl.get("coerce_undecided_to_pass") is not False:
        fail("coerce_undecided_to_pass must be false")
    ex = tbl.get("worked_example")
    if not isinstance(ex, dict):
        fail("worked_example must be an object")
    if ex.get("enumerated_support_count") != expected_count:
        fail("worked_example.enumerated_support_count must match support count")
    if not isinstance(ex.get("support_systems"), list) or len(ex["support_systems"]) != expected_count:
        fail("worked_example.support_systems must enumerate all supports")
    if ex.get("expected_outcome") not in REQUIRED_OUTCOMES:
        fail("worked_example.expected_outcome must be one of the three states")


def validate_template(text: str) -> None:
    if SCHEMA not in text:
        fail("template does not declare schema")
    for token in ("m", "support_rank", "support_size_limit", "enumerated_support_count",
                  "solution_precision", "complexity_bound", "outcomes", "UNDECIDED",
                  "exact_rational", "coerce_undecided_to_pass", "worked_example"):
        if token not in text:
            fail(f"template missing token: {token}")
    if "C(m, <= r)" not in text and "sum_{k=1..support_size_limit} C(m, k)" not in text:
        fail("template must state the support enumeration formula")
    if "不替代数学证明" not in text:
        fail("template must state that shape check does not replace proof")


def selftest() -> None:
    example = {
        "schema": SCHEMA,
        "table_id": "T",
        "rule_id": "R",
        "title": "example",
        "variables": ["x", "y", "z"],
        "m": 3,
        "support_rank": 2,
        "support_size_limit": 2,
        "enumerated_support_count": 6,
        "support_systems": [["x"], ["y"], ["z"], ["x", "y"], ["x", "z"], ["y", "z"]],
        "solution_precision": "exact_rational",
        "complexity_bound": "O(6 * poly(3))",
        "outcomes": ["PASS", "FAIL", "UNDECIDED"],
        "outcome_semantics": {"PASS": "p", "FAIL": "f", "UNDECIDED": "u"},
        "coerce_undecided_to_pass": False,
        "worked_example": {
            "enumerated_support_count": 6,
            "support_systems": [["x"], ["y"], ["z"], ["x", "y"], ["x", "z"], ["y", "z"]],
            "expected_outcome": "UNDECIDED",
        },
    }
    validate_table(example)

    def poison(mutator, label):
        bad = copy.deepcopy(example)
        mutator(bad)
        try:
            validate_table(bad)
        except ShapeError:
            return
        raise AssertionError(f"poison not rejected: {label}")

    poison(lambda t: t["support_systems"].pop(), "missing support")
    poison(lambda t: t["support_systems"].__setitem__(1, ["x"]), "duplicate support")
    poison(lambda t: t.update(solution_precision="float"), "float precision")
    poison(lambda t: t.update(outcomes=["PASS", "FAIL"]), "missing UNDECIDED")
    poison(lambda t: t.update(coerce_undecided_to_pass=True), "coerce UNDECIDED")
    poison(lambda t: t.update(enumerated_support_count=5), "wrong count")
    poison(lambda t: t.update(m=4), "m mismatch")
    poison(lambda t: t.update(support_rank=3), "rank exceeds limit")
    try:
        validate_template("# empty template")
    except ShapeError:
        pass
    else:
        raise AssertionError("empty template not rejected")
    print("PASS finite-decision-table selftest")


def check_repo(root: Path) -> None:
    tpl = root / TEMPLATE_REL
    ex = root / EXAMPLE_REL
    if not tpl.is_file():
        fail(f"missing {TEMPLATE_REL}")
    if not ex.is_file():
        fail(f"missing {EXAMPLE_REL}")
    validate_template(tpl.read_text(encoding="utf-8"))
    tbl = json.loads(ex.read_text(encoding="utf-8"))
    validate_table(tbl)
    if tbl.get("template") != TEMPLATE_REL:
        fail("example.template must point to the template path")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="F6 finite decision table shape checker")
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)
    try:
        if args.selftest:
            selftest()
            return 0
        check_repo(Path(args.root).resolve())
        print("PASS finite-decision-table check")
        return 0
    except (ShapeError, json.JSONDecodeError) as exc:
        print(f"FAIL finite-decision-table: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
