---
id: OH-506
title: While the session runs another board the bench says nothing, and drawing a
  board the session has left still posts for it
status: open
priority: P2
created: '2026-12-25'
---

Left over from OH-499, whose fix has the panel call sessionLeft() of webui/static/board3d.js once a state names another board than the drawn one. Both were found by that ticket's reviewer. (1) While the session is away the bench posts nothing and its note does not say so, so a wire drawn then looks as if it had been told to the board. (2) The page learns that the session left only from a state poll. When the session moves and the page draws its board again (reload()) before the next poll, the pins answer read_levels: false, yet showBoard calls clearBench, which still posts for the board that was left; the server refuses it with a 400 (OH-479). The reviewer stopped (2) in a copy with one line after layout = view; in webui/static/board3d-panel.js: if (scene && !view.read_levels) scene.sessionLeft(); that line needs a test in tests/webui/test_bench_board_change.py. Done when a test sees nothing posted for (2), and another sees the bench note say, while the session is away, that the board is not being told.

**Note 2026-12-25:** Waits for OH-499, whose fix it builds on, and for the files that one waits for: webui/static/board3d.js is OH-161's (in progress) and webui/static/board3d-panel.js is OH-487's, so the claim check refuses them in this ticket's touches. Add them with `tickets.py set OH-506 --touch` once OH-499 is done.

**Note 2026-12-25:** Skipped by batch OH-506..511. Both halves build on sessionLeft() from OH-499, which is not on master (checked at 6b16c2b2): OH-499 is blocked, its fix on local branch oh-499-owner, commit 0343a039, waiting for OH-161 to give up webui/static/board3d.js. Take this after OH-499 is done; files then: webui/static/board3d.js, webui/static/board3d-panel.js, tests/webui/test_bench_board_change.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
