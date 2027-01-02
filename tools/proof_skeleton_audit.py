#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""proof_skeleton_audit.py — count independent proof-skeleton units, not PDFs.

The registry declares equivalence classes of Post-Bayesian corpus papers whose theorem
sets were reported identical by the Q audit and whose word 4-gram Jaccard pairs separate
cleanly (all intra-class pairs >= 0.70, all cross-class pairs < 0.41). Unlisted sources
remain singleton source units. The audit projects post-bayesian-corpus rows onto these
units, so seven rows citing one paper are visible as one skeleton unit rather than seven
independent support claims.

Usage:
  python tools/proof_skeleton_audit.py --root . --write
  python tools/proof_skeleton_audit.py --root . --check
  python tools/proof_skeleton_audit.py --root . --check --corpus-text <dir>
  python tools/proof_skeleton_audit.py --selftest

Stdlib only. Exit 0 accept / exit 1 reject.
"""
import argparse
import glob
import itertools
import json
import os
import re
import sys

REGISTRY_SCHEMA = "aml-proof-skeleton-registry/v1"
AUDIT_SCHEMA = "aml-proof-skeleton-audit/v1"
REGISTRY_REL = "data/proof-skeleton-registry.json"
AUDIT_REL = "data/proof-skeleton-audit.json"
SOURCE_RE = re.compile(r"ATT-\d{2}")


class AuditError(Exception):
    pass


def sha256_file(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _canon(doc):
    return json.dumps(doc, ensure_ascii=False, indent=2, sort_keys=False) + "\n"


def validate_registry(reg):
    if not isinstance(reg, dict):
        raise AuditError("registry must be a JSON object")
    if reg.get("schema") != REGISTRY_SCHEMA:
        raise AuditError("registry.schema must be %s" % REGISTRY_SCHEMA)
    universe = reg.get("universe")
    if not isinstance(universe, list) or not universe:
        raise AuditError("registry.universe must be a non-empty list")
    if len(universe) != len(set(universe)):
        raise AuditError("registry.universe contains duplicates")
    if any(not isinstance(s, str) or not s for s in universe):
        raise AuditError("registry.universe entries must be non-empty strings")
    uset = set(universe)
    thr = reg.get("equivalence_threshold_4gram_jaccard")
    if not isinstance(thr, (int, float)) or isinstance(thr, bool) or not (0 < thr < 1):
        raise AuditError("threshold must be a number in (0,1)")
    classes = reg.get("equivalence_classes")
    if not isinstance(classes, list) or not classes:
        raise AuditError("equivalence_classes must be a non-empty list")
    seen_ids = set()
    seen_sources = {}
    for cls in classes:
        if not isinstance(cls, dict):
            raise AuditError("each equivalence class must be an object")
        sid = cls.get("skeleton_id")
        if not isinstance(sid, str) or not sid or sid in seen_ids:
            raise AuditError("duplicate or empty skeleton_id %r" % (sid,))
        seen_ids.add(sid)
        srcs = cls.get("sources")
        if not isinstance(srcs, list) or len(srcs) < 2 or len(srcs) != len(set(srcs)):
            raise AuditError("%s: sources must list at least two unique source ids" % sid)
        for src in srcs:
            if src not in uset:
                raise AuditError("%s: %s is not in registry.universe" % (sid, src))
            if src in seen_sources:
                raise AuditError("%s: source %s already in %s" % (sid, src, seen_sources[src]))
            seen_sources[src] = sid
        labels = cls.get("paper_labels")
        if labels is not None and (not isinstance(labels, list) or len(labels) != len(srcs)):
            raise AuditError("%s: paper_labels must match sources length" % sid)
    rec = reg.get("measurement_record")
    if not isinstance(rec, dict):
        raise AuditError("measurement_record missing")
    rec_classes = rec.get("classes")
    if not isinstance(rec_classes, dict):
        raise AuditError("measurement_record.classes missing")
    for cls in classes:
        sid = cls["skeleton_id"]
        stats = rec_classes.get(sid)
        if not isinstance(stats, dict):
            raise AuditError("measurement_record missing class " + sid)
        for k in ("intra_min", "intra_max"):
            v = stats.get(k)
            if not isinstance(v, (int, float)) or isinstance(v, bool):
                raise AuditError("measurement_record %s.%s missing" % (sid, k))
            if v < thr:
                raise AuditError("measurement_record %s.%s=%.3f below threshold %.2f" % (sid, k, v, thr))
        if stats["intra_min"] > stats["intra_max"]:
            raise AuditError("measurement_record %s min > max" % sid)
    extra = rec.get("max_extra_class_jaccard")
    if not isinstance(extra, (int, float)) or isinstance(extra, bool) or extra >= thr:
        raise AuditError("measurement_record.max_extra_class_jaccard must stay below threshold")
    return seen_sources


def _fourgram_jaccard(text_a, text_b):
    wa = re.findall(r"[a-z0-9]+", text_a.lower())
    wb = re.findall(r"[a-z0-9]+", text_b.lower())
    sa = {" ".join(wa[i:i + 4]) for i in range(max(0, len(wa) - 3))}
    sb = {" ".join(wb[i:i + 4]) for i in range(max(0, len(wb) - 3))}
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def verify_corpus_text(reg, corpus_text_dir):
    """Recompute 4-gram Jaccard stats and compare with stored measurement_record."""
    threshold = reg["equivalence_threshold_4gram_jaccard"]
    texts = {}
    for src in reg["universe"]:
        p = os.path.join(corpus_text_dir, src + ".md")
        if not os.path.exists(p):
            raise AuditError("corpus text missing: " + p)
        texts[src] = open(p, encoding="utf-8").read()
    pair = {}
    for a, b in itertools.combinations(reg["universe"], 2):
        pair[(a, b)] = _fourgram_jaccard(texts[a], texts[b])
    rec = reg["measurement_record"]
    recorded = rec["classes"]
    grouped = set()
    for cls in reg["equivalence_classes"]:
        sid = cls["skeleton_id"]
        srcs = cls["sources"]
        grouped.update(srcs)
        vals = [pair[tuple(sorted((a, b)))] for a, b in itertools.combinations(srcs, 2)]
        got_min, got_max = round(min(vals), 3), round(max(vals), 3)
        if got_min < threshold:
            raise AuditError("corpus check: %s intra_min %.3f below %.2f" % (sid, got_min, threshold))
        if got_min != recorded[sid]["intra_min"] or got_max != recorded[sid]["intra_max"]:
            raise AuditError("corpus check: %s measured %.3f/%.3f != recorded %.3f/%.3f" % (
                sid, got_min, got_max, recorded[sid]["intra_min"], recorded[sid]["intra_max"]))
    class_of = {}
    for cls in reg["equivalence_classes"]:
        for src in cls["sources"]:
            class_of[src] = cls["skeleton_id"]
    extras = [v for (a, b), v in pair.items() if class_of.get(a) is None or class_of.get(a) != class_of.get(b)]
    if not extras:
        raise AuditError("corpus check: no cross-class pairs")
    got_extra = round(max(extras), 3)
    if got_extra >= threshold:
        raise AuditError("corpus check: cross-class max %.3f >= %.2f" % (got_extra, threshold))
    if got_extra != rec["max_extra_class_jaccard"]:
        raise AuditError("corpus check: extra max %.3f != recorded %.3f" % (got_extra, rec["max_extra_class_jaccard"]))
    return {"verified": True, "checked_sources": len(texts), "checked_pairs": len(pair)}


def build_audit(root, corpus_text=None, registry_path=None, rows_dir=None):
    root = os.path.abspath(root)
    reg_path = registry_path or os.path.join(root, REGISTRY_REL)
    if not os.path.exists(reg_path):
        raise AuditError("registry missing: " + reg_path)
    reg = json.load(open(reg_path, encoding="utf-8"))
    class_of = validate_registry(reg)
    corpus_check = None
    if corpus_text:
        corpus_check = verify_corpus_text(reg, corpus_text)
    universe = reg["universe"]
    classes = reg["equivalence_classes"]
    grouped = len(class_of)
    effective_units = len(universe) - grouped + len(classes)
    class_by_id = {c["skeleton_id"]: c for c in classes}
    rec_classes = reg["measurement_record"]["classes"]

    rows_scanned = False
    row_projection = []
    raw_rows = 0
    explicit_fields = 0
    files_with_projection = 0
    rows_path = rows_dir or os.path.join(root, "rows")
    if os.path.isdir(rows_path):
        rows_scanned = True
        grouped_rows = {}
        source_docs = set()
        for p in sorted(glob.glob(os.path.join(rows_path, "*.json"))):
            r = json.load(open(p, encoding="utf-8"))
            series = (r.get("object_registration") or {}).get("series")
            if series != "post-bayesian-corpus":
                continue
            text = json.dumps(r, ensure_ascii=False)
            found = sorted(set(SOURCE_RE.findall(text)))
            if len(found) != 1:
                raise AuditError("%s: expected exactly one ATT-NN source reference, found %r" % (
                    os.path.basename(p), found))
            src = found[0]
            if src not in set(universe):
                raise AuditError("%s: source %s outside registry universe" % (os.path.basename(p), src))
            rid = r.get("row_id") or os.path.basename(p)[:-5]
            exp = r.get("proof_skeleton_id")
            if exp is not None:
                explicit_fields += 1
                if exp not in class_by_id:
                    raise AuditError("%s: proof_skeleton_id %r not in registry" % (rid, exp))
                if exp != class_of.get(src, "SKEL-SRC-" + src):
                    raise AuditError("%s: proof_skeleton_id %r disagrees with source mapping" % (rid, exp))
            skeleton = class_of.get(src, "SKEL-SRC-" + src)
            entry = grouped_rows.setdefault(skeleton, {"skeleton_id": skeleton, "sources": [], "row_ids": []})
            if src not in entry["sources"]:
                entry["sources"].append(src)
            entry["row_ids"].append(rid)
            source_docs.add(src)
            raw_rows += 1
            files_with_projection += 1
        row_projection = []
        for skeleton in sorted(grouped_rows):
            e = grouped_rows[skeleton]
            e["sources"] = sorted(e["sources"])
            e["row_ids"] = sorted(e["row_ids"])
            e["raw_rows"] = len(e["row_ids"])
            e["class_size"] = len(class_by_id[skeleton]["sources"]) if skeleton in class_by_id else 1
            e["support_weight_per_source"] = round(1.0 / e["class_size"], 4)
            row_projection.append(e)

    report = {
        "schema": AUDIT_SCHEMA,
        "registry_path": REGISTRY_REL,
        "registry_sha256": sha256_file(reg_path),
        "summary": {
            "universe_sources": len(universe),
            "equivalence_classes": len(classes),
            "grouped_sources": grouped,
            "singleton_sources": len(universe) - grouped,
            "effective_source_units": effective_units,
            "deduplicated_source_units": grouped - len(classes),
            "max_extra_class_jaccard": reg["measurement_record"]["max_extra_class_jaccard"],
            "post_bayesian_rows": raw_rows,
            "distinct_skeletons_referenced": len(row_projection),
            "raw_source_docs_referenced": len({s for e in row_projection for s in e["sources"]}),
            "explicit_proof_skeleton_fields": explicit_fields,
            "rows_scanned": rows_scanned,
        },
        "equivalence_classes": [
            {
                "skeleton_id": c["skeleton_id"],
                "label": c.get("label"),
                "paper_labels": c.get("paper_labels"),
                "sources": c["sources"],
                "class_size": len(c["sources"]),
                "support_weight_per_source": round(1.0 / len(c["sources"]), 4),
                "intra_min": rec_classes[c["skeleton_id"]]["intra_min"],
                "intra_max": rec_classes[c["skeleton_id"]]["intra_max"],
            }
            for c in classes
        ],
        "row_support_projection": row_projection,
        "checks": {
            "registry_valid": True,
            "classes_disjoint": True,
            "measurement_record_present": True,
            "corpus_text_option_available": True,
            "pass": True,
        },
        "pass": True,
    }
    if corpus_check is not None:
        # The optional recomputation is a runtime verification only; the persisted
        # report stays identical whether or not the corpus text directory is mounted.
        if os.environ.get("AML_AUDIT_VERBOSE"):
            print("CORPUS TEXT CHECK OK %s" % json.dumps(corpus_check, sort_keys=True))
    return report, reg, class_by_id


def selftest():
    import tempfile
    cases = []

    def check_case(name, cond):
        cases.append((name, bool(cond)))

    def make_repo(td, classes=None, threshold=0.70, measurement=None):
        os.makedirs(os.path.join(td, "data"), exist_ok=True)
        os.makedirs(os.path.join(td, "rows"), exist_ok=True)
        classes = classes or [
            {"skeleton_id": "SKEL-A", "label": "a", "paper_labels": ["A1", "A2"],
             "sources": ["ATT-01", "ATT-02"]},
        ]
        if measurement is None:
            measurement = {"method": "fixture", "classes": {"SKEL-A": {"intra_min": 0.80, "intra_max": 0.85}},
                           "max_extra_class_jaccard": 0.10}
        reg = {"schema": REGISTRY_SCHEMA, "source_family": "fixture",
               "universe": ["ATT-01", "ATT-02", "ATT-03"],
               "equivalence_threshold_4gram_jaccard": threshold,
               "equivalence_classes": classes, "measurement_record": measurement}
        with open(os.path.join(td, "data", "proof-skeleton-registry.json"), "w", encoding="utf-8") as fh:
            json.dump(reg, fh, ensure_ascii=False, indent=2)
        for i, att in enumerate(["ATT-01", "ATT-01", "ATT-03"], start=1):
            row = {"row_id": "ROW-%04d" % i, "object_registration": {"series": "post-bayesian-corpus"},
                   "source_anchor": {"path": "x", "quote": att}}
            with open(os.path.join(td, "rows", "ROW-%04d.json" % i), "w", encoding="utf-8") as fh:
                json.dump(row, fh)
        return reg

    with tempfile.TemporaryDirectory() as td:
        make_repo(td)
        rep, _, _ = build_audit(td)
        check_case("valid fixture builds", rep["pass"] is True)
        check_case("two rows on ATT-01 project to one skeleton",
                   rep["summary"]["post_bayesian_rows"] == 3 and
                   rep["summary"]["distinct_skeletons_referenced"] == 2)
        check_case("effective units collapse grouped pair",
                   rep["summary"]["effective_source_units"] == 2)

    with tempfile.TemporaryDirectory() as td:
        make_repo(td)
        bad = {"skeleton_id": "SKEL-B", "label": "b", "paper_labels": ["A1", "A3"],
               "sources": ["ATT-01", "ATT-03"]}
        keep = {"skeleton_id": "SKEL-A", "label": "a", "paper_labels": ["A1", "A2"],
                "sources": ["ATT-01", "ATT-02"]}
        make_repo(td, classes=[keep, bad],
                  measurement={"method": "fixture",
                               "classes": {"SKEL-A": {"intra_min": 0.80, "intra_max": 0.85},
                                           "SKEL-B": {"intra_min": 0.80, "intra_max": 0.85}},
                               "max_extra_class_jaccard": 0.10})
        rep_ok = False
        try:
            build_audit(td)
        except AuditError:
            rep_ok = True
        check_case("overlapping sources rejected", rep_ok)

    with tempfile.TemporaryDirectory() as td:
        make_repo(td, threshold=0.70,
                  measurement={"method": "fixture", "classes": {"SKEL-A": {"intra_min": 0.60, "intra_max": 0.85}},
                               "max_extra_class_jaccard": 0.10})
        ok = False
        try:
            build_audit(td)
        except AuditError:
            ok = True
        check_case("below-threshold intra class rejected", ok)

    with tempfile.TemporaryDirectory() as td:
        make_repo(td, measurement={"method": "fixture", "classes": {"SKEL-A": {"intra_min": 0.80, "intra_max": 0.85}},
                                   "max_extra_class_jaccard": 0.75})
        ok = False
        try:
            build_audit(td)
        except AuditError:
            ok = True
        check_case("cross-class leakage rejected", ok)

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--root", dest="root_opt", default=None)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--corpus-text", help="optional extracted text directory to recompute 4-gram stats")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    root_arg = a.root_opt or a.root
    if not a.write and not a.check:
        ap.error("choose --write, --check, or --selftest")
    root = os.path.abspath(root_arg)
    try:
        report, _, _ = build_audit(root, corpus_text=a.corpus_text)
    except AuditError as e:
        print("PROOF-SKELETON CHECK FAILED: %s" % e)
        return 1
    out_path = os.path.join(root, AUDIT_REL)
    text = _canon(report)
    if a.write:
        with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        s = report["summary"]
        print("PROOF-SKELETON WRITE OK sources=%d effective_units=%d rows=%d skeletons=%d" % (
            s["universe_sources"], s["effective_source_units"], s["post_bayesian_rows"],
            s["distinct_skeletons_referenced"]))
        return 0
    if not os.path.exists(out_path):
        print("PROOF-SKELETON CHECK FAILED: output missing")
        return 1
    on_disk = open(out_path, encoding="utf-8").read()
    if on_disk != text:
        print("PROOF-SKELETON CHECK FAILED: data/proof-skeleton-audit.json is stale")
        return 1
    s = report["summary"]
    print("PROOF-SKELETON CHECK OK sources=%d effective_units=%d rows=%d skeletons=%d" % (
        s["universe_sources"], s["effective_source_units"], s["post_bayesian_rows"],
        s["distinct_skeletons_referenced"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
