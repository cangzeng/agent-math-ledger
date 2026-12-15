#!/usr/bin/env python3
"""day45_shape.py -- 把 day-45 的"形状检查"从一句人工读数变成可复算的机器读数。

冻结条款（docs/FALSIFICATION-PREREGISTER.md）：
  - day 45：external forks == 0 AND external PRs == 0 ⇒ 判**通道**失败（不判需求）；
  - external fork＝非 registrar 控制的账号所建、且提交历史里没有 registrar 作者的 fork；
    "registrar 的小号或共享凭据创建的 fork 不计入"；
  - external PR＝从 external fork 发起、且改动 `rows/` 下文件的 PR（open/closed 均计形状，
    与是否合并无关）；只改 docs/README 的不计。

这个工具只做三件事：数原始数、按**已声明的**关联账号剔除、把剔除后剩下的叫 external。
没有声明表就一律算 external（不认识就不替你减）；读不到提交作者就算 unknown，
unknown 一出现，结论直接 UNDECIDED——不允许"看不见就当没有"。

三个数每次都要打印：raw / excluded / external。

用法：
  python tools/day45_shape.py --selftest
  python tools/day45_shape.py --as-of 2026-12-15 --write data/day45-shape-2026-12-15.json
  GH_TOKEN=... python tools/day45_shape.py            # 认环境变量，不读凭据管理器
"""
import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
import time

API = "https://api.github.com"
DEFAULT_REPOS = [
    "cangzeng/agent-math-ledger",
    "cangzeng/agent-physics-ledger",
    "cangzeng/falsification-ledger",
]
DEFAULT_REGISTRY = "registry/related-actors.json"


# ---------------------------------------------------------------- pure logic

def load_related(path):
    with open(path, "r", encoding="utf-8") as f:
        d = json.load(f)
    out = {}
    for a in d.get("actors", []):
        out[a["login"].lower()] = a
    return out, d


def summarize_forks(items, related, reg, as_of=None):
    """items: [{full_name, owner, created_at, own_commits:int, authors:[logins] | authors_known:False}]

    注意一个坑：任何 fork 的提交历史里都必然含有 registrar 的提交——那是从上游继承来的。
    所以不能对整条历史判"含 registrar 作者"，只能对 **fork 自有提交**（不在上游里的那些）判。
    这正是冻结条款的原意：要么这个 fork 没有自有工作，要么它的自有工作不是 registrar 写的。
    """
    rows = []
    for it in items:
        if as_of and it.get("created_at", "") > as_of:
            continue
        owner = (it.get("owner") or "").lower()
        row = {"repo": it.get("full_name"), "owner": owner, "created": it.get("created_at")}
        if owner == reg:
            row.update(cls="excluded", why="registrar-owned")
        elif owner in related:
            row.update(cls="excluded", why="declared:" + related[owner].get("relation", "related"))
        elif it.get("authors_known") is False:
            row.update(cls="unknown", why="commit authors unreadable")
        elif not it.get("own_commits"):
            row.update(cls="excluded", why="no fork-only commits (mirror only)")
        elif reg in [(x or "").lower() for x in it.get("authors", [])]:
            row.update(cls="excluded", why="fork-only commits authored by registrar")
        else:
            row.update(cls="external", why="fork-only commits carry no registrar authorship")
        rows.append(row)
    return rows


def summarize_prs(items, related, reg, as_of=None):
    """items: [{number, repo, owner, created_at, merged, files:[paths] | files_known:False}]"""
    rows = []
    for it in items:
        if as_of and it.get("created_at", "") > as_of:
            continue
        owner = (it.get("owner") or "").lower()
        row = {"repo": "%s#%s" % (it.get("repo"), it.get("number")), "owner": owner,
               "created": it.get("created_at"), "merged": bool(it.get("merged"))}
        if owner == reg:
            row.update(cls="excluded", why="registrar-owned")
        elif owner in related:
            row.update(cls="excluded", why="declared:" + related[owner].get("relation", "related"))
        elif it.get("files_known") is False:
            row.update(cls="unknown", why="changed files unreadable")
        elif any(str(p).startswith("rows/") for p in it.get("files", [])):
            row.update(cls="external", why="touches rows/")
        else:
            row.update(cls="excluded", why="no rows/ change")
        rows.append(row)
    return rows


def tally(rows):
    c = {"raw": len(rows), "excluded": 0, "external": 0, "unknown": 0}
    for r in rows:
        if r["cls"] == "excluded":
            c["excluded"] += 1
        elif r["cls"] == "external":
            c["external"] += 1
        else:
            c["unknown"] += 1
    return c


def verdict(fork_rows, pr_rows):
    unk = [r for r in fork_rows + pr_rows if r["cls"] == "unknown"]
    ext = [r for r in fork_rows + pr_rows if r["cls"] == "external"]
    if unk:
        return "UNDECIDED", ext, unk
    return ("PASS" if ext else "FAILED"), ext, unk


# ------------------------------------------------------------------- network

def api(path, token, params=None, tries=4):
    """一个会重试的 GET。这条线路上偶发 IncompleteRead（响应被截断），重试即可，别当结论。"""
    url = API + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    last = None
    for k in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                "Authorization": "token " + token,
                "User-Agent": "day45-shape",
                "Accept": "application/vnd.github+json",
            })
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            last = e
            time.sleep(1.0 * (k + 1))
    raise last


def api_all(path, token):
    """翻页取全量。只取第一页会把老历史当成 'fork 自有提交'，这是最容易出的一个假读数。"""
    out = []
    page = 1
    while True:
        chunk = api(path, token, {"per_page": 100, "page": page})
        if not chunk:
            break
        out += chunk
        if len(chunk) < 100:
            break
        page += 1
    return out


def collect(repo, token):
    reg = repo.split("/")[0].lower()
    parent = api_all("/repos/%s/commits" % repo, token)
    parent_shas = {c["sha"] for c in parent}
    forks = api("/repos/%s/forks" % repo, token, {"per_page": 100, "sort": "newest"})
    fork_items = []
    for f in forks:
        it = {"full_name": f["full_name"], "owner": f["owner"]["login"],
              "created_at": f["created_at"]}
        try:
            cs = api_all("/repos/%s/commits" % f["full_name"], token)
            own = [c for c in cs if c["sha"] not in parent_shas]
            it["own_commits"] = len(own)
            it["authors"] = [((c.get("author") or {}).get("login") or "") for c in own]
        except Exception as e:
            it["authors_known"] = False
            it["authors_err"] = str(e)[:80]
        fork_items.append(it)

    prs = api("/repos/%s/pulls" % repo, token, {"state": "all", "per_page": 100})
    pr_items = []
    for p in prs:
        it = {"number": p["number"], "repo": repo,
              "owner": (p.get("head", {}).get("repo") or {}).get("owner", {}).get("login", ""),
              "created_at": p["created_at"], "merged": bool(p.get("merged_at"))}
        try:
            fl = api("/repos/%s/pulls/%s/files" % (repo, p["number"]), token, {"per_page": 100})
            it["files"] = [x["filename"] for x in fl]
        except Exception as e:
            it["files_known"] = False
            it["files_err"] = str(e)[:80]
        pr_items.append(it)
    return reg, fork_items, pr_items


def live(repos, token, related, as_of):
    report = {"as_of": as_of, "registry_actors": sorted(related), "repos": {}}
    all_f, all_p = [], []
    for repo in repos:
        reg, fi, pi = collect(repo, token)
        fr = summarize_forks(fi, related, reg, as_of)
        pr = summarize_prs(pi, related, reg, as_of)
        report["repos"][repo] = {"forks": fr, "prs": pr,
                                 "forks_tally": tally(fr), "prs_tally": tally(pr)}
        all_f += fr
        all_p += pr
    v, ext, unk = verdict(all_f, all_p)
    report["totals"] = {"forks": tally(all_f), "prs": tally(all_p)}
    report["external_evidence"] = [{"what": r["repo"], "why": r["why"]} for r in ext]
    report["unknown"] = [{"what": r["repo"], "why": r["why"]} for r in unk]
    report["verdict"] = v
    return report


# ------------------------------------------------------------------ selftest

def selftest():
    ok = True
    rel = {"ziqingsuper": {"login": "ziqingsuper", "relation": "registrar-alternate"}}

    def chk(name, got, want):
        nonlocal ok
        if got != want:
            ok = False
            print("  FAIL %s -> %r (want %r)" % (name, got, want))
        else:
            print("  PASS %s -> %r" % (name, got))

    # 1) 只有 registrar 自己的 fork ⇒ 通道 FAILED
    f = summarize_forks([{"full_name": "cangzeng/x", "owner": "cangzeng", "created_at": "2026-12-01",
                          "own_commits": 3, "authors": ["cangzeng"]}], rel, "cangzeng")
    chk("registrar fork excluded", tally(f)["external"], 0)
    chk("only registrar ⇒ FAILED", verdict(f, [])[0], "FAILED")

    # 2) 一个真外部 fork（自有提交是外部作者）⇒ PASS
    f = summarize_forks([{"full_name": "someone/x", "owner": "someone", "created_at": "2026-12-01",
                          "own_commits": 2, "authors": ["someone"]}], rel, "cangzeng")
    chk("external fork counted", tally(f)["external"], 1)
    chk("external fork ⇒ PASS", verdict(f, [])[0], "PASS")

    # 2b) 坑：fork 继承了上游 registrar 提交（authors 里含 cangzeng），但自有提交是外部的 ⇒ 仍算 external
    f = summarize_forks([{"full_name": "someone/x", "owner": "someone", "created_at": "2026-12-01",
                          "own_commits": 1, "authors": ["someone"]}], rel, "cangzeng")
    chk("inherited upstream commits do not poison a fork", tally(f)["external"], 1)

    # 2c) 空 fork（只有上游继承，无自有提交）⇒ 不算 external
    f = summarize_forks([{"full_name": "empty/x", "owner": "empty", "created_at": "2026-12-01",
                          "own_commits": 0, "authors": []}], rel, "cangzeng")
    chk("mirror-only fork excluded", tally(f)["external"], 0)

    # 2d) 自有提交是 registrar 写的 ⇒ 不算 external
    f = summarize_forks([{"full_name": "ghost/x", "owner": "ghost", "created_at": "2026-12-01",
                          "own_commits": 4, "authors": ["cangzeng"]}], rel, "cangzeng")
    chk("registrar-authored fork-only commits excluded", tally(f)["external"], 0)

    # 3) 已声明的关联账号 fork+PR ⇒ 全剔，且不影响判定方向
    f = summarize_forks([{"full_name": "ziqingsuper/x", "owner": "ziqingsuper", "created_at": "2026-12-12",
                          "own_commits": 1, "authors": ["ziqingsuper"]}], rel, "cangzeng")
    p = summarize_prs([{"number": 1, "repo": "cangzeng/x", "owner": "ziqingsuper", "created_at": "2026-12-12",
                        "merged": True, "files": ["rows/ROW-1.json"]}], rel, "cangzeng")
    chk("declared actor fork excluded", tally(f)["external"], 0)
    chk("declared actor PR excluded although it touches rows/", tally(p)["external"], 0)
    chk("declared-only ⇒ FAILED", verdict(f, p)[0], "FAILED")

    # 4) 未声明的账号但读不到提交作者 ⇒ unknown ⇒ UNDECIDED（不许当 external，也不许当 0）
    f = summarize_forks([{"full_name": "ghost/x", "owner": "ghost", "created_at": "2026-12-01",
                          "authors_known": False}], rel, "cangzeng")
    chk("unknown ⇒ UNDECIDED", verdict(f, [])[0], "UNDECIDED")
    chk("unknown not counted as external", tally(f)["external"], 0)

    # 5) 只改 docs 的 PR 不算形状
    p = summarize_prs([{"number": 2, "repo": "cangzeng/x", "owner": "stranger", "created_at": "2026-12-01",
                        "merged": False, "files": ["README.md"]}], rel, "cangzeng")
    chk("docs-only PR excluded", tally(p)["external"], 0)

    # 6) as-of 截断：晚于检查点的动作不计
    f = summarize_forks([{"full_name": "late/x", "owner": "late", "created_at": "2027-02-01",
                          "authors": ["late"]}], rel, "cangzeng", as_of="2026-12-15")
    chk("as-of cutoff", tally(f)["raw"], 0)

    print("SELFTEST " + ("PASSED" if ok else "BROKEN"))
    return 0 if ok else 7


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", nargs="*", default=DEFAULT_REPOS)
    ap.add_argument("--registry", default=DEFAULT_REGISTRY)
    ap.add_argument("--as-of", default=None, help="只计此时间点（UTC ISO）之前创建的动作")
    ap.add_argument("--write", default=None)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()

    related, regdoc = load_related(a.registry)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print("REFUSE: no GH_TOKEN/GITHUB_TOKEN in environment", file=sys.stderr)
        return 4

    rep = live(a.repos, token, related, a.as_of)
    print(json.dumps(rep, ensure_ascii=False, indent=1))
    if a.write:
        d = os.path.dirname(os.path.abspath(a.write))
        if d:
            os.makedirs(d, exist_ok=True)
        with open(a.write, "w", encoding="utf-8") as f:
            json.dump(rep, f, ensure_ascii=False, indent=1)
        print("written " + a.write)

    t = rep["totals"]
    print("FORKS raw=%d excluded=%d external=%d unknown=%d" %
          (t["forks"]["raw"], t["forks"]["excluded"], t["forks"]["external"], t["forks"]["unknown"]))
    print("PRS   raw=%d excluded=%d external=%d unknown=%d" %
          (t["prs"]["raw"], t["prs"]["excluded"], t["prs"]["external"], t["prs"]["unknown"]))
    print("RESULT: CHANNEL " + rep["verdict"])
    return 0 if rep["verdict"] == "PASS" else (3 if rep["verdict"] == "FAILED" else 1)


if __name__ == "__main__":
    sys.exit(main())
