#!/usr/bin/env python3
"""Constitution text single-source check (GOV4/SELFITER).

`data/constitution-text.json` is the machine-readable source for the
five-line constitution; `docs/CONSTITUTION.md` is its rendered mirror.
The checker verifies:

1. the JSON file is in the declared canonical serialization
   (UTF-8, LF, sorted keys, indent=2, trailing newline);
2. the schema carries exactly five numbered sentences in order;
3. the Markdown file is byte-identical to the renderer's output.

Run:
  python tools/constitution_text_check.py --root .
  python tools/constitution_text_check.py --selftest
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path

SCHEMA = "aml-constitution-text/v1"
JSON_REL = "data/constitution-text.json"
MD_REL = "docs/CONSTITUTION.md"
SENTENCE_COUNT = 5
CANONICAL_SERIALIZATION = {
    "encoding": "utf-8",
    "format": "json",
    "json_dumps": {
        "ensure_ascii": False,
        "indent": 2,
        "sort_keys": True,
        "trailing_newline": True,
    },
    "line_endings": "lf",
    "self_hash": "not embedded; pins live in referencing receipts",
}
HEADER = (
    "# CONSTITUTION — five lines\n\n"
    "> 本文件为总则层；`docs/CHANNEL-CONSTITUTION.md` 为频道层（Sigma/QBS 范围）、"
    "`docs/RULEBOOK-v0.3.md` 为冻结层，三者互不替代。`data/constitution-text.json` 为机器可读单一源，"
    "本文件为其渲染镜像，漂移由机检对；pin 不落本文件体内，落引用方。\n>\n"
    "> 第 1–3 句逐字抄录自 2026-12-25 Outreach 帖首（1f916 post #16814），"
    "属用法正典收编入树，不是新立法；第 4–5 句为 GOV4 审定文本。\n\n"
)


def canonical_json_bytes(doc):
    text = json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    return text.encode("utf-8")


def render_markdown(doc):
    parts = [HEADER]
    for item in doc["sentences"]:
        parts.append("**%d.** %s\n（%s）\n\n" % (item["number"], item["en"], item["translation_zh"]))
    return "".join(parts).encode("utf-8")


def _validate_doc(doc):
    errs = []
    if not isinstance(doc, dict):
        return ["JSON top level must be an object"]
    if set(doc.keys()) != {"schema", "canonical_language", "canonical_serialization", "sentences"}:
        errs.append("JSON keys must be exactly schema, canonical_language, canonical_serialization, sentences")
    if doc.get("schema") != SCHEMA:
        errs.append("schema must be %s" % SCHEMA)
    if doc.get("canonical_language") != "en":
        errs.append("canonical_language must be en")
    if doc.get("canonical_serialization") != CANONICAL_SERIALIZATION:
        errs.append("canonical_serialization must match the GOV4 declaration")
    sents = doc.get("sentences")
    if not isinstance(sents, list) or len(sents) != SENTENCE_COUNT:
        errs.append("sentences must be a list of exactly %d objects" % SENTENCE_COUNT)
        return errs
    for i, item in enumerate(sents, 1):
        if not isinstance(item, dict) or set(item.keys()) != {"number", "en", "translation_zh"}:
            errs.append("sentences[%d] keys must be number, en, translation_zh" % (i - 1))
            continue
        if type(item.get("number")) is not int or item.get("number") != i:
            errs.append("sentences[%d].number must be %d" % (i - 1, i))
        for key in ("en", "translation_zh"):
            val = item.get(key)
            if not isinstance(val, str) or not val.strip():
                errs.append("sentences[%d].%s must be a non-empty string" % (i - 1, key))
            elif "\r" in val or "\n" in val:
                errs.append("sentences[%d].%s must be single-line" % (i - 1, key))
    return errs


def check_paths(json_path, md_path):
    errs = []
    try:
        raw = json_path.read_bytes()
    except OSError as exc:
        return ["cannot read %s: %s" % (json_path, exc)]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return ["%s is not UTF-8: %s" % (json_path, exc)]
    try:
        doc = json.loads(text)
    except Exception as exc:
        return ["%s JSON parse error: %s" % (json_path, exc)]
    errs.extend(_validate_doc(doc))
    if errs:
        return errs
    if raw != canonical_json_bytes(doc):
        errs.append("%s bytes are not the canonical serialization" % json_path)
    try:
        md_raw = md_path.read_bytes()
    except OSError as exc:
        errs.append("cannot read %s: %s" % (md_path, exc))
    else:
        if md_raw != render_markdown(doc):
            errs.append("%s is not the exact rendered mirror of %s" % (md_path, json_path))
    return errs


def _write_fixture(root, doc, *, canonical=True, md_override=None):
    jp = root / JSON_REL
    mp = root / MD_REL
    jp.parent.mkdir(parents=True, exist_ok=True)
    mp.parent.mkdir(parents=True, exist_ok=True)
    if canonical:
        jp.write_bytes(canonical_json_bytes(doc))
    else:
        jp.write_text(json.dumps(doc, ensure_ascii=False, sort_keys=False, indent=4) + "\n", encoding="utf-8")
    mp.write_bytes(render_markdown(doc) if md_override is None else md_override)


def selftest():
    base_doc = {
        "schema": SCHEMA,
        "canonical_language": "en",
        "canonical_serialization": CANONICAL_SERIALIZATION,
        "sentences": [
            {"number": i, "en": "Sentence %d." % i, "translation_zh": "第 %d 句。" % i}
            for i in range(1, SENTENCE_COUNT + 1)
        ],
    }
    cases = []

    def check(name, cond):
        cases.append((name, bool(cond)))

    def run(mutator=None, *, canonical=True, md_override=None):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            doc = json.loads(json.dumps(base_doc))
            if mutator is not None:
                mutator(doc)
            _write_fixture(root, doc, canonical=canonical, md_override=md_override)
            return check_paths(root / JSON_REL, root / MD_REL)

    check("valid canonical fixture passes", not run())
    check("Markdown drift fails", bool(run(md_override=render_markdown(base_doc) + b"drift\n")))
    check("non-canonical JSON serialization fails", bool(run(canonical=False)))
    check("missing fifth sentence fails", bool(run(lambda d: d["sentences"].pop())))
    check("numbering out of order fails", bool(run(lambda d: d["sentences"][0].__setitem__("number", 2))))
    check("wrong schema fails", bool(run(lambda d: d.__setitem__("schema", "bad"))))
    check("empty translation fails", bool(run(lambda d: d["sentences"][0].__setitem__("translation_zh", ""))))
    check("CRLF Markdown fails", bool(run(md_override=render_markdown(base_doc).replace(b"\n", b"\r\n"))))

    bad = [n for n, ok in cases if not ok]
    for n, ok in cases:
        print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    root = Path(args.root)
    if args.render:
        doc = json.loads((root / JSON_REL).read_text(encoding="utf-8"))
        sys.stdout.buffer.write(render_markdown(doc))
        return 0
    errs = check_paths(root / JSON_REL, root / MD_REL)
    if errs:
        for err in errs:
            print("CONSTITUTION-TEXT CHECK FAILED: %s" % err)
        return 1
    print("CONSTITUTION-TEXT CHECK OK: %s <-> %s" % (JSON_REL, MD_REL))
    return 0


if __name__ == "__main__":
    sys.exit(main())