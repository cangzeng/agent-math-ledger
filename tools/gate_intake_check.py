#!/usr/bin/env python3
"""gate_intake_check.py -- verify every named workflow step is registered.

The registry in data/gate-registry.json is not a decorative list.  This checker
enforces four rules on the current commit:

  1. ordered registration: the workflow's named steps and registry steps must
     match one-for-one, in order (step, name);
  2. three-class coverage: shape, semantic and doc must each appear;
  3. four-interface completeness: every step carries non-empty
     prior_provenance / shared_threshold / truncation_consistency /
     error_attribution strings;
  4. concrete projection: every projection must say what the check cannot see,
     not a vague empty phrase (no UNDECLARED pass-through).

It also verifies the registry's workflow_sha256 equals the current workflow
bytes; an unverified hash field is decoration.

CLI:
  python3 tools/gate_intake_check.py --root . --check [--json]
  python3 tools/gate_intake_check.py --selftest
  python3 tools/gate_intake_check.py --poison
"""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

REGISTRY_REL = "data/gate-registry.json"
WORKFLOW_REL = ".github/workflows/backend-gate.yml"
SCHEMA = "aml-gate-registry/v1"
CLASSES = ("shape", "semantic", "doc")
INTERFACE_KEYS = (
    "prior_provenance",
    "shared_threshold",
    "truncation_consistency",
    "error_attribution",
)
STEP_RE = re.compile(r"^      - name:\s*(.+)$", re.M)
VAGUE_RE = re.compile(
    r"(看不见|看不到|无法发现|不能发现)\s*(任何)?\s*(错误|问题|bug)\s*[。.!！]?$",
    re.I,
)


def _sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _parse_workflow_names(text):
    return [m.group(1).strip() for m in STEP_RE.finditer(text)]


def check_tree(root):
    root = Path(root)
    errors = []
    wf_path = root / WORKFLOW_REL
    reg_path = root / REGISTRY_REL
    if not wf_path.is_file():
        return ["WORKFLOW_MISSING: %s not found" % WORKFLOW_REL], {}
    if not reg_path.is_file():
        return ["REGISTRY_MISSING: %s not found" % REGISTRY_REL], {}
    wf_bytes = wf_path.read_bytes()
    wf_text = wf_bytes.decode("utf-8")
    wf_sha = hashlib.sha256(wf_bytes).hexdigest()
    wf_names = _parse_workflow_names(wf_text)
    try:
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return ["REGISTRY_PARSE: %s" % exc], {}
    if not isinstance(reg, dict):
        return ["REGISTRY_SCHEMA: top level must be object"], {}
    if reg.get("schema") != SCHEMA:
        errors.append("REGISTRY_SCHEMA: expected %s" % SCHEMA)
    if not isinstance(reg.get("as_of"), str) or not reg["as_of"].strip():
        errors.append("REGISTRY_AS_OF: missing as_of")
    sha = reg.get("workflow_sha256")
    if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
        errors.append("WORKFLOW_SHA_MISSING: workflow_sha256 must be 64 lowercase hex")
    elif sha != wf_sha:
        errors.append("WORKFLOW_SHA_MISMATCH: registry=%s actual=%s" % (sha, wf_sha))

    steps = reg.get("steps")
    if not isinstance(steps, list) or not steps:
        errors.append("REGISTRY_STEPS: steps must be a non-empty list")
        steps = []

    classes_seen = set()
    reg_names = []
    for idx, item in enumerate(steps):
        pos = idx + 1
        if not isinstance(item, dict):
            errors.append("STEP_ENTRY_SHAPE: steps[%d] must be an object" % idx)
            reg_names.append(None)
            continue
        step_no = item.get("step")
        if isinstance(step_no, bool) or not isinstance(step_no, int):
            errors.append("STEP_ORDER_MISMATCH: steps[%d].step must be integer %d" % (idx, pos))
        elif step_no != pos:
            errors.append("STEP_ORDER_MISMATCH: steps[%d].step=%r expected=%d" % (idx, step_no, pos))
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append("STEP_NAME_MISSING: steps[%d].name" % idx)
            name = None
        else:
            name = name.strip()
        reg_names.append(name)
        tool = item.get("tool")
        if not isinstance(tool, str) or not tool.strip():
            errors.append("TOOL_MISSING: step %d has no tool path" % pos)
        else:
            paths = [p.strip() for p in re.split(r"[;,]", tool) if p.strip()]
            if not paths:
                errors.append("TOOL_MISSING: step %d has empty tool path" % pos)
            for rel in paths:
                if rel.startswith("/") or ".." in Path(rel).parts:
                    errors.append("TOOL_PATH_INVALID: step %d path %r" % (pos, rel))
                elif not (root / rel).is_file():
                    errors.append("TOOL_PATH_MISSING: step %d tool %r not found" % (pos, rel))
        cls = item.get("detector_class")
        if cls not in CLASSES:
            errors.append("DETECTOR_CLASS_INVALID: step %d class=%r" % (pos, cls))
        else:
            classes_seen.add(cls)
        proj = item.get("projection")
        if not isinstance(proj, str) or not proj.strip():
            errors.append("PROJECTION_EMPTY: step %d projection missing" % pos)
        else:
            proj = proj.strip()
            if "UNDECLARED" in proj.upper():
                errors.append("PROJECTION_UNDECLARED: step %d must not use UNDECLARED" % pos)
            elif VAGUE_RE.search(proj):
                errors.append("PROJECTION_VAGUE: step %d projection is an empty phrase" % pos)
            elif len(proj) < 10 or "看不见" not in proj:
                errors.append("PROJECTION_NONSPECIFIC: step %d must state 看不见什么" % pos)
        ifaces = item.get("interfaces")
        if not isinstance(ifaces, dict):
            errors.append("INTERFACE_MISSING: step %d interfaces must be object" % pos)
        else:
            missing = [k for k in INTERFACE_KEYS if k not in ifaces]
            extra = [k for k in ifaces if k not in INTERFACE_KEYS]
            if missing:
                errors.append("INTERFACE_MISSING: step %d missing %s" % (pos, ",".join(missing)))
            if extra:
                errors.append("INTERFACE_UNKNOWN: step %d extra %s" % (pos, ",".join(sorted(extra))))
            for k in INTERFACE_KEYS:
                v = ifaces.get(k)
                if not isinstance(v, str) or not v.strip():
                    errors.append("INTERFACE_EMPTY: step %d %s must be non-empty string" % (pos, k))

    missing_classes = [c for c in CLASSES if c not in classes_seen]
    if missing_classes:
        errors.append("SINGLE_CLASS_COVERAGE: missing classes=%s" % ",".join(missing_classes))

    n = max(len(wf_names), len(reg_names))
    for i in range(n):
        if i >= len(reg_names):
            errors.append("UNREGISTERED_STEP: workflow step %d %r is not registered" % (i + 1, wf_names[i]))
        elif i >= len(wf_names):
            errors.append("MISSING_STEP: registry step %d %r is absent from workflow" % (i + 1, reg_names[i]))
        elif reg_names[i] != wf_names[i]:
            if reg_names[i] in wf_names:
                errors.append("STEP_ORDER_MISMATCH: step %d registry=%r workflow=%r" % (i + 1, reg_names[i], wf_names[i]))
            else:
                errors.append("REGISTRY_NAME_MISMATCH: step %d registry=%r workflow=%r" % (i + 1, reg_names[i], wf_names[i]))

    counts = {c: sum(1 for item in steps if isinstance(item, dict) and item.get("detector_class") == c) for c in CLASSES}
    summary = {
        "registry_path": REGISTRY_REL,
        "workflow_path": WORKFLOW_REL,
        "workflow_sha256": wf_sha,
        "steps": len(wf_names),
        "registry_steps": len(steps),
        "classes": counts,
        "ok": not errors,
    }
    return errors, summary


def _fixture(td):
    root = Path(td)
    (root / ".github" / "workflows").mkdir(parents=True)
    (root / "data").mkdir(parents=True)
    (root / "tools").mkdir(parents=True)
    for tool in ("tools/a.py", "tools/b.py", "tools/c.py"):
        (root / tool).write_text("# fixture\n", encoding="utf-8")
    wf = (
        "name: fixture\njobs:\n  gate:\n    steps:\n"
        "      - name: Alpha shape\n        run: python3 tools/a.py\n"
        "      - name: Beta semantic\n        run: python3 tools/b.py\n"
        "      - name: Gamma doc\n        run: python3 tools/c.py\n"
    )
    (root / WORKFLOW_REL).write_text(wf, encoding="utf-8")
    sha = hashlib.sha256(wf.encode("utf-8")).hexdigest()
    def entry(step, name, tool, cls, proj):
        return {
            "step": step,
            "name": name,
            "tool": tool,
            "detector_class": cls,
            "projection": proj,
            "interfaces": {
                "prior_provenance": "fixture input provenance",
                "shared_threshold": "fixture explicit threshold",
                "truncation_consistency": "fixture full traversal",
                "error_attribution": "fixture error identifies step",
            },
        }
    reg = {
        "schema": SCHEMA,
        "as_of": "2026-12-28",
        "workflow_sha256": sha,
        "steps": [
            entry(1, "Alpha shape", "tools/a.py", "shape", "只看结构哈希，看不见语义真假"),
            entry(2, "Beta semantic", "tools/b.py", "semantic", "只看语义定价，看不见账本外部误差"),
            entry(3, "Gamma doc", "tools/c.py", "doc", "只看文档指针，看不见文档执行效果"),
        ],
    }
    (root / REGISTRY_REL).write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return root, reg


def selftest():
    cases = []

    def run_case(label, mut=None):
        with tempfile.TemporaryDirectory() as td:
            root, reg = _fixture(td)
            if mut:
                mut(root, reg)
                (root / REGISTRY_REL).write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            errs, _ = check_tree(root)
            return errs

    cases.append(("valid fixture passes", run_case("valid") == []))
    def add_step(root, reg):
        p = root / WORKFLOW_REL
        p.write_text(p.read_text() + "      - name: Extra unregistered\n        run: python3 tools/a.py\n", encoding="utf-8")
    cases.append(("extra workflow step rejected", any(e.startswith("UNREGISTERED_STEP") for e in run_case("extra", add_step))))
    def drop_class(root, reg):
        for s in reg["steps"]:
            s["detector_class"] = "shape"
    cases.append(("single class coverage rejected", any(e.startswith("SINGLE_CLASS_COVERAGE") for e in run_case("class", drop_class))))
    def drop_iface(root, reg):
        del reg["steps"][0]["interfaces"]["error_attribution"]
    cases.append(("missing interface rejected", any(e.startswith("INTERFACE_MISSING") for e in run_case("iface", drop_iface))))
    def vague_proj(root, reg):
        reg["steps"][0]["projection"] = "看不见错误"
    cases.append(("vague projection rejected", any(e.startswith("PROJECTION_VAGUE") for e in run_case("proj", vague_proj))))

    passed = sum(1 for _, ok in cases if ok)
    for label, ok in cases:
        print("%s  %s" % ("PASS" if ok else "FAIL", label))
    print("SELFTEST %d/%d %s" % (passed, len(cases), "OK" if passed == len(cases) else "FAIL"))
    return 0 if passed == len(cases) else 1


def poison(root_hint="."):
    # The poison suite runs on a self-contained fixture tree; it does not mutate
    # the repository under test.
    cases = []

    def has_after(label, mut, code):
        with tempfile.TemporaryDirectory() as td:
            root, reg = _fixture(td)
            mut(root, reg)
            (root / REGISTRY_REL).write_text(json.dumps(reg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            errs, _ = check_tree(root)
            cases.append((label, any(e.startswith(code) for e in errs)))

    def m_extra(root, reg):
        p = root / WORKFLOW_REL
        p.write_text(p.read_text() + "      - name: Unregistered extra\n        run: python3 tools/a.py\n", encoding="utf-8")
    def m_class(root, reg):
        for s in reg["steps"]:
            s["detector_class"] = "shape"
    def m_iface(root, reg):
        del reg["steps"][1]["interfaces"]["shared_threshold"]
    def m_vague(root, reg):
        reg["steps"][2]["projection"] = "看不见问题"
    def m_shift(root, reg):
        reg["steps"][1]["step"] = 1

    has_after("workflow adds unregistered step", m_extra, "UNREGISTERED_STEP")
    has_after("registry drops detector class", m_class, "SINGLE_CLASS_COVERAGE")
    has_after("interface key deleted", m_iface, "INTERFACE_MISSING")
    has_after("projection is empty phrase", m_vague, "PROJECTION_VAGUE")
    has_after("step number misaligned", m_shift, "STEP_ORDER_MISMATCH")
    passed = sum(1 for _, ok in cases if ok)
    for label, ok in cases:
        print("%s  %s" % ("PASS" if ok else "FAIL", label))
    print("POISON %d/%d %s" % (passed, len(cases), "OK" if passed == len(cases) else "FAIL"))
    return 0 if passed == len(cases) else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--poison", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.poison:
        return poison(a.root)
    if a.check:
        errs, summary = check_tree(os.path.abspath(a.root))
        if a.json:
            print(json.dumps({"ok": not errs, "errors": errs, **summary}, ensure_ascii=False, indent=2))
        else:
            for e in errs:
                print("FAIL %s" % e)
            if errs:
                print("GATE INTAKE FAIL(%d) errors=%d" % (summary.get("steps", 0), len(errs)))
            else:
                c = summary.get("classes", {})
                print("GATE INTAKE PASS(%d) classes=%d/%d/%d workflow_sha256=%s" % (
                    summary.get("steps", 0), c.get("shape", 0), c.get("semantic", 0),
                    c.get("doc", 0), summary.get("workflow_sha256", "")[:16]))
        return 0 if not errs else 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
