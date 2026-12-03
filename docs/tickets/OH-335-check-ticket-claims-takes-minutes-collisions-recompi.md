---
id: OH-335
title: 'check_ticket_claims takes minutes: collisions recompiles every glob for every
  ticket pair and file'
status: open
priority: P2
created: '2026-12-03'
touches:
- tools/tickets.py
- tests/rules/test_tickets_collisions.py
---

`tools/check_ticket_claims.py` takes well over five minutes on a board of 306 tickets (measured 2026-12-03 in the oh-230 worktree: three runs killed at 120 s, 300 s and 200 s; a faulthandler dump at 20 s intervals sat in `collisions()` every time).

Cause, read from `tools/tickets.py`: `collisions()` walks every pair of open tickets, and for each pair every file in the tree, calling `matches_claim` on each claim of both tickets; `matches_claim` calls `glob_to_regex`, which re-translates and `re.compile`s the pattern on every call with no cache. That is O(open tickets squared x files x claims) regex builds, and it grows with every ticket filed. `unmatched_claims()` in the checker repeats the file walk and the uncached matching; that file is OH-300's, so it is left to OH-300 or lent.

Effect: a lander that runs the claim check before a push, as rules/ticket-claims.md asks, times out or waits minutes; OH-230's lander and its retry both stalled on it. A check nobody can wait for gets skipped.

Done when: the claim set each open ticket matches is computed once (each pattern compiled once, each file matched once per ticket), collisions are found by intersecting those sets, the verdicts are unchanged on the current board, and a test bounds the run on a synthetic board of a few hundred tickets.
