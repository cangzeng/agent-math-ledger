#!/usr/bin/env python3
"""anchor_sender.py — chain-side sender for the timelock-gated anchoring queue.

This is the write-side counterpart of `tools/anchor.py` and `tools/anchor_set.py`.
It keeps the gate authoritative: a transaction is only signed or sent after
I0-I6 are CLEAR, the item is still queued, the 48h timelock has elapsed, and the
actor is a signing authority.  The chain-facing surface is EIP-1559; private-key
signing is local and deterministic (secp256k1 + RFC 6979 + Keccak-256), so the
tool has no third-party package dependency.

Safety boundaries:
  * `dry-run` never sends a transaction; it only asks the configured RPC for
    chain id / nonce / fee data / gas estimate and prints an unsigned plan.
  * `broadcast` requires an explicit private-key file (`--key-file`) and a valid
    `anchor-set/v1` manifest.  It signs locally, sends raw bytes, polls the
    receipt, reads the transaction back, and only then records the batch in
    `anchors.json` and marks the queue item broadcast.
  * The tool does not read a key from the environment.  It never prints key
    material or the raw signed transaction to stdout; `--raw-out` is an explicit
    opt-in for isolated tests.

Usage:
  python tools/anchor_sender.py check --dir .anchor --id a1
  python tools/anchor_sender.py dry-run --dir .anchor --id a1 \\
      --network sepolia --from 0x... [--anchor-set data/anchor-set.json --root .]
  python tools/anchor_sender.py broadcast --dir .anchor --id a1 \\
      --network sepolia --key-file /path/to/key --anchor-set data/anchor-set.json

Schema: `anchor-sender-plan/v1`, `anchor-batches/v1` (`data/anchors.json`).
"""
import argparse
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import anchor  # noqa: E402
import anchor_set  # noqa: E402
import verify_anchor  # noqa: E402

PLAN_SCHEMA = "anchor-sender-plan/v1"
ANCHORS_SCHEMA = "anchor-batches/v1"
DEFAULT_ANCHORS = os.path.join("data", "anchors.json")

NETWORKS = {
    "sepolia": {
        "chain_id": 11155111,
        "rpc": "https://ethereum-sepolia-rpc.publicnode.com",
    },
    "base-mainnet": {
        "chain_id": 8453,
        "rpc": "https://mainnet.base.org",
    },
    "local": {
        "chain_id": 31337,
        "rpc": "http://127.0.0.1:8545",
    },
}

# ---------------------------------------------------------------- secp256k1

P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (
    0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
    0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8,
)


def _point_add(p, q):
    if p is None:
        return q
    if q is None:
        return p
    if p[0] == q[0]:
        if (p[1] + q[1]) % P == 0:
            return None
        lam = (3 * p[0] * p[0]) * pow(2 * p[1], -1, P) % P
    else:
        lam = (q[1] - p[1]) * pow(q[0] - p[0], -1, P) % P
    x3 = (lam * lam - p[0] - q[0]) % P
    y3 = (lam * (p[0] - x3) - p[1]) % P
    return x3, y3


def _point_mul(k, point):
    k %= N
    out = None
    addend = point
    while k:
        if k & 1:
            out = _point_add(out, addend)
        addend = _point_add(addend, addend)
        k >>= 1
    return out


def _pubkey(priv):
    return _point_mul(int.from_bytes(priv, "big"), G)


def public_key_bytes(priv):
    x, y = _pubkey(priv)
    return b"\x04" + x.to_bytes(32, "big") + y.to_bytes(32, "big")


def address_from_private_key(priv):
    body = public_key_bytes(priv)[1:]
    return "0x" + keccak256(body)[-20:].hex()


def parse_private_key(text):
    raw = text.strip()
    if raw.startswith("0x") or raw.startswith("0X"):
        raw = raw[2:]
    if len(raw) != 64:
        raise SenderError("private key must be 64 hex characters (with or without 0x)")
    try:
        key = bytes.fromhex(raw)
    except ValueError as exc:
        raise SenderError("private key is not hex: %s" % exc)
    val = int.from_bytes(key, "big")
    if not (1 <= val < N):
        raise SenderError("private key is outside the secp256k1 scalar range")
    return key


def load_private_key(path):
    if not path:
        raise SenderError("--key-file is required for signing")
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError as exc:
        raise SenderError("cannot read private key file: %s" % exc)
    return parse_private_key(text)


def _deterministic_k(priv_int, digest):
    x = priv_int.to_bytes(32, "big")
    z = int.from_bytes(digest, "big") % N
    h1 = z.to_bytes(32, "big")
    v = b"\x01" * 32
    k = b"\x00" * 32
    k = hmac.new(k, v + b"\x00" + x + h1, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    k = hmac.new(k, v + b"\x01" + x + h1, hashlib.sha256).digest()
    v = hmac.new(k, v, hashlib.sha256).digest()
    while True:
        t = b""
        while len(t) < 32:
            v = hmac.new(k, v, hashlib.sha256).digest()
            t += v
        cand = int.from_bytes(t[:32], "big")
        if 1 <= cand < N:
            return cand
        k = hmac.new(k, v + b"\x00", hashlib.sha256).digest()
        v = hmac.new(k, v, hashlib.sha256).digest()


def sign_digest(priv, digest):
    if len(digest) != 32:
        raise SenderError("digest must be 32 bytes")
    d = int.from_bytes(priv, "big")
    z = int.from_bytes(digest, "big")
    k = _deterministic_k(d, digest)
    rx, ry = _point_mul(k, G)
    r = rx % N
    if r == 0:
        raise SenderError("invalid ECDSA nonce (r=0)")
    s = (pow(k, -1, N) * (z + r * d)) % N
    if s == 0:
        raise SenderError("invalid ECDSA nonce (s=0)")
    y_parity = ry & 1
    if s > N // 2:
        s = N - s
        y_parity ^= 1
    return y_parity, r, s


def recover_address(digest, y_parity, r, s):
    x = r
    y2 = (pow(x, 3, P) + 7) % P
    y = pow(y2, (P + 1) // 4, P)
    if y % 2 != (y_parity & 1):
        y = P - y
    z = int.from_bytes(digest, "big")
    rinv = pow(r, -1, N)
    q = _point_add(_point_mul((s * rinv) % N, (x, y)),
                   _point_mul(((-z * rinv) % N) % N, G))
    if q is None:
        raise SenderError("signature recovered to point at infinity")
    body = q[0].to_bytes(32, "big") + q[1].to_bytes(32, "big")
    return "0x" + keccak256(body)[-20:].hex()


# ---------------------------------------------------------------- keccak-256

_KECCAK_ROT = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)
_KECCAK_RC = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A,
    0x8000000080008000, 0x000000000000808B, 0x0000000080000001,
    0x8000000080008081, 0x8000000000008009, 0x000000000000008A,
    0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089,
    0x8000000000008003, 0x8000000000008002, 0x8000000000000080,
    0x000000000000800A, 0x800000008000000A, 0x8000000080008081,
    0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)
_MASK64 = (1 << 64) - 1


def _rol64(x, n):
    if n == 0:
        return x & _MASK64
    return ((x << n) | (x >> (64 - n))) & _MASK64


def _keccak_f(a):
    for rc in _KECCAK_RC:
        c = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol64(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                a[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol64(a[x + 5 * y], _KECCAK_ROT[x][y])
        for x in range(5):
            for y in range(5):
                i = x + 5 * y
                a[i] = b[i] ^ ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
        a[0] ^= rc
    return a


def keccak256(data):
    rate = 136
    msg = bytearray(data)
    msg.append(0x01)
    while len(msg) % rate != rate - 1:
        msg.append(0)
    msg.append(0x80)
    a = [0] * 25
    for off in range(0, len(msg), rate):
        block = msg[off:off + rate]
        for i in range(rate // 8):
            a[i] ^= int.from_bytes(block[8 * i:8 * i + 8], "little")
        _keccak_f(a)
    return b"".join(a[i].to_bytes(8, "little") for i in range(4))


# ---------------------------------------------------------------- RLP + tx

def _int_bytes(n):
    if n < 0:
        raise SenderError("RLP cannot encode negative integers")
    if n == 0:
        return b""
    return n.to_bytes((n.bit_length() + 7) // 8, "big")


def rlp_encode(x):
    if isinstance(x, int):
        x = _int_bytes(x)
    if isinstance(x, (bytes, bytearray)):
        raw = bytes(x)
        if len(raw) == 1 and raw[0] < 0x80:
            return raw
        if len(raw) <= 55:
            return bytes([0x80 + len(raw)]) + raw
        length = _int_bytes(len(raw))
        return bytes([0xB7 + len(length)]) + length + raw
    if isinstance(x, (list, tuple)):
        payload = b"".join(rlp_encode(i) for i in x)
        if len(payload) <= 55:
            return bytes([0xC0 + len(payload)]) + payload
        length = _int_bytes(len(payload))
        return bytes([0xF7 + len(length)]) + length + payload
    raise SenderError("unsupported RLP type: %s" % type(x).__name__)


def rlp_decode(raw, offset=0):
    """Minimal RLP decoder used by selftests and readback checks."""
    if offset >= len(raw):
        raise SenderError("truncated RLP")
    b0 = raw[offset]
    if b0 < 0x80:
        return raw[offset:offset + 1], offset + 1
    if b0 <= 0xB7:
        n = b0 - 0x80
        return raw[offset + 1:offset + 1 + n], offset + 1 + n
    if b0 <= 0xBF:
        ll = b0 - 0xB7
        n = int.from_bytes(raw[offset + 1:offset + 1 + ll], "big")
        start = offset + 1 + ll
        return raw[start:start + n], start + n
    if b0 <= 0xF7:
        n = b0 - 0xC0
        end = offset + 1 + n
        out, cur = [], offset + 1
        while cur < end:
            item, cur = rlp_decode(raw, cur)
            out.append(item)
        return out, cur
    ll = b0 - 0xF7
    n = int.from_bytes(raw[offset + 1:offset + 1 + ll], "big")
    start = offset + 1 + ll
    end = start + n
    out, cur = [], start
    while cur < end:
        item, cur = rlp_decode(raw, cur)
        out.append(item)
    return out, cur


def normalize_address(addr, field="address"):
    if not isinstance(addr, str):
        raise SenderError("%s must be a hex address" % field)
    raw = addr.strip()
    if raw.startswith("0x") or raw.startswith("0X"):
        raw = raw[2:]
    if len(raw) != 40:
        raise SenderError("%s must be 20-byte hex (40 hex chars), got %r" % (field, addr))
    try:
        return "0x" + bytes.fromhex(raw).hex()
    except ValueError:
        raise SenderError("%s is not hex: %r" % (field, addr))


def _addr_bytes(addr):
    return bytes.fromhex(normalize_address(addr)[2:])


def tx_signing_hash(tx):
    unsigned = [
        tx["chain_id"], tx["nonce"], tx["max_priority_fee_per_gas"],
        tx["max_fee_per_gas"], tx["gas_limit"], _addr_bytes(tx["to"]),
        tx["value"], bytes.fromhex(tx["data"][2:]), [],
    ]
    return keccak256(b"\x02" + rlp_encode(unsigned))


def sign_eip1559_tx(tx, priv):
    y_parity, r, s = sign_digest(priv, tx_signing_hash(tx))
    unsigned = [
        tx["chain_id"], tx["nonce"], tx["max_priority_fee_per_gas"],
        tx["max_fee_per_gas"], tx["gas_limit"], _addr_bytes(tx["to"]),
        tx["value"], bytes.fromhex(tx["data"][2:]), [],
    ]
    return b"\x02" + rlp_encode(unsigned + [y_parity, r, s])


def decode_eip1559_tx(raw):
    if not raw or raw[0] != 0x02:
        raise SenderError("not an EIP-1559 transaction")
    body, end = rlp_decode(raw, 1)
    if end != len(raw) or not isinstance(body, list) or len(body) != 12:
        raise SenderError("malformed EIP-1559 transaction")
    def as_int(b):
        return int.from_bytes(b, "big")
    return {
        "chain_id": as_int(body[0]),
        "nonce": as_int(body[1]),
        "max_priority_fee_per_gas": as_int(body[2]),
        "max_fee_per_gas": as_int(body[3]),
        "gas_limit": as_int(body[4]),
        "to": "0x" + body[5].hex(),
        "value": as_int(body[6]),
        "data": "0x" + body[7].hex(),
        "access_list": body[8],
        "y_parity": as_int(body[9]),
        "r": as_int(body[10]),
        "s": as_int(body[11]),
    }


def verify_signed_tx(raw, expected_from):
    dec = decode_eip1559_tx(raw)
    unsigned = [
        dec["chain_id"], dec["nonce"], dec["max_priority_fee_per_gas"],
        dec["max_fee_per_gas"], dec["gas_limit"], _addr_bytes(dec["to"]),
        dec["value"], bytes.fromhex(dec["data"][2:]), [],
    ]
    digest = keccak256(b"\x02" + rlp_encode(unsigned))
    signer = recover_address(digest, dec["y_parity"], dec["r"], dec["s"])
    if signer != normalize_address(expected_from):
        raise SenderError("signature recovers to %s, expected %s" % (signer, expected_from))
    return dec, signer


# ---------------------------------------------------------------- gate + manifests

class SenderError(Exception):
    pass


class RpcError(SenderError):
    pass


def gate_check(store_dir, item_id, now=None, actor=None):
    st = anchor.load(store_dir)
    rows = anchor.check(st, now)
    fails = [r for r in rows if r[1] == "FAIL"]
    if fails:
        detail = "; ".join("%s: %s" % (r[0], r[2]) for r in fails)
        raise SenderError("gate BLOCKED: %s" % detail)
    it = st["items"].get(item_id)
    if not it:
        raise SenderError("unknown item %s" % item_id)
    if it["state"] != "queued":
        raise SenderError("item %s state is %s, not queued" % (item_id, it["state"]))
    actor = actor or "cold-1"
    if actor not in st["policy"]["sign_authorities"]:
        raise SenderError("%s is not a signing authority" % actor)
    current = anchor.parse_ts(now or anchor.now_iso())
    gap = (current - anchor.parse_ts(it["queued_ts"])).total_seconds() / 3600.0
    if gap < st["policy"]["timelock_hours"]:
        raise SenderError("timelock not elapsed: %.1fh < %dh" % (gap, st["policy"]["timelock_hours"]))
    return st, it, rows, gap


def load_and_verify_anchor_set(root, set_path):
    if not os.path.isfile(set_path):
        raise SenderError("anchor-set manifest missing: %s" % set_path)
    try:
        st = anchor_set.load_set(set_path)
    except Exception as exc:
        raise SenderError("cannot read anchor-set %s: %s" % (set_path, exc))
    if st.get("schema") != anchor_set.SCHEMA:
        raise SenderError("anchor-set schema must be %s" % anchor_set.SCHEMA)
    rows, root_ok, expect_root = verify_anchor.evaluate(root, st)
    bad = [r for r in rows if r["status"] != "MATCH"]
    if bad or not root_ok:
        raise SenderError("anchor-set does not verify against local bytes (root_ok=%s, bad=%d)"
                          % (root_ok, len(bad)))
    root_hex = str(st.get("root", ""))
    if len(root_hex) != 64:
        raise SenderError("anchor-set root must be 32-byte hex")
    try:
        bytes.fromhex(root_hex)
    except ValueError:
        raise SenderError("anchor-set root is not hex")
    return st, rows, expect_root


def build_payload(st):
    root_hex = st["root"]
    data = "0x" + root_hex
    return data


# ---------------------------------------------------------------- RPC

def _hex_int(v, field):
    if not isinstance(v, str) or not v.startswith("0x"):
        raise RpcError("RPC returned non-hex %s: %r" % (field, v))
    try:
        return int(v, 16)
    except ValueError:
        raise RpcError("RPC returned invalid hex %s: %r" % (field, v))


class HttpRpc:
    def __init__(self, url, timeout=20):
        self.url = url
        self.timeout = timeout
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self._id,
                           "method": method, "params": params or []}).encode("utf-8")
        req = urllib.request.Request(self.url, data=body,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                obj = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
            raise RpcError("RPC %s failed: %s" % (method, exc))
        if not isinstance(obj, dict):
            raise RpcError("RPC %s returned non-object" % method)
        if obj.get("error"):
            err = obj["error"]
            raise RpcError("RPC %s error: %s" % (method, err.get("message", err)))
        if "result" not in obj:
            raise RpcError("RPC %s missing result" % method)
        return obj["result"]


def build_plan(rpc, *, chain_id_expected, from_addr, to_addr, data_hex, item, gap, actor,
               gas_limit_override=None, priority_fee_override=None, max_fee_override=None):
    from_addr = normalize_address(from_addr, "from")
    to_addr = normalize_address(to_addr, "to")
    chain_id = _hex_int(rpc.call("eth_chainId"), "chainId")
    if chain_id != chain_id_expected:
        raise SenderError("RPC chain id %d != expected %d" % (chain_id, chain_id_expected))
    nonce = _hex_int(rpc.call("eth_getTransactionCount", [from_addr, "pending"]), "nonce")
    block = rpc.call("eth_getBlockByNumber", ["latest", False])
    if not isinstance(block, dict) or not block.get("baseFeePerGas"):
        raise RpcError("latest block has no baseFeePerGas; EIP-1559 requires a London+ chain")
    base_fee = _hex_int(block["baseFeePerGas"], "baseFeePerGas")
    if priority_fee_override is not None:
        priority = priority_fee_override
    else:
        try:
            priority = _hex_int(rpc.call("eth_maxPriorityFeePerGas"), "maxPriorityFeePerGas")
        except RpcError:
            priority = max(1, base_fee // 10)
    if max_fee_override is not None:
        max_fee = max_fee_override
    else:
        max_fee = 2 * base_fee + priority
    if priority > max_fee:
        raise SenderError("priority fee exceeds max fee")
    if gas_limit_override is not None:
        gas_limit = gas_limit_override
    else:
        est = _hex_int(rpc.call("eth_estimateGas", [{
            "from": from_addr, "to": to_addr, "value": "0x0", "data": data_hex,
        }]), "gas")
        payload = bytes.fromhex(data_hex[2:])
        intrinsic = 21000 + sum(4 if b == 0 else 16 for b in payload)
        est = max(est, intrinsic)
        gas_limit = est + max(1000, est // 5)
    return {
        "schema": PLAN_SCHEMA,
        "item_id": item["id"],
        "actor": actor,
        "network_chain_id": chain_id,
        "from": from_addr,
        "to": to_addr,
        "value": 0,
        "data": data_hex,
        "nonce": nonce,
        "max_priority_fee_per_gas": priority,
        "max_fee_per_gas": max_fee,
        "gas_limit": gas_limit,
        "gas_estimate": None if gas_limit_override is not None else gas_limit,
        "timelock_hours_elapsed": round(gap, 3),
        "queued_ts": item["queued_ts"],
        "memo": item.get("memo", ""),
    }


def poll_receipt(rpc, tx_hash, timeout_s, poll_s=1.0, sleep=time.sleep):
    deadline = time.monotonic() + timeout_s
    last = None
    while time.monotonic() <= deadline:
        last = rpc.call("eth_getTransactionReceipt", [tx_hash])
        if last is not None:
            return last
        sleep(poll_s)
    raise SenderError("no receipt for %s within %.0fs" % (tx_hash, timeout_s))


def _canonical_hex(v):
    if isinstance(v, str):
        return v.lower()
    raise SenderError("expected hex string, got %r" % (v,))


def verify_readback(tx, receipt, *, tx_hash, from_addr, to_addr, data_hex, chain_id):
    if not isinstance(tx, dict) or not isinstance(receipt, dict):
        raise SenderError("readback failed: missing transaction or receipt")
    errors = []
    if _canonical_hex(tx.get("hash", "")) != tx_hash.lower():
        errors.append("tx hash mismatch")
    if (tx.get("from") or "").lower() != from_addr.lower():
        errors.append("from mismatch")
    if (tx.get("to") or "").lower() != to_addr.lower():
        errors.append("to mismatch")
    if _hex_int(tx.get("value", "0x0"), "value") != 0:
        errors.append("value mismatch")
    if (tx.get("input") or "").lower() != data_hex.lower():
        errors.append("calldata mismatch")
    if "chainId" in tx and _hex_int(tx["chainId"], "chainId") != chain_id:
        errors.append("chainId mismatch")
    status = _hex_int(receipt.get("status", "0x0"), "status")
    if status != 1:
        errors.append("receipt status %d != 1" % status)
    if _canonical_hex(receipt.get("transactionHash", "")) != tx_hash.lower():
        errors.append("receipt tx hash mismatch")
    if receipt.get("blockNumber") is None:
        errors.append("receipt has no blockNumber")
    if errors:
        raise SenderError("readback failed: " + "; ".join(errors))
    return {
        "block_number": _hex_int(receipt["blockNumber"], "blockNumber"),
        "block_hash": receipt.get("blockHash"),
        "gas_used": _hex_int(receipt["gasUsed"], "gasUsed") if receipt.get("gasUsed") else None,
        "effective_gas_price": (_hex_int(receipt["effectiveGasPrice"], "effectiveGasPrice")
                                if receipt.get("effectiveGasPrice") else None),
    }


def load_anchors(path):
    if not os.path.exists(path):
        return {"schema": ANCHORS_SCHEMA, "batches": []}
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as exc:
        raise SenderError("cannot read anchors record %s: %s" % (path, exc))
    if doc.get("schema") != ANCHORS_SCHEMA or not isinstance(doc.get("batches"), list):
        raise SenderError("anchors record must use schema %s" % ANCHORS_SCHEMA)
    return doc


def save_anchors(path, doc):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, indent=2, sort_keys=True)
        f.write("\n")


def record_anchor_batch(path, record):
    doc = load_anchors(path)
    for b in doc["batches"]:
        if b.get("tx_hash", "").lower() == record["tx_hash"].lower():
            raise SenderError("tx %s already recorded in %s" % (record["tx_hash"], path))
        if b.get("item_id") == record["item_id"] and b.get("batch") == record["batch"]:
            raise SenderError("item %s / batch %s already recorded" % (record["item_id"], record["batch"]))
    doc["batches"].append(record)
    doc["batches"].sort(key=lambda b: (b.get("block_number", 0), b.get("tx_hash", "")))
    save_anchors(path, doc)
    return doc


def record_queue_broadcast(store_dir, item_id, *, actor, now, tx_hash, chain_id,
                           block_number, root, batch, gap):
    st = anchor.load(store_dir)
    it = st["items"].get(item_id)
    if not it:
        raise SenderError("unknown item %s" % item_id)
    if it["state"] != "queued":
        raise SenderError("refuse to mark %s broadcast from state %s" % (item_id, it["state"]))
    if any(e["action"] == "broadcast" and e["item"] == item_id for e in st["events"]):
        raise SenderError("broadcast event already exists for %s" % item_id)
    ts = now or anchor.now_iso()
    it["state"] = "broadcast"
    it["broadcast_ts"] = ts
    it["tx_hash"] = tx_hash
    anchor.append(st, actor, "broadcast", item_id, {
        "timelock_hours_elapsed": round(gap, 2),
        "tx_hash": tx_hash,
        "chain_id": chain_id,
        "block_number": block_number,
        "anchor_root": root,
        "batch": batch,
    }, ts=ts)
    anchor.save(store_dir, st)
    return st


def execute_broadcast(store_dir, item_id, *, actor, root, anchor_set_path, anchors_path,
                      chain_id, network, rpc, priv, from_addr=None, now=None,
                      timeout_s=180, poll_s=1.0, gas_limit_override=None,
                      priority_fee_override=None, max_fee_override=None, sleep=time.sleep):
    st, it, rows, gap = gate_check(store_dir, item_id, now, actor)
    aset, _, _ = load_and_verify_anchor_set(root, anchor_set_path)
    data_hex = build_payload(aset)
    signer = address_from_private_key(priv)
    if from_addr is not None and normalize_address(from_addr, "from") != signer:
        raise SenderError("--from does not match the key's address")
    plan = build_plan(
        rpc, chain_id_expected=chain_id, from_addr=signer, to_addr=it["to"],
        data_hex=data_hex, item=it, gap=gap, actor=actor,
        gas_limit_override=gas_limit_override,
        priority_fee_override=priority_fee_override,
        max_fee_override=max_fee_override,
    )
    # Re-ask the gate immediately before signing so an intervening cancel or
    # stale heartbeat cannot slip through while RPC calls were in flight.
    gate_check(store_dir, item_id, now, actor)
    tx_obj = {
        "chain_id": plan["network_chain_id"],
        "nonce": plan["nonce"],
        "max_priority_fee_per_gas": plan["max_priority_fee_per_gas"],
        "max_fee_per_gas": plan["max_fee_per_gas"],
        "gas_limit": plan["gas_limit"],
        "to": plan["to"],
        "value": plan["value"],
        "data": plan["data"],
    }
    raw = sign_eip1559_tx(tx_obj, priv)
    verify_signed_tx(raw, signer)
    local_hash = "0x" + keccak256(raw).hex()
    send_error = None
    try:
        rpc_hash = rpc.call("eth_sendRawTransaction", ["0x" + raw.hex()])
    except RpcError as exc:
        send_error = exc
        rpc_hash = None
    if send_error is not None:
        # Unknown outcome: only proceed if the node already sees the transaction.
        seen = rpc.call("eth_getTransactionByHash", [local_hash])
        if seen is None:
            raise SenderError("broadcast outcome unknown; node does not see %s: %s"
                              % (local_hash, send_error))
        rpc_hash = local_hash
    if _canonical_hex(rpc_hash) != local_hash:
        raise SenderError("node returned tx hash %s, local %s" % (rpc_hash, local_hash))
    receipt = poll_receipt(rpc, local_hash, timeout_s, poll_s, sleep=sleep)
    tx_read = rpc.call("eth_getTransactionByHash", [local_hash])
    readback = verify_readback(
        tx_read, receipt, tx_hash=local_hash, from_addr=signer,
        to_addr=it["to"], data_hex=data_hex, chain_id=plan["network_chain_id"],
    )
    recorded_at = anchor.now_iso(None)
    record = {
        "schema": "anchor-batch-record/v1",
        "batch": aset["batch"],
        "root": aset["root"],
        "anchor_set_entries": len(aset.get("entries", [])),
        "item_id": item_id,
        "network": network,
        "chain_id": plan["network_chain_id"],
        "tx_hash": local_hash,
        "tx_type": "eip-1559",
        "signature_scheme": "secp256k1",
        "from": signer,
        "to": plan["to"],
        "value_wei": 0,
        "data": data_hex,
        "block_number": readback["block_number"],
        "block_hash": readback["block_hash"],
        "gas_used": readback["gas_used"],
        "effective_gas_price": readback["effective_gas_price"],
        "status": "success",
        "timelock_hours_elapsed": round(gap, 2),
        "actor": actor,
        "recorded_at": recorded_at,
    }
    # Only after readback succeeds do we mutate anchors.json and the queue.
    record_anchor_batch(anchors_path, record)
    record_queue_broadcast(
        store_dir, item_id, actor=actor, now=anchor.now_iso(now),
        tx_hash=local_hash, chain_id=plan["network_chain_id"],
        block_number=readback["block_number"], root=aset["root"],
        batch=aset["batch"], gap=gap,
    )
    return {
        "plan": plan,
        "tx_hash": local_hash,
        "record": record,
        "raw_tx_bytes": len(raw),
        "gate": [{"code": c, "verdict": v, "note": n} for c, v, n in rows],
    }


# ---------------------------------------------------------------- commands

def cmd_check(a):
    st = anchor.load(a.dir)
    rows = anchor.check(st, a.now)
    return anchor.verdict(rows, st)


def cmd_dry_run(a):
    st, it, rows, gap = gate_check(a.dir, a.id, a.now, a.actor)
    aset, _, _ = load_and_verify_anchor_set(a.root, a.anchor_set)
    data_hex = build_payload(aset)
    if a.key_file:
        priv = load_private_key(a.key_file)
        from_addr = address_from_private_key(priv)
        if a.from_addr and normalize_address(a.from_addr, "from") != from_addr:
            raise SenderError("--from does not match the key's address")
    else:
        priv = None
        if not a.from_addr:
            raise SenderError("dry-run needs --from (or --key-file to derive it)")
        from_addr = normalize_address(a.from_addr, "from")
    base = {
        "schema": PLAN_SCHEMA,
        "network": a.network,
        "chain_id": NETWORKS[a.network]["chain_id"],
        "item_id": a.id,
        "actor": a.actor,
        "from": from_addr,
        "to": it["to"],
        "value": 0,
        "data": data_hex,
        "anchor_set": {"batch": aset["batch"], "root": aset["root"],
                       "entries": len(aset.get("entries", []))},
        "timelock_hours_elapsed": round(gap, 3),
        "gate": [{"code": c, "verdict": v, "note": n} for c, v, n in rows],
        "mode": "offline" if a.offline else "rpc",
        "tx_type": "eip-1559",
        "signature_scheme": "secp256k1",
    }
    if a.offline:
        base["signed"] = False
        print(json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True))
        print("RESULT: DRY-RUN OFFLINE READY (no RPC, no signing, no broadcast)")
        return 0
    rpc = HttpRpc(a.rpc or NETWORKS[a.network]["rpc"], a.timeout)
    plan = build_plan(
        rpc, chain_id_expected=NETWORKS[a.network]["chain_id"],
        from_addr=from_addr, to_addr=it["to"], data_hex=data_hex,
        item=it, gap=gap, actor=a.actor,
        gas_limit_override=a.gas_limit,
        priority_fee_override=a.priority_fee,
        max_fee_override=a.max_fee,
    )
    base.update({k: plan[k] for k in (
        "nonce", "max_priority_fee_per_gas", "max_fee_per_gas", "gas_limit")})
    if priv is not None:
        tx_obj = {
            "chain_id": base["chain_id"], "nonce": base["nonce"],
            "max_priority_fee_per_gas": base["max_priority_fee_per_gas"],
            "max_fee_per_gas": base["max_fee_per_gas"],
            "gas_limit": base["gas_limit"], "to": base["to"],
            "value": 0, "data": data_hex,
        }
        raw = sign_eip1559_tx(tx_obj, priv)
        verify_signed_tx(raw, from_addr)
        base["signed"] = True
        base["signed_tx_sha256"] = keccak256(raw).hex()
        base["tx_hash_preview"] = "0x" + keccak256(raw).hex()
        if a.raw_out:
            os.makedirs(os.path.dirname(os.path.abspath(a.raw_out)), exist_ok=True)
            with open(a.raw_out, "wb") as f:
                f.write(raw)
            try:
                os.chmod(a.raw_out, 0o600)
            except OSError:
                pass
            base["raw_out"] = os.path.abspath(a.raw_out)
    else:
        base["signed"] = False
    print(json.dumps(base, ensure_ascii=False, indent=2, sort_keys=True))
    print("RESULT: DRY-RUN READY (no broadcast)")
    return 0


def cmd_broadcast(a):
    if not a.key_file:
        raise SenderError("--key-file is required for broadcast")
    priv = load_private_key(a.key_file)
    rpc = HttpRpc(a.rpc or NETWORKS[a.network]["rpc"], a.timeout)
    out = execute_broadcast(
        a.dir, a.id, actor=a.actor, root=a.root,
        anchor_set_path=a.anchor_set, anchors_path=a.out,
        chain_id=NETWORKS[a.network]["chain_id"], network=a.network,
        rpc=rpc, priv=priv, from_addr=a.from_addr, now=a.now,
        timeout_s=a.timeout, poll_s=a.poll, gas_limit_override=a.gas_limit,
        priority_fee_override=a.priority_fee, max_fee_override=a.max_fee,
    )
    print(json.dumps({"tx_hash": out["tx_hash"], "record": out["record"],
                      "gate": out["gate"]}, ensure_ascii=False, indent=2, sort_keys=True))
    print("RESULT: BROADCAST CONFIRMED + READBACK MATCHED")
    return 0


# ---------------------------------------------------------------- selftest

def _selftest_legacy_eip155():
    """Official EIP-155 example: private key 0x4646...46 on chain id 1."""
    priv = parse_private_key("0x" + "46" * 32)
    nonce, gas_price, gas_limit = 9, 20_000_000_000, 21000
    to = bytes.fromhex("3535353535353535353535353535353535353535")
    value = 10 ** 18
    chain_id = 1
    unsigned = [nonce, gas_price, gas_limit, to, value, b"", chain_id, 0, 0]
    digest = keccak256(rlp_encode(unsigned))
    y_parity, r, s = sign_digest(priv, digest)
    v = y_parity + 35 + 2 * chain_id
    raw = rlp_encode([nonce, gas_price, gas_limit, to, value, b"", v, r, s])
    got = "0x" + raw.hex()
    expected = ("0xf86c098504a817c800825208943535353535353535353535353535353535353535"
                "880de0b6b3a76400008025a028ef61340bd939bc2195fe537567866003e1a15d3c71"
                "ff63e1590620aa636276a067cbe9d8997f761aecb703304b3800ccf555c9f3dc64214"
                "b297fb1966a3b6d83")
    if got != expected:
        raise AssertionError("EIP-155 vector mismatch:\n got=%s\n exp=%s" % (got, expected))
    if address_from_private_key(priv) != "0x9d8a62f656a8d1615c1294fd71e9cfb3e4855a4f":
        raise AssertionError("address derivation mismatch")
    return True


def _fixture_queue(td, *, valid=True):
    qdir = os.path.join(td, ".anchor")
    os.makedirs(qdir, exist_ok=True)
    st = {
        "schema": anchor.SCHEMA,
        "policy": dict(anchor.DEFAULT_POLICY),
        "last_heartbeat": "2026-12-28T00:00:00+00:00",
        "items": {
            "a1": {
                "id": "a1", "to": "0x000000000000000000000000000000000000dEaD",
                "amount_usd": 0.01, "memo": "selftest anchor",
                "state": "queued", "queued_ts": "2026-12-26T00:00:00+00:00",
                "queued_by": "cold-1",
            }
        },
        "events": [],
    }
    anchor.append(st, "cold-1", "init", None, {"policy": st["policy"]},
                  ts="2026-12-26T00:00:00+00:00")
    anchor.append(st, "cold-1", "queue", "a1",
                  {"to": st["items"]["a1"]["to"], "amount_usd": 0.01, "memo": "selftest anchor"},
                  ts="2026-12-26T00:00:00+00:00")
    if not valid:
        st["items"]["a1"]["state"] = "cancelled"
        anchor.append(st, "cancel-paper-1", "cancel", "a1", {"reason": "selftest"},
                      ts="2026-12-26T01:00:00+00:00")
    anchor.save(qdir, st)
    return qdir


class _MockRpc:
    def __init__(self, tx_hash, tx, receipt, chain_id=11155111):
        self.tx_hash = tx_hash
        self.tx = tx
        self.receipt = receipt
        self.chain_id = chain_id
        self.calls = []
        self.sent = None

    def call(self, method, params=None):
        self.calls.append(method)
        if method == "eth_chainId":
            return hex(self.chain_id)
        if method == "eth_getTransactionCount":
            return "0x0"
        if method == "eth_getBlockByNumber":
            return {"baseFeePerGas": hex(1_000_000_000)}
        if method == "eth_maxPriorityFeePerGas":
            return hex(100_000_000)
        if method == "eth_estimateGas":
            return hex(21512)
        if method == "eth_sendRawTransaction":
            self.sent = params[0]
            return self.tx_hash
        if method == "eth_getTransactionReceipt":
            return self.receipt
        if method == "eth_getTransactionByHash":
            return self.tx
        raise AssertionError("unexpected RPC method %s" % method)


def selftest():
    cases = []

    def check(name, cond):
        cases.append((name, bool(cond)))

    # 1. Keccak vectors.
    check("keccak256('') vector",
          keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    check("keccak256('abc') vector",
          keccak256(b"abc").hex() == "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45")

    # 2. secp256k1 / EIP-155 vector / address derivation.
    try:
        check("EIP-155 signing vector + address", _selftest_legacy_eip155())
    except Exception as exc:
        print("  EIP-155 vector error:", exc)
        check("EIP-155 signing vector + address", False)

    # 3. EIP-1559 sign/decode/recover.
    priv = parse_private_key("0x" + "11" * 32)
    addr = address_from_private_key(priv)
    tx_obj = {
        "chain_id": 11155111, "nonce": 3,
        "max_priority_fee_per_gas": 100_000_000,
        "max_fee_per_gas": 2_100_000_000, "gas_limit": 25814,
        "to": "0x000000000000000000000000000000000000dead",
        "value": 0, "data": "0x" + "ab" * 32,
    }
    raw = sign_eip1559_tx(tx_obj, priv)
    dec = decode_eip1559_tx(raw)
    _, signer = verify_signed_tx(raw, addr)
    check("EIP-1559 sign + decode + recover", signer == addr and dec["nonce"] == 3
          and dec["data"] == tx_obj["data"] and dec["s"] <= N // 2)
    check("EIP-1559 deterministic signature", sign_eip1559_tx(tx_obj, priv) == raw)

    import tempfile
    with tempfile.TemporaryDirectory() as td:
        # 4. anchor-set fixture.
        os.makedirs(os.path.join(td, "docs"), exist_ok=True)
        with open(os.path.join(td, "docs", "a.txt"), "wb") as f:
            f.write(b"anchor selftest\n")
        aset = anchor_set.build_set(td, "b01", ["docs/a.txt"], "2026-12-26", "selftest")
        set_path = os.path.join(td, "anchor-set.json")
        anchor_set.write_set(set_path, aset)
        data_hex = build_payload(aset)

        # 5. gate pass / refusals.
        qdir = _fixture_queue(td)
        now_ok = "2026-12-28T01:00:00+00:00"
        st, it, rows, gap = gate_check(qdir, "a1", now_ok, "cold-1")
        check("gate clear after 48h", all(r[1] != "FAIL" for r in rows) and gap >= 48)
        refused_early = False
        try:
            gate_check(qdir, "a1", "2026-12-26T12:00:00+00:00", "cold-1")
        except SenderError:
            refused_early = True
        check("gate refuses before timelock", refused_early)
        refused_cancel = False
        qbad = _fixture_queue(os.path.join(td, "bad"), valid=False)
        try:
            gate_check(qbad, "a1", now_ok, "cold-1")
        except SenderError:
            refused_cancel = True
        check("gate refuses cancelled item", refused_cancel)
        refused_heartbeat = False
        qhb = _fixture_queue(os.path.join(td, "hb"))
        try:
            gate_check(qhb, "a1", "2026-12-30T01:00:00+00:00", "cold-1")
        except SenderError:
            refused_heartbeat = True
        check("gate refuses stale heartbeat", refused_heartbeat)

        # 6. anchor-set tamper refusal.
        os.remove(os.path.join(td, "docs", "a.txt"))
        bad_set = False
        try:
            load_and_verify_anchor_set(td, set_path)
        except SenderError:
            bad_set = True
        check("anchor-set refuses missing entry", bad_set)
        with open(os.path.join(td, "docs", "a.txt"), "wb") as f:
            f.write(b"anchor selftest\n")

        # 7. mock broadcast + readback + anchors.json + queue broadcast.
        tx_obj = {
            "chain_id": 11155111, "nonce": 0,
            "max_priority_fee_per_gas": 100_000_000,
            "max_fee_per_gas": 2_100_000_000, "gas_limit": 25814,
            "to": "0x000000000000000000000000000000000000dead",
            "value": 0, "data": data_hex,
        }
        raw = sign_eip1559_tx(tx_obj, priv)
        tx_hash = "0x" + keccak256(raw).hex()
        tx_view = {
            "hash": tx_hash, "from": addr, "to": tx_obj["to"], "value": "0x0",
            "input": data_hex, "chainId": hex(11155111),
        }
        receipt = {
            "transactionHash": tx_hash, "status": "0x1", "blockNumber": "0x1234",
            "blockHash": "0x" + "22" * 32, "gasUsed": "0x5208",
            "effectiveGasPrice": hex(1_000_000_000),
        }
        rpc = _MockRpc(tx_hash, tx_view, receipt)
        anchors_path = os.path.join(td, "anchors.json")
        out = execute_broadcast(
            qdir, "a1", actor="cold-1", root=td, anchor_set_path=set_path,
            anchors_path=anchors_path, chain_id=11155111, network="sepolia",
            rpc=rpc, priv=priv, now=now_ok, timeout_s=1, poll_s=0.01,
            sleep=lambda _: None,
        )
        rec = load_anchors(anchors_path)
        qafter = anchor.load(qdir)
        check("mock broadcast records anchors.json", rec["batches"][0]["tx_hash"] == tx_hash)
        check("mock broadcast marks queue + event",
              qafter["items"]["a1"]["state"] == "broadcast"
              and any(e["action"] == "broadcast" and e["detail"].get("tx_hash") == tx_hash
                      for e in qafter["events"]))
        check("mock broadcast readback gate rows all PASS",
              all(r["verdict"] != "FAIL" for r in out["gate"]))
        # second broadcast of the same item must be refused
        refused_twice = False
        try:
            execute_broadcast(
                qdir, "a1", actor="cold-1", root=td, anchor_set_path=set_path,
                anchors_path=anchors_path, chain_id=11155111, network="sepolia",
                rpc=rpc, priv=priv, now=now_ok, timeout_s=1, poll_s=0.01,
                sleep=lambda _: None,
            )
        except SenderError:
            refused_twice = True
        check("broadcast refuses already-broadcast item", refused_twice)

        # 8. readback mismatch must not mutate queue/anchors.
        q2 = _fixture_queue(os.path.join(td, "mismatch"))
        bad_tx_view = dict(tx_view, input="0x" + "ff" * 32)
        rpc_bad = _MockRpc(tx_hash, bad_tx_view, receipt)
        anchors_bad = os.path.join(td, "anchors-bad.json")
        refused_readback = False
        try:
            execute_broadcast(
                q2, "a1", actor="cold-1", root=td, anchor_set_path=set_path,
                anchors_path=anchors_bad, chain_id=11155111, network="sepolia",
                rpc=rpc_bad, priv=priv, now=now_ok, timeout_s=1, poll_s=0.01,
                sleep=lambda _: None,
            )
        except SenderError as exc:
            refused_readback = "calldata mismatch" in str(exc)
        check("readback mismatch refused + no mutation",
              refused_readback and anchor.load(q2)["items"]["a1"]["state"] == "queued"
              and not os.path.exists(anchors_bad))

    # 9. address validator refuses placeholder.
    refused_addr = False
    try:
        normalize_address("0xabc")
    except SenderError:
        refused_addr = True
    check("invalid address refused", refused_addr)

    bad = [name for name, good in cases if not good]
    for name, good in cases:
        print("  %s %s" % ("PASS" if good else "FAIL", name))
    print("ANCHOR-SENDER-SELFTEST %s %d/%d" %
          ("OK" if not bad else "FAIL", len(cases) - len(bad), len(cases)))
    return 0 if not bad else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip(),
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", default=".anchor")
    ap.add_argument("--actor", default="cold-1")
    ap.add_argument("--now", default=None, help="override clock, ISO 8601")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check")
    p.set_defaults(fn=cmd_check)

    common_dry = sub.add_parser("dry-run")
    common_dry.add_argument("--id", required=True)
    common_dry.add_argument("--network", choices=sorted(NETWORKS), default="sepolia")
    common_dry.add_argument("--rpc", default=None)
    common_dry.add_argument("--from", dest="from_addr", default=None)
    common_dry.add_argument("--key-file", default=None)
    common_dry.add_argument("--root", default=".")
    common_dry.add_argument("--anchor-set", default=os.path.join("data", "anchor-set.json"))
    common_dry.add_argument("--offline", action="store_true")
    common_dry.add_argument("--raw-out", default=None)
    common_dry.add_argument("--timeout", type=int, default=20)
    common_dry.add_argument("--gas-limit", type=int, default=None)
    common_dry.add_argument("--priority-fee", type=int, default=None)
    common_dry.add_argument("--max-fee", type=int, default=None)
    common_dry.set_defaults(fn=cmd_dry_run)

    pb = sub.add_parser("broadcast")
    pb.add_argument("--id", required=True)
    pb.add_argument("--network", choices=sorted(NETWORKS), default="sepolia")
    pb.add_argument("--rpc", default=None)
    pb.add_argument("--from", dest="from_addr", default=None)
    pb.add_argument("--key-file", required=True)
    pb.add_argument("--root", default=".")
    pb.add_argument("--anchor-set", default=os.path.join("data", "anchor-set.json"))
    pb.add_argument("--out", default=DEFAULT_ANCHORS)
    pb.add_argument("--timeout", type=int, default=180)
    pb.add_argument("--poll", type=float, default=1.0)
    pb.add_argument("--gas-limit", type=int, default=None)
    pb.add_argument("--priority-fee", type=int, default=None)
    pb.add_argument("--max-fee", type=int, default=None)
    pb.set_defaults(fn=cmd_broadcast)

    ps = sub.add_parser("selftest")
    ps.set_defaults(fn=lambda _a: selftest())

    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except SenderError as exc:
        print("REFUSED: %s" % exc)
        return 2


if __name__ == "__main__":
    sys.exit(main())
