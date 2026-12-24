---
id: OH-398
title: tickets.py does not read CLAUDE_CODE_SESSION_ID, so stop cannot release the
  lock start took
status: in-progress
priority: P3
owner: batch-oh-397
created: '2026-12-24'
touches:
- tools/tickets.py
- tests/rules/test_tickets.py
- docs/tickets/README.md
---

Found by the batch-oh-396 run. `session_id()` in `tools/tickets.py` reads `OH_SESSION_ID`, then `CLAUDE_SESSION_ID`, then falls back to the parent pid. Claude Code's shell exports `CLAUDE_CODE_SESSION_ID` and neither of the other two, so each command run in its own shell is a new session.

Seen on 2026-12-24: `start OH-396` printed `pid-1933052 now holds OH-396`; `stop`, run from a later shell, printed `held nothing` and left the lock. `OH_SESSION_ID=pid-1933052 python tools/tickets.py stop` released it. `tools/ticket_guard.py` takes the hook payload's `session_id` first, so by reading it, a session that names its ticket to the guard would be refused as not the holder; that was not run.

The fix is to read `CLAUDE_CODE_SESSION_ID` in `session_id()` as well, keeping `OH_SESSION_ID` first. Done when a test in `tests/rules/test_tickets.py` sets only that variable and `session_id()` returns it, which fails today.
