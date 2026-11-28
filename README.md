# Graft Robotics passport log: daily heads

[Graft Robotics](https://graftrobotics.ai) keeps a public log of cell passport hashes at
`https://graftrobotics.ai/api/log`. Each entry includes the hash of the entry before it, so
changing or removing any old entry changes every hash after it.

We run that log, so on our own we could rewrite it. This repository is the outside record.
Once a day a job records the log's size and latest entry hash in `heads.jsonl` and commits
it here. If the log is later rewritten, an old line here will no longer match, and anyone
can see it.

## Check it yourself

You need Python 3.9 or later and nothing else.

```bash
git clone https://github.com/craigm26/graftrobotics-log-heads
cd graftrobotics-log-heads
python3 check.py
```

`check.py` downloads every log entry, recomputes the chain from the first entry, and
confirms that each head recorded in `heads.jsonl` is still the entry at that position.
It prints `consistent` or a `MISMATCH` line for each problem, and exits 0, 2 (mismatch)
or 3 (log unreachable).

Each entry's hash is SHA-256 over the RFC 8785 canonical JSON of `log_index`,
`passport_sha256`, `kid`, `sequence_number`, `supersedes_passport_sha256`,
`chain_root_sha256`, `logged_at` and `prev_entry_hash`. The first entry's
`prev_entry_hash` is `sha256:` followed by 64 zeros.

## heads.jsonl

One JSON object per line:

| field | meaning |
| --- | --- |
| `checked_at` | when the job ran (UTC) |
| `size` | number of entries in the log |
| `head_entry_hash` | hash of the last entry |
| `head_logged_at` | when that entry was logged |

If a check ever fails, the job writes a line with `"mismatch": true` and the problems it found,
and commits that too. Lines are never edited or removed; the git history here shows if one was.

## What this does not prove

It shows that the log has not been rewritten since each day's line was committed. It does not
say anything about a passport's contents or whether a robot cell is safe. The log holds only
passport hashes, key ids, revision links and times. Graft Robotics software is not an emergency
stop and carries no PL or SIL rating.

The more copies of this repository exist, the harder it is to rewrite quietly. Fork it or run
`check.py --append` on your own schedule if you rely on the log.

`check.py` is Apache-2.0. The data in `heads.jsonl` is public domain (CC0).

Questions: support@graftrobotics.ai
