---
id: OH-406
title: The ticket guard refuses a holder whose claim is under a name it does not read
status: in-progress
priority: P3
owner: batch-oh-405-worktree
created: '2026-12-24'
touches:
- tools/ticket_guard.py
- tests/rules/test_ticket_hooks.py
- docs/tickets/README.md
---

What OH-403 left. Both cases fail closed: the holder's own write is refused, and no other write gets through.

1. `tools/tickets.py` `session_id()` reads `CLAUDE_SESSION_ID` second, but `tools/ticket_guard.py` asks under the hook payload's `session_id` before it. A claim made with `CLAUDE_SESSION_ID` set, in the hook's environment too, is refused. OH-403's reviewer reproduced this by running the guard on stdin.
2. `OH_SESSION_ID` set inside one shell command, as several handoff docs show with `export`, locks the ticket under that name. A hook gets Claude Code's own environment, so the guard never sees it. `docs/tickets/README.md` lists the variable and does not say this.

Done when a test holds the first case, and the README or the guard's refusal message tells a session where `OH_SESSION_ID` has to be set for the guard to see it.
