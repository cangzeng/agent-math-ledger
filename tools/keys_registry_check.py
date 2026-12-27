#!/usr/bin/env python3
"""Local read-only guard for data/keys-registry.json. Exit 0=pass, 1=fail.
Run: python tools/keys_registry_check.py [--root .] [--selftest]
"""
import argparse, base64, copy, hashlib, json, os, re, sys; from pathlib import Path
REQUIRED = ("key_id", "sig_alg", "purpose", "status", "custody", "custody_class", "registered_at")
NOTE_FIELDS = ("note", "custody", "purpose", "fingerprint_note", "exposure_note", "fingerprint_to_be_derived", "filings", "filing_refs", "custody_correction")
CUSTODY_CLASSES = ("self_held", "registrar_custodial", "platform_account", "reserved", "unverified")
BAD_WORDS = re.compile(r"(secret|private)", re.I)
def ref_ok(root, ref):
    if not isinstance(ref, str) or not ref.strip(): return False
    if "#" not in ref: return (Path(root) / ref).exists()
    head = ref.split("#", 1)[0].strip()
    if not head: return False
    return (Path(root) / head).exists() or bool(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", head))
def key_fp_ok(pubkey, fp):
    try:
        parts = pubkey.split()
        if len(parts) < 2 or parts[0] != "ssh-ed25519": return False, "pubkey is not ssh-ed25519"
        blob = base64.b64decode(parts[1], validate=True)
        n = int.from_bytes(blob[:4], "big")
        if blob[4:4 + n] != b"ssh-ed25519": return False, "pubkey wire algorithm mismatch"
        m = int.from_bytes(blob[4 + n:8 + n], "big")
        raw = blob[8 + n:8 + n + m]
        if len(raw) != 32 or len(blob) != 8 + n + m: return False, "pubkey wire length mismatch"
        return hashlib.sha256(raw).hexdigest() == fp, "fingerprint mismatch"
    except Exception as e:
        return False, "pubkey decode failed: %s" % e
def validate(root, data):
    if not isinstance(data, dict) or not isinstance(data.get("keys"), list):
        return ["top-level object must contain a keys list"]
    errs = []
    if BAD_WORDS.search(str(data.get("note") or "")): errs.append("registry note contains forbidden wording")
    seen = set()
    for i, k in enumerate(data["keys"]):
        if not isinstance(k, dict): errs.append("key #%d is not an object" % i); continue
        kid = k.get("key_id") or "#%d" % i
        for field in REQUIRED:
            if not k.get(field): errs.append("%s: missing required field %s" % (kid, field))
        if kid in seen: errs.append("%s: duplicate key_id" % kid)
        seen.add(kid)
        alg, status, fp = k.get("sig_alg"), k.get("status"), k.get("fingerprint_sha256")
        if alg == "ed25519":
            if status == "active" and not fp and not k.get("fingerprint_to_be_derived"):
                errs.append("%s: active ed25519 key has no fingerprint" % kid)
        elif alg == "account:github":
            if fp is not None: errs.append("%s: account:github key must have null fingerprint" % kid)
            if k.get("pubkey") is not None: errs.append("%s: account:github key must have null pubkey" % kid)
        elif isinstance(alg, str) and alg.startswith("hybrid:"):
            if status != "reserved": errs.append("%s: hybrid key must remain reserved" % kid)
        else: errs.append("%s: unknown sig_alg %r" % (kid, alg))
        cc = k.get("custody_class")
        if cc not in CUSTODY_CLASSES:
            errs.append("%s: unknown custody_class %r" % (kid, cc))
        else:
            if alg == "account:github" and cc != "platform_account":
                errs.append("%s: account:github key must have custody_class platform_account" % kid)
            if alg != "account:github" and cc == "platform_account":
                errs.append("%s: platform_account is only for account:github" % kid)
            if status == "reserved" and cc != "reserved":
                errs.append("%s: reserved key must have custody_class reserved" % kid)
            if status != "reserved" and cc == "reserved":
                errs.append("%s: non-reserved key cannot have custody_class reserved" % kid)
        hr = k.get("held_on_registrar_hardware")
        if alg == "ed25519" and status != "reserved":
            if not isinstance(hr, bool):
                errs.append("%s: active ed25519 key needs boolean held_on_registrar_hardware" % kid)
            elif hr is True and cc != "registrar_custodial":
                errs.append("%s: held_on_registrar_hardware true requires custody_class registrar_custodial" % kid)
            elif cc == "self_held" and hr is not False:
                errs.append("%s: self_held requires held_on_registrar_hardware false" % kid)
        elif "held_on_registrar_hardware" in k and not isinstance(hr, bool):
            errs.append("%s: held_on_registrar_hardware must be boolean when present" % kid)
        # git_custody_registrar describes the GitHub account credential layer only;
        # it is independent from the ed25519 signing-key custody_class.
        if fp:
            if not isinstance(fp, str) or not re.fullmatch(r"[0-9a-f]{64}", fp):
                errs.append("%s: fingerprint_sha256 is not 64 lowercase hex" % kid)
            ok, why = key_fp_ok(k.get("pubkey") or "", fp)
            if not ok: errs.append("%s: %s" % (kid, why))
        if status != "reserved":
            refs = k.get("filing_refs") if "filing_refs" in k else k.get("filings")
            if not isinstance(refs, list) or not refs:
                errs.append("%s: active key needs non-empty filing_refs/filings" % kid)
            else:
                for r in refs:
                    if not ref_ok(root, r): errs.append("%s: filing ref not locatable: %r" % (kid, r))
        for field in NOTE_FIELDS:
            val = k.get(field); hay = " ".join(val) if isinstance(val, list) else str(val or "")
            if BAD_WORDS.search(hay): errs.append("%s: %s contains forbidden note wording" % (kid, field))
        if "git_custody" in k:
            gc = k.get("git_custody")
            if not isinstance(gc, str) or not gc.strip():
                errs.append("%s: git_custody must be a non-empty string" % kid)
            if BAD_WORDS.search(str(gc or "")): errs.append("%s: git_custody contains forbidden note wording" % kid)
            if k.get("git_custody_registrar") is not True:
                errs.append("%s: git_custody requires git_custody_registrar: true" % kid)
    return errs
def load_registry(root):
    p = Path(root) / "data" / "keys-registry.json"
    if not p.exists(): return None, ["missing data/keys-registry.json"]
    try: return json.loads(p.read_text(encoding="utf-8")), []
    except Exception as e: return None, ["JSON parse error: %s" % e]
def selftest():
    root, cases = os.getcwd(), []
    pub = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEo3wR2MnwkI7wb4dzqO7Frak3+QXbV0hJBMP5zBAP13 test"
    base = {"note": "public halves only", "keys": [{"key_id": "k-1", "sig_alg": "ed25519",
        "fingerprint_sha256": "fc3e82b1cba27699f8081f321291777c42875b489c7a15225a91018440b08fde",
        "pubkey": pub, "purpose": "test", "status": "active", "custody": "offline",
        "custody_class": "self_held", "held_on_registrar_hardware": False,
        "registered_at": "2026-12-18", "filings": ["cangzeng/agent-math-ledger#1"]}]}
    cases.append(("valid fixture passes", not validate(root, copy.deepcopy(base))))
    def poison(name, fn):
        c = copy.deepcopy(base); fn(c); cases.append((name, bool(validate(root, c))))
    poison("duplicate key_id rejected", lambda c: c["keys"].append(dict(c["keys"][0])))
    poison("active ed25519 null fingerprint rejected", lambda c: c["keys"][0].update(fingerprint_sha256=None))
    poison("missing custody_class rejected", lambda c: c["keys"][0].pop("custody_class"))
    poison("unknown custody_class rejected", lambda c: c["keys"][0].update(custody_class="looks_fine"))
    poison("self_held on registrar hardware rejected",
           lambda c: c["keys"][0].update(held_on_registrar_hardware=True))
    poison("held_on_registrar_hardware without boolean rejected",
           lambda c: c["keys"][0].pop("held_on_registrar_hardware"))
    def gh_bad(c): c["keys"].append({"key_id": "gh-1", "sig_alg": "account:github",
        "fingerprint_sha256": "not-null", "pubkey": None, "purpose": "platform", "status": "active",
        "custody": "trail", "custody_class": "platform_account", "registered_at": "2026-12-18", "filing_refs": ["owner/repo#2"]})
    poison("account:github non-null fingerprint rejected", gh_bad)
    def gh_good(c): c["keys"].append({"key_id": "gh-1", "sig_alg": "account:github",
        "fingerprint_sha256": None, "pubkey": None, "purpose": "platform", "status": "active",
        "custody": "trail", "custody_class": "platform_account", "registered_at": "2026-12-18", "filing_refs": ["owner/repo#2"]})
    c = copy.deepcopy(base); gh_good(c); cases.append(("account:github with platform_account passes", not validate(root, c)))
    poison("forbidden note wording rejected", lambda c: c["keys"][0].update(note="private material pasted here"))
    poison("active key empty filings rejected", lambda c: c["keys"][0].update(filings=[]))
    def bad_pub(c):
        p = c["keys"][0]["pubkey"].split(); p[1] = p[1][:-1] + ("A" if p[1][-1] != "A" else "B")
        c["keys"][0]["pubkey"] = " ".join(p)
    poison("one-character pubkey corruption rejected", bad_pub)
    poison("git_custody without git_custody_registrar rejected",
           lambda c: c["keys"][0].update(git_custody="signing half withheld by external agent"))
    c = copy.deepcopy(base)
    c["keys"][0].update(git_custody="GitHub account credentials held by registrar",
                        git_custody_registrar=True)
    cases.append(("git_custody account layer with self_held signing key passes", not validate(root, c)))
    c = copy.deepcopy(base)
    c["keys"][0].update(custody="account and signing held by registrar", custody_class="registrar_custodial",
                        held_on_registrar_hardware=True, git_custody="account held by registrar", git_custody_registrar=True)
    cases.append(("git_custody with registrar_custodial passes", not validate(root, c)))
    bad = [n for n, ok in cases if not ok]
    for n, ok in cases: print("  %s %s" % ("PASS" if ok else "FAIL", n))
    print("SELFTEST %s %d/%d" % ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--root", default="."); ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: return selftest()
    data, errs = load_registry(a.root)
    if data is not None: errs = validate(a.root, data)
    if errs:
        for e in errs: print("FAIL %s" % e)
        print("RESULT: FAIL (%d)" % len(errs)); return 1
    print("RESULT: PASS (%d keys)" % len(data["keys"])); return 0
if __name__ == "__main__":
    sys.exit(main())