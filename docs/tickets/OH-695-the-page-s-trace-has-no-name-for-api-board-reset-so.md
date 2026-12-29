---
id: OH-695
title: The page's trace has no name for /api/board/reset, so OH-455's waiting patch
  fails test_trace_seams
status: done
priority: P2
owner: session/oh-695
created: '2026-12-29'
touches:
- webui/static/trace-seams.js
---

Found in OH-694 on 2026-12-29, with the emulator.js of each queued branch put into a copy of master 3091f203.

OH-455's Reset button asks for `/api/board/reset`. `ROUTES` in webui/static/trace-seams.js names every route the page asks for, and OH-680 wrote it after OH-455's patch. So `test_every_route_the_page_asks_for_has_a_name` in tests/webui/test_trace_seams.py fails with the emulator.js of `oh-455-over-528` and of `oh-455-over-547`, and a trace would draw the request as "request: another". No other branch of the emulator.js queue asks for a route without a name.

The fix is one line in `ROUTES`, `"/api/board/reset": "request: reset the board",`. Run in a copy on 2026-12-29, it gave 19 passed with the emulator.js of master and of both branches, so it can land before OH-455 does, and then OH-455 needs no change for it.

Done when tests/webui/test_trace_seams.py passes with the emulator.js of master and of both branches.

## Milestones

- [x] `ROUTES` names `/api/board/reset` as "request: reset the board": importing trace-seams.js under node prints it.
- [x] tests/webui/test_trace_seams.py passes with master's emulator.js, no test skipped.
- [x] It passes with the emulator.js of `oh-455-over-528` and of `oh-455-over-547`, and with both fails at `test_every_route_the_page_asks_for_has_a_name` once the line is taken out.

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-29:** The line is in ROUTES. In a copy of the tree on f63ccdb8, tests/webui/test_trace_seams.py gave 19 passed, none skipped, with the emulator.js of master, of oh-455-over-528 (f38d5f83) and of oh-455-over-547 (39f7bd4c). With the line taken out, both branches failed at test_every_route_the_page_asks_for_has_a_name and nowhere else. No test is added: on master nothing asks for the route yet, and that test is the one that needs the line once OH-455 lands.

**Note 2026-12-29:** MOI's spec review: passed; no item is unmet in what landed (1 commit; 1 met, 0 unmet, 2 unverified).

- MET: `ROUTES` names `/api/board/reset` as "request: reset the board" (Commit 35146b3d adds exactly that entry to `ROUTES` in `webui/static/trace-seams.js`.)
- UNVERIFIED: `tests/webui/test_trace_seams.py` passes with master's `emulator.js`, no test skipped (A test run on master with the landed line, showing all passed and none skipped.)
- UNVERIFIED: The tests pass with the `emulator.js` of `oh-455-over-528` and `oh-455-over-547`, and with the line removed both fail at `test_every_route_the_page_asks_for_has_a_name` (Test runs with each branch's `emulator.js`, both with and without the line.)

Walk test of the brief MOI handed out for it, against the repository after the work landed, warnings only (MOI-2502):

- checks: the brief asks for pnpm checks, but the repository has no package.json, so they check nothing: name its own test command
- paths: the brief names tools/tickets/tickets.mjs, which is not in the repository
- paths: the brief names .claude/CLAUDE.md, which is not in the repository
