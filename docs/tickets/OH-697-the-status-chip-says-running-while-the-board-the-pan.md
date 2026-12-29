---
id: OH-697
title: The status chip says running while the board the panes show has stopped or
  faulted
status: in-progress
priority: P2
owner: worker/oh-697
created: '2026-12-29'
touches:
- tests/webui/test_board_page_faults.py
- webui/static/emulator.js
---

With a board loaded, `#status` in "Inside the processor" keeps the 8086 session's word. `renderStatus` in webui/static/emulator.js is its only writer and draws the 8086 only, so it reads "running" (or "ready") beside `#machine` naming the board, whatever `state.status` of GET /api/board/state says.

Seen 2026-12-29 in Chromium while checking OH-302: XIAO-RP2040-DIP with a faked host fault, `#board-report` "... and faulted: reading the UART's output faulted on the host ..." and `#status` "running".

DONE WHEN the chip gives the drawn board's own status after a load, a run tick and a step, gives the 8086's again when it takes the panes, and a test fails on today's page.

## Milestones

- [x] 1. A test loads, runs a tick of and steps a board whose state says `stopped` or `faulted`, and finds that word on `#status` after each; it fails on the page without the fix.
- [x] 2. A test finds the 8086's own status on `#status` once the 8086 has taken the panes back from a stopped board.
- [x] 3. In Chromium on the served page, a board with a faked host fault shows `faulted` on the chip, styled as the 8086's fault is, and loading a sample shows the 8086's status again.
- [x] 4. The tests of tests/webui that run the page pass, and `tools/checkall.py` fails nothing it does not fail without the change.
- [x] 5. A reviewer who did not write it approves the change.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-30:** Taken. OH-660 and then OH-620 went first in webui/static/emulator.js; both are in, so it is claimed now.

**Note 2026-12-30:** Done. `showStatus` in webui/static/emulator.js writes the chip, and both redraws call it: `renderStatus` for the 8086 and `renderBoardState` for a board, beside the line that names the machine.
- The new test in tests/webui/test_board_page_faults.py fails on the page without the fix, and on each of five deliberate breaks of it.
- Chromium, XIAO-RP2040-DIP with a faked host fault: the chip says `faulted` in the red the 8086's fault has; a sample loaded after it says `running`, and `halted` once run. Without the fix it stayed on `running`.
- `tools/checkall.py`, with the whole test suites, exits 0 over OH-660 and OH-620. Its three checks of the upstream source were skipped, as there is no PICSimLab checkout here.
- A reviewer who did not write it approved it, and again after OH-620 landed under it.
- `ralph verify` exits 1 on this change: it counts three old ruff findings in the test file as new, because their lines moved. Its tests passed.
- For the patches that wait for emulator.js: oh-661-owner gets one more conflict, just before `renderStatus`, where both add functions. Keep both. The other queued branches tried got none from this change.

**Note 2026-12-30:** Landing came back at claim check: the filing of OH-702 was a commit on top of the fix, and the check reads the whole branch under one ticket. Nothing was pushed. The filing now lands by itself, under its own id.
