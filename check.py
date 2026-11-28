#!/usr/bin/env python3
"""Check the Graft Robotics public passport log against the heads recorded here.

Downloads every entry from https://graftrobotics.ai/api/log/entries, recomputes the
hash chain, and confirms that each head in heads.jsonl is still the entry at that
position. If the log operator rewrote or removed an old entry, this fails.

  python3 check.py            # check only
  python3 check.py --append   # check, then record today's head in heads.jsonl

Exit codes: 0 consistent, 2 the log does not match its own chain or a recorded head,
3 the log could not be reached. Standard library only.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

API = "https://graftrobotics.ai/api/log"
GENESIS = "sha256:" + "0" * 64
FIELDS = ("log_index", "passport_sha256", "kid", "sequence_number", "supersedes_passport_sha256",
          "chain_root_sha256", "logged_at", "prev_entry_hash")
HEADS = Path(__file__).resolve().parent / "heads.jsonl"


def get(url: str) -> dict:
    req = urllib.request.Request(url, headers={"user-agent": "graftrobotics-log-heads/1"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def entry_hash(e: dict) -> str:
    # RFC 8785 JCS: these fields are ASCII keys with strings, integers and nulls,
    # for which sorted compact JSON with unescaped Unicode is the canonical form.
    canon = json.dumps({k: e[k] for k in FIELDS}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()


def download() -> tuple[dict, list[dict]]:
    head = get(API)
    entries: list[dict] = []
    nxt = 1
    while True:
        page = get(f"{API}/entries?from={nxt}&limit=1000")["entries"]
        entries.extend(page)
        if len(page) < 1000:
            break
        nxt = page[-1]["log_index"] + 1
    return head, entries


def check(head: dict, entries: list[dict]) -> list[str]:
    problems: list[str] = []
    prev = GENESIS
    for i, e in enumerate(entries, start=1):
        if e["log_index"] != i:
            problems.append(f"entry {i}: log_index is {e['log_index']}")
        if e["prev_entry_hash"] != prev:
            problems.append(f"entry {i}: prev_entry_hash does not match entry {i - 1}")
        if entry_hash(e) != e["entry_hash"]:
            problems.append(f"entry {i}: entry_hash does not match its contents")
        prev = e["entry_hash"]
    if head.get("size") != len(entries):
        problems.append(f"head says {head.get('size')} entries, download has {len(entries)}")
    elif entries and head["head"]["entry_hash"] != entries[-1]["entry_hash"]:
        problems.append("head entry_hash does not match the last entry")
    by_index = {e["log_index"]: e["entry_hash"] for e in entries}
    if HEADS.exists():
        for n, line in enumerate(HEADS.read_text(encoding="utf-8").splitlines(), start=1):
            rec = json.loads(line)
            if rec.get("mismatch") or not rec.get("size"):
                continue
            got = by_index.get(rec["size"])
            if got != rec["head_entry_hash"]:
                problems.append(f"heads.jsonl line {n} ({rec['checked_at']}): entry {rec['size']} was "
                                f"{rec['head_entry_hash']}, log now has {got}")
    return problems


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--append", action="store_true", help="record today's head in heads.jsonl")
    args = ap.parse_args()
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    try:
        head, entries = download()
    except OSError as exc:
        print(f"could not reach the log: {exc}", file=sys.stderr)
        return 3
    problems = check(head, entries)
    if problems:
        for p in problems:
            print("MISMATCH: " + p, file=sys.stderr)
        if args.append:
            with HEADS.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"checked_at": now, "mismatch": True, "problems": problems}) + "\n")
        return 2
    h = head.get("head") or {}
    rec = {"checked_at": now, "size": len(entries), "head_entry_hash": h.get("entry_hash"), "head_logged_at": h.get("logged_at")}
    print(f"consistent: {len(entries)} entries, head {rec['head_entry_hash']}")
    if args.append:
        with HEADS.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
