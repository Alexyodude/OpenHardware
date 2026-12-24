---
id: OH-403
title: ticket_guard.py ignores OH_SESSION_ID when the hook payload names a session
status: in-progress
priority: P3
owner: batch-oh-399-worktree
created: '2026-12-24'
touches:
- tools/ticket_guard.py
- tests/rules/test_ticket_hooks.py
- docs/tickets/OH-403-*
---

tools/ticket_guard.py line 83 reads the hook payload's session_id before tickets.session_id(), which puts OH_SESSION_ID first. A session that claimed a ticket under a hand-set OH_SESSION_ID holds its lock under that name, and the guard, asking under Claude Code's own id, refuses that session's writes as another holder's. Found by the reviewer of OH-398 by reading the code; not reproduced through a live hook. A test would take a ticket under one OH_SESSION_ID, hand the guard a payload with another session_id, and expect the write to the ticket's own file to be let through.

**Note 2026-12-24:** Fixed: the guard asks under OH_SESSION_ID before the payload's id. Limit: it sees the variable only when it is in Claude Code's own environment (launch env or settings). One set inside a shell command, as some handoff docs show with export, never reaches the hook, and that holder is still refused. Checked by calling the guard's decide() in tests and by the reviewer through stdin, not through a live Claude Code hook.
