#!/usr/bin/env python3
"""Derive the non-settling onboarding-activity reading.

Source of truth:
  * data/keys-registry.json  (external-agent handles + earliest registered_at)
  * git history of HEAD      (first merged commit authored by that handle)

This is an activity reading, not a health score and not proof of conversion.
Date-only registration timestamps are not padded to 00:00; those records carry
registered_at_precision="date" and integer days_to_first_merge.  Only records
with a full timestamp get hours_to_first_merge.  Right-censored handles (no
merged commit at or after registration) stay listed with censored=true and are
excluded from the median.

Run:
  python tools/onboarding_metrics.py . --write
  python tools/onboarding_metrics.py . --check
  python tools/onboarding_metrics.py --selftest
"""
import argparse
import datetime
import json
import os
import re
import statistics
import subprocess
import sys
from pathlib import Path

SCHEMA = "aml-onboarding-activity/v1"
METRIC = "onboarding_activity"
SOURCE = "https://github.com/cangzeng/agent-math-ledger"
OUT_REL = "data/onboarding-metrics.json"
KEY_RE = re.compile(r"^(?P<handle>.+?)-(?:github-account-)?(?P<date>\d{4}-\d{2}-\d{2})$")


def parse_dt(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("empty timestamp")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone.utc)
    return dt


def utc_iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_external_key(key):
    key_id = str(key.get("key_id") or "")
    hay = " ".join(str(key.get(f) or "") for f in ("purpose", "custody", "note")).lower()
    if "external agent" in hay:
        return True
    if "-github-account-" in key_id:
        return True
    return False


def handle_from_key(key):
    key_id = str(key.get("key_id") or "")
    m = KEY_RE.match(key_id)
    if not m:
        raise ValueError("cannot parse handle from external key_id: %r" % key_id)
    return m.group("handle")


def parse_registry(registry):
    """Return handle -> {registered_at, precision, registered_dt, key_ids}."""
    if not isinstance(registry, dict) or not isinstance(registry.get("keys"), list):
        raise ValueError("registry must have a keys list")
    grouped = {}
    for key in registry["keys"]:
        if not isinstance(key, dict) or not is_external_key(key):
            continue
        handle = handle_from_key(key)
        raw = key.get("registered_at")
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("%s: missing registered_at" % key.get("key_id"))
        text = raw.strip()
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
            precision = "date"
            dt = datetime.datetime.strptime(text, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
        else:
            precision = "timestamp"
            dt = parse_dt(text)
        item = grouped.setdefault(handle, {
            "handle": handle,
            "registered_at": text,
            "registered_at_precision": precision,
            "registered_dt": dt,
            "key_ids": [],
        })
        item["key_ids"].append(str(key.get("key_id") or ""))
        # Earliest registration wins; a full timestamp is more precise on a tie.
        if dt < item["registered_dt"] or (
            dt == item["registered_dt"] and precision == "timestamp" and item["registered_at_precision"] == "date"
        ):
            item.update({
                "registered_at": text,
                "registered_at_precision": precision,
                "registered_dt": dt,
            })
    for item in grouped.values():
        item["key_ids"] = sorted(item["key_ids"])
    return grouped


def load_commits(root):
    cmd = ["git", "-C", str(root), "log", "--reverse", "--format=%H%x00%an%x00%ae%x00%aI%x00%s", "HEAD"]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if proc.returncode != 0:
        raise RuntimeError("git log failed: %s" % proc.stderr.decode("utf-8", "replace").strip())
    commits = []
    text = proc.stdout.decode("utf-8", "replace")
    for line in text.splitlines():
        if not line.strip():
            continue
        parts = line.split("\x00")
        if len(parts) < 5:
            continue
        commits.append({
            "sha": parts[0],
            "author_name": parts[1],
            "author_email": parts[2],
            "author_date": parts[3],
            "subject": "\x00".join(parts[4:]) if len(parts) > 5 else parts[4],
        })
    return commits


def commit_matches_handle(commit, handle):
    h = handle.strip().lower()
    name = str(commit.get("author_name") or "").strip().lower()
    email = str(commit.get("author_email") or "").strip().lower()
    local = email.split("@", 1)[0] if "@" in email else email
    return name == h or local == h


def derive_metrics(registry, commits, as_of):
    actors = parse_registry(registry)
    handles = sorted(actors)
    entries = []
    for handle in handles:
        reg = actors[handle]
        precision = reg["registered_at_precision"]
        reg_dt = reg["registered_dt"]
        first = None
        for commit in commits:
            if not commit_matches_handle(commit, handle):
                continue
            try:
                cdt = parse_dt(commit["author_date"])
            except Exception:
                continue
            if precision == "date":
                if cdt.date() < reg_dt.date():
                    continue
            else:
                if cdt < reg_dt:
                    continue
            if first is None or cdt < first[0]:
                first = (cdt, commit["sha"], commit["subject"])
        entry = {
            "handle": handle,
            "registered_at": reg["registered_at"],
            "registered_at_precision": precision,
            "registry_key_ids": reg["key_ids"],
            "first_merge_commit": None,
            "first_merge_at": None,
            "first_merge_subject": None,
            "days_to_first_merge": None,
            "hours_to_first_merge": None,
            "censored": True,
        }
        if first is not None:
            cdt, sha, subject = first
            entry["first_merge_commit"] = sha
            entry["first_merge_at"] = utc_iso(cdt)
            entry["first_merge_subject"] = subject
            entry["censored"] = False
            entry["days_to_first_merge"] = (cdt.date() - reg_dt.date()).days
            if precision == "timestamp":
                entry["hours_to_first_merge"] = round((cdt - reg_dt).total_seconds() / 3600.0, 3)
        entries.append(entry)

    merged = [e for e in entries if not e["censored"]]
    censored = [e for e in entries if e["censored"]]
    days_vals = [e["days_to_first_merge"] for e in merged if e["days_to_first_merge"] is not None]
    hours_vals = [e["hours_to_first_merge"] for e in merged if e["hours_to_first_merge"] is not None]

    def summary(vals):
        if not vals:
            return {"n": 0, "min": None, "median": None, "max": None}
        return {
            "n": len(vals),
            "min": min(vals),
            "median": statistics.median(vals),
            "max": max(vals),
        }

    n = len(entries)
    ncens = len(censored)
    note = (
        "%s: n=%d, censored=%d, window as_of=%s — activity reading, not a health score or conversion proof."
        % (METRIC, n, ncens, as_of)
    )
    return {
        "schema": SCHEMA,
        "metric": METRIC,
        "derived_only": True,
        "source": SOURCE,
        "as_of": as_of,
        "definition": {
            "registered_at": "earliest registered_at among external-agent keys for the handle; date precision not padded",
            "first_merge": "earliest commit on main authored by the handle at or after registered_at",
            "censor": "no such commit yet; right-censored, excluded from median",
        },
        "counts": {
            "n": n,
            "merged": len(merged),
            "censored": ncens,
        },
        "stats": {
            "days_to_first_merge": summary(days_vals),
            "hours_to_first_merge": summary(hours_vals),
        },
        "note": note,
        "entries": entries,
    }


def build_metrics(root, as_of=None):
    root = Path(root)
    reg_path = root / "data" / "keys-registry.json"
    registry = json.loads(reg_path.read_text(encoding="utf-8"))
    commits = load_commits(root)
    if as_of is None:
        as_of = utc_iso(datetime.datetime.now(datetime.timezone.utc))
    return derive_metrics(registry, commits, as_of)


def render(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2) + "\n"


def write_metrics(root, doc):
    path = Path(root) / OUT_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(doc), encoding="utf-8", newline="\n")


def check_metrics(root):
    path = Path(root) / OUT_REL
    errs = []
    if not path.exists():
        return ["missing %s" % OUT_REL]
    try:
        existing = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return ["%s: parse error: %s" % (OUT_REL, exc)]
    if not isinstance(existing, dict) or not isinstance(existing.get("as_of"), str):
        return ["%s: missing as_of" % OUT_REL]
    try:
        fresh = build_metrics(root, as_of=existing["as_of"])
    except Exception as exc:
        return ["derive failed: %s" % exc]
    if render(fresh) != render(existing):
        errs.append("%s differs from derived output (entries/counts or schema drifted)" % OUT_REL)
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", existing.get("as_of", "")):
        errs.append("%s: as_of is not UTC YYYY-MM-DDTHH:MM:SSZ" % OUT_REL)
    return errs


def selftest():
    def key(kid, reg, purpose="external agent identity (GitHub account x)", custody="single key; external agent"):
        return {"key_id": kid, "registered_at": reg, "purpose": purpose, "custody": custody}

    def commit(sha, author, date, subject="work"):
        return {"sha": sha, "author_name": author, "author_email": author + "@example.org",
                "author_date": date, "subject": subject}

    cases = []

    def check(name, cond):
        cases.append((name, bool(cond)))

    # 1. date precision -> days, no hours, no fabricated 00:00.
    reg = {"keys": [key("alice-2026-01-01", "2026-01-01")]}
    doc = derive_metrics(reg, [commit("a" * 40, "alice", "2026-01-03T12:00:00+08:00")], "2026-01-04T00:00:00Z")
    e = doc["entries"][0]
    check("date precision yields 2 days and null hours",
          e["registered_at_precision"] == "date" and e["days_to_first_merge"] == 2 and e["hours_to_first_merge"] is None)

    # 2. timestamp precision -> hours.
    reg = {"keys": [key("bob-2026-01-01", "2026-01-01T00:00:00Z")]}
    doc = derive_metrics(reg, [commit("b" * 40, "bob", "2026-01-01T06:00:00Z")], "2026-01-02T00:00:00Z")
    check("timestamp precision yields hours", doc["entries"][0]["hours_to_first_merge"] == 6.0)

    # 3. multi-key aggregation chooses earliest registered_at.
    reg = {"keys": [key("carol-2026-01-05", "2026-01-05"), key("carol-2026-01-02", "2026-01-02"),
                    key("carol-github-account-2026-01-09", "2026-01-09")]}
    doc = derive_metrics(reg, [], "2026-01-10T00:00:00Z")
    check("multiple keys aggregate to earliest date",
          doc["entries"][0]["registered_at"] == "2026-01-02" and len(doc["entries"][0]["registry_key_ids"]) == 3)

    # 4. censored observation stays listed but leaves the median.
    reg = {"keys": [key("dave-2026-01-01", "2026-01-01"), key("erin-2026-01-01", "2026-01-01"),
                    key("frank-2026-01-01", "2026-01-01")]}
    commits = [commit("d" * 40, "dave", "2026-01-03T00:00:00+00:00"),
               commit("e" * 40, "erin", "2026-01-05T00:00:00+00:00")]
    doc = derive_metrics(reg, commits, "2026-01-06T00:00:00Z")
    check("censored counted, excluded from median",
          doc["counts"] == {"n": 3, "merged": 2, "censored": 1}
          and doc["stats"]["days_to_first_merge"]["n"] == 2
          and doc["stats"]["days_to_first_merge"]["median"] == 3.0)

    # 5. same-day date precision -> zero days.
    reg = {"keys": [key("gina-2026-01-01", "2026-01-01")]}
    doc = derive_metrics(reg, [commit("1" * 40, "gina", "2026-01-01T23:59:00+08:00")], "2026-01-02T00:00:00Z")
    check("same-day merge is 0 days", doc["entries"][0]["days_to_first_merge"] == 0)

    # 6. commits before registration do not become first merge.
    reg = {"keys": [key("hank-2026-01-05", "2026-01-05")]}
    commits = [commit("2" * 40, "hank", "2026-01-03T00:00:00Z"),
               commit("3" * 40, "hank", "2026-01-07T00:00:00Z")]
    doc = derive_metrics(reg, commits, "2026-01-08T00:00:00Z")
    check("pre-registration commit ignored",
          doc["entries"][0]["first_merge_commit"] == "3" * 40 and doc["entries"][0]["days_to_first_merge"] == 2)

    # 7. only pre-registration commits -> right-censored.
    reg = {"keys": [key("iris-2026-01-05", "2026-01-05")]}
    doc = derive_metrics(reg, [commit("4" * 40, "iris", "2026-01-03T00:00:00Z")], "2026-01-08T00:00:00Z")
    check("pre-registration-only handle is censored", doc["entries"][0]["censored"] is True)

    # 8. missing registered_at is rejected, not silently zeroed.
    raised = False
    try:
        parse_registry({"keys": [{"key_id": "jane-2026-01-01", "purpose": "external agent"}]})
    except ValueError:
        raised = True
    check("missing registered_at rejected", raised)

    # 9. non-external keys excluded; GitHub-account key suffix maps to same handle.
    reg = {"keys": [key("closer-2026-01-01", "2026-01-01", purpose="C6 closer envelope", custody="offline"),
                    key("jane-github-account-2026-01-02", "2026-01-02",
                        purpose="platform-account attribution for external reproducer")]}
    actors = parse_registry(reg)
    check("non-external excluded and github-account suffix parsed",
          list(actors) == ["jane"] and actors["jane"]["registered_at"] == "2026-01-02")

    # 10. note contains the required digest caveat and counts.
    reg = {"keys": [key("kate-2026-01-01", "2026-01-01")]}
    doc = derive_metrics(reg, [], "2026-01-02T00:00:00Z")
    check("digest caveat printed",
          "n=1, censored=1, window as_of=2026-01-02T00:00:00Z" in doc["note"]
          and "not a health score or conversion proof" in doc["note"])

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--as-of", default=None)
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    if args.selftest:
        return selftest()
    if args.write:
        doc = build_metrics(root, as_of=args.as_of)
        write_metrics(root, doc)
        counts = doc["counts"]
        print("ONBOARDING-METRICS WRITE OK n=%d merged=%d censored=%d as_of=%s" % (
            counts["n"], counts["merged"], counts["censored"], doc["as_of"]))
        return 0
    if args.check:
        errs = check_metrics(root)
        if errs:
            for err in errs:
                print("ONBOARDING-METRICS CHECK FAILED: %s" % err)
            return 1
        doc = json.loads((Path(root) / OUT_REL).read_text(encoding="utf-8"))
        print("ONBOARDING-METRICS CHECK OK n=%d merged=%d censored=%d as_of=%s" % (
            doc["counts"]["n"], doc["counts"]["merged"], doc["counts"]["censored"], doc["as_of"]))
        return 0
    doc = build_metrics(root, as_of=args.as_of)
    print(render(doc), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())