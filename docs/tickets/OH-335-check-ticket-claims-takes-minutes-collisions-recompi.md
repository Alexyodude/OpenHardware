---
id: OH-335
title: 'check_ticket_claims takes minutes: collisions recompiles every glob for every
  ticket pair and file'
status: done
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

**Note 2026-12-03:** Milestones (tickets.py has no milestone subcommand, so recorded here; ticked by later notes only once each check passes): M1 collisions() returns the same (a, b, path) list as before on the current board, compared by script. M2 glob_to_regex builds each pattern once (test asserts the same compiled object comes back). M3 tests/rules/test_tickets_collisions.py bounds collisions() on a synthetic board of 300 tickets and fails against the old code. M4 python tools/check_ticket_claims.py on the current board finishes in under 30 s. M5 pytest and python tools/checkall.py pass in this worktree.

**Note 2026-12-03:** M1 done: old and new collisions() byte-identical on the current board (0 collisions; old 105 s, new 0.06 s) and on the last 90 tickets forced open over real files (59 collisions, same pairs, order and paths; old ~1.5 min, new 0.1 s). M2 done: test_a_pattern_is_translated_once passes. M3 done: test_each_ticket_matches_each_file_once_on_a_board_of_hundreds fails on the old tickets.py (exceeded 622 lookups) and passes in 0.2 s with the fix. M4 done: OH_TICKET=OH-335 python tools/check_ticket_claims.py --base origin/master prints OK in 0.33 s. unmatched_claims() in check_ticket_claims.py (OH-300's file) was not touched; it gets faster through the cached glob translation alone.

**Note 2026-12-03:** M2 corrected: the first version of test_a_pattern_is_translated_once compared results with 'is' and passed on the old code too, because re.compile caches (reviewer's catch). It now counts re.compile calls across three lookups: 3 on the old tickets.py, 1 with the fix.

**Note 2026-12-03:** M5 done, with the known baseline: full pytest is 2900 passed, 798 skipped, 5 failed, all 5 in tests/rules/test_compose_board_3d.py from vendor files missing in this worktree (third_party/arduino-uno/*.brd and others). They fail the same way with the old tickets.py, and OH-250 already covers them. Every checkall checker passes alone: licenses, deltas, banned_symbols, board_claims, ticket_claims, facts exit 0; layering, board_contract, part_schemas exit 3 SKIPPED (no PICSimLab source); ticket_guard self-test 6/6. checkall's FAILED line is only its pytest row. Not available in this repo/environment, so skipped: simplify cli.js, pnpm typecheck (Python repo), tools/tickets/tickets.mjs milestone/sync (the CLI is tools/tickets.py, which has neither).

**Note 2026-12-03:** Landed on master at 2d3b4b3.
