---
id: OH-487
title: A load whose state fetch fails leaves the board the session runs unpainted
status: in-progress
priority: P2
owner: worker/oh-487
created: '2026-12-24'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
---

Found in OH-479's review. levels() in webui/static/board3d-panel.js paints nothing while the layout's read_levels is false, and only reload() sets it again. The three load paths in webui/static/emulator.js call window.boardPins.reload() only after renderBoardState(await api(boardStateUrl())) succeeds. So: pick a board that is not loaded, type 0x20000000 0x20000004 (a space, no comma) in the watch box, press Load, put the watch box right and press Run. The session then runs the drawn board, and the panel neither paints it nor posts its bench until the picker changes or the page reloads. Before OH-479 it did both. The reviewer confirmed the ValueError from _board_state by a call, and the 400 and the control flow by reading; the whole sequence was not run in a page. Done when a test shows that after a load whose state fetch fails, a later state poll paints the loaded board, and fails on the code before. Calling reload() whether or not the state fetch succeeds would do it. OH-485 is the other direction of the same cached answer, and a fix there that has the state name its board would close both.

## Milestones

- [x] A test in tests/webui/test_bench_board_change.py draws a board whose pins were answered without levels, then has the session run it: a later state poll paints it and posts its bench, and the test fails on the code before
- [x] A test shows a drawn board the session does not run is still neither painted nor posted for, with at most one pins request in flight however many polls arrive
- [x] The ticket's own sequence, run in a page against a throwaway server (bad watch box, Load refused, watch box fixed, Run), paints the pin table
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master

**Note 2026-12-24:** Waits for OH-161: the fix needs webui/static/emulator.js, which OH-161 (in-progress) claims, so the claim check refuses it here. Add it with tickets.py set OH-487 --touch once OH-161 is done.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. webui/static/emulator.js is still OH-161's (in progress). A fix without it appears possible in webui/static/board3d-panel.js alone: levels() re-asks /api/board/pins for the drawn board when pins arrive for a layout whose read_levels is false, and calls reload() once the answer reads levels, with the test in tests/webui/test_bench_board_change.py, which nobody claims. Not built or tested. The claim check refused board3d-panel.js here because open ticket OH-485 has it in touches. Take it once OH-485 or OH-161 gives its file up.

**Note 2026-12-24:** Update to the note above: this batch's reviewer then built the panel-only fix in a temporary copy, one re-ask in flight at most, and drove it through the node harness of tests/webui/test_bench_board_change.py. The panel re-asked, called reload(), and the next poll posted for the loaded board; the unpatched panel made no second request. The copy was removed, so the fix and its test are still to be written. The harness answers each board's pins the same every time, so the test needs a way to change that answer between fetches. Only OH-485's claim on board3d-panel.js stands in the way.

**Note 2026-12-25:** Order agreed with OH-485's worker: OH-485 lands first, since both change webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py. This ticket claims neither until then. A panel-only fix is written and tested in a /tmp copy of 9ad0e2f3, not in this branch: a poll that meets read_levels false asks /api/board/pins again, one request at a time, and calls reload() once the answer reads levels. Its three new tests fail on the code before, and taking out either of its two guards fails one of them. The ticket's own sequence was run in Chromium against a throwaway server (Adafruit Feather ESP32-C6, tests/riscv32/c6blink/blink.bin at 0x42000000, watch box 'nonsense', Load, box cleared, Run): before, 0 of the 28 pin rows changed in 4 s of running; with the fix, 21 did, with 2 pins requests over 27 state requests. OH-485 plans to have levels() read the state, which names its board, so on top of it the fix may be only a call to reload() at the read_levels guard; not tried.

**Note 2026-12-25:** Reviewed by an opus reviewer who did not write the change: approved, with minor findings. Two are taken: a poll's re-fetch now catches a failed pins request, which had been an unhandled rejection on every poll, and a test covers it (it fails without the catch, and without the `finally` that ends the wait). A case this ticket does not fix is filed as OH-503: a reload of the board already running, whose state fetch fails, posts nothing to the new session. Known and left: wires drawn between a failed load and the next poll are cleared when the poll draws the board, as every load that works already does. The change is on local branch `oh-487-on-485`, commits 9195db91 and deaf3872, on OH-485's; it touches webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py, and lands once OH-485 has.

**Note 2026-12-25:** The change is c0ede77f on branch oh-487, which replaces commits 9195db91 and deaf3872 named above now that OH-485 has landed. levels() in webui/static/board3d-panel.js calls reload() when the state names the drawn board and that board was drawn as not running, unless a reload is already waiting for its pins. Checked: tests/webui/test_bench_board_change.py passes and its new tests fail with the panel from the commit before; the ticket's own sequence in Chromium changed 21 of 28 pin rows after Run, against 0 before; python tools/checkall.py passes all 12 checks, with 3 skipped for want of a PICSimLab source checkout. The opus reviewer confirmed this commit, and an architect agent checked each criterion again. Left as is: the catch on a poll's reload also hides an error thrown while drawing (read, not run), as the board picker's does.
