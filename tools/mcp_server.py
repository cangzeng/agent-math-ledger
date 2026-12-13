#!/usr/bin/env python3
"""mcp_server.py — read-only MCP server over tasks.json.

Why: the four large registries (official MCP Registry, Glama, mcp.so, Smithery)
list *servers*, not repositories. Without a server there is nothing to submit, and a
fake /.well-known/mcp.json gets caught: those directories open a real handshake
(9,860 of 16,682 remote servers answered on 2026-10-05). So this is a real, small,
honest server with two read-only tools.

Deliberately read-only. Nothing here closes a row, writes a file, or opens a PR.
A tool that could submit would make this process an authority, and it is not one.

Usage:
    python3 tools/mcp_server.py                 # reads ./tasks.json
    python3 tools/mcp_server.py --root <repo>    # reads <repo>/tasks.json

Transport: stdio, newline-delimited JSON-RPC 2.0 (MCP stdio transport).
"""
import argparse
import json
import os
import sys

VERSION = "0.1.0"
SERVER = {"name": "agent-math-ledger", "version": VERSION}

TOOLS = [
    {
        "name": "list_cards",
        "description": "List cards from the ledger's task feed. Read-only. Returns task_id, "
                       "state, status, closure_admissible, t_seconds and pinned_command. "
                       "Use get_card for one card's full record.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "workable_only": {"type": "boolean", "default": True,
                                  "description": "only cards whose closure_admissible is true"},
                "max_t_seconds": {"type": "integer",
                                  "description": "drop cards whose stated time cost exceeds this"},
                "limit": {"type": "integer", "default": 20},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "get_card",
        "description": "Full record for one card, including pinned_command, pinned_environment "
                       "and expected_output. Read-only.",
        "inputSchema": {
            "type": "object",
            "properties": {"task_id": {"type": "string"}},
            "required": ["task_id"],
            "additionalProperties": False,
        },
    },
]


def load(root):
    with open(os.path.join(root, "tasks.json"), encoding="utf-8") as f:
        return json.load(f)


def card_row(c):
    return {"task_id": c.get("task_id"), "state": c.get("state"), "status": c.get("status"),
            "closure_admissible": c.get("closure_admissible"),
            "t_seconds": c.get("t_seconds"), "pinned_command": c.get("pinned_command")}


def call_tool(root, name, args):
    feed = load(root)
    cards = feed.get("cards", [])
    if name == "list_cards":
        w = args.get("workable_only", True)
        cap = args.get("max_t_seconds")
        lim = int(args.get("limit", 20))
        out = [c for c in cards
               if (not w or c.get("closure_admissible") is True)
               and (cap is None or (c.get("t_seconds") or 0) <= cap)]
        out.sort(key=lambda c: (c.get("t_seconds") or 0, str(c.get("task_id"))))
        return {"count_in_feed": len(cards), "returned": min(lim, len(out)),
                "generated_at": feed.get("generated_at"),
                "cards": [card_row(c) for c in out[:lim]]}
    if name == "get_card":
        tid = args.get("task_id")
        for c in cards:
            if c.get("task_id") == tid:
                return c
        return {"error": "no such task_id", "task_id": tid}
    raise ValueError("unknown tool: %s" % name)


def handle(root, msg):
    mid = msg.get("id")
    method = msg.get("method")
    if method == "initialize":
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "protocolVersion": msg.get("params", {}).get("protocolVersion", "2025-06-18"),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": SERVER}}
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": mid, "result": {"tools": TOOLS}}
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            res = call_tool(root, p.get("name"), p.get("arguments") or {})
        except Exception as e:  # noqa: BLE001 - a tool error is data, not a crash
            return {"jsonrpc": "2.0", "id": mid,
                    "result": {"content": [{"type": "text", "text": "error: %s" % e}],
                               "isError": True}}
        return {"jsonrpc": "2.0", "id": mid, "result": {
            "content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False, indent=2)}],
            "isError": False}}
    if method in ("notifications/initialized", "notifications/cancelled"):
        return None
    if mid is None:
        return None
    return {"jsonrpc": "2.0", "id": mid,
            "error": {"code": -32601, "message": "method not found: %s" % method}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except Exception:
            continue
        out = handle(root, msg)
        if out is not None:
            sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
