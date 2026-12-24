---
id: OH-412
title: The guard and tickets.py each write out the session id order
status: in-progress
priority: P3
owner: batch-oh-407
created: '2026-12-24'
touches:
- tools/tickets.py
- tools/ticket_guard.py
- tests/rules/test_ticket_hooks.py
---

tools/tickets.py session_id() reads OH_SESSION_ID, CLAUDE_SESSION_ID, CLAUDE_CODE_SESSION_ID, then the parent pid. tools/ticket_guard.py decide() writes the first two out again and puts the hook payload's session_id where the third stands. OH-403 and OH-406 were both the two copies drifting apart, each refusing the holder's own write. One definition, for example a fallback argument to session_id(), would keep them together. No behaviour change; tests/rules/test_ticket_hooks.py holds the order today. Found in OH-406's review.
