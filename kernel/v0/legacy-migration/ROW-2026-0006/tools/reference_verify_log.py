#!/usr/bin/env python3
"""Run the upstream CANGZENG Kernel v0 reference verifier on a JSONL event log.

The reference verifier's CLI exposes --selftest and --vectors but not an
arbitrary JSONL log, so this thin wrapper imports its validate_log function.
It does not reimplement or modify any verification logic.

Usage:
  python reference_verify_log.py --verify kernel/v0/verify.py --log events.jsonl
"""
import argparse
import importlib.util
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify", required=True, type=Path)
    ap.add_argument("--log", required=True, type=Path)
    args = ap.parse_args()

    spec = importlib.util.spec_from_file_location("cangzeng_reference_verify", args.verify)
    if spec is None or spec.loader is None:
        print(f"cannot load reference verifier: {args.verify}", file=sys.stderr)
        return 2
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    records = []
    for lineno, line in enumerate(args.log.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            print(f"invalid JSON on line {lineno}: {exc}", file=sys.stderr)
            return 2

    try:
        outcome = module.validate_log(records)
        code = 0
    except module.KernelError as exc:
        outcome = {"valid": False, "error_code": exc.code, "error_message": exc.message}
        code = 1
    print(json.dumps(outcome, ensure_ascii=False, sort_keys=True, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
