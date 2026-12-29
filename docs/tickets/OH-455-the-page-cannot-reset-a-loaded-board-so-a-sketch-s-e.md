---
id: OH-455
title: The page cannot reset a loaded board, so a sketch's EEPROM is never seen to
  survive one
status: done
priority: P2
owner: worker/oh-455
created: '2026-12-24'
touches:
- tests/webui/test_board_reset.py
- webui/api.py
- webui/emulator_server.py
- core/riscv32/machine.py
- core/avr/machine.py
- core/cortexm0/machine.py
- tests/webui/test_inpage.py
- webui/static/emulator.js
---

Found in OH-441. The page has no way to reset a board that is loaded. webui/static/emulator.js disables the Reset button whenever a board has the panes, and /api/reset resets the 8086 session only, so the one way to start a sketch again is to load it again. On the simulated Uno the two are not the same: OH-441 decides that a reset keeps the EEPROM and a load starts it erased at 0xFF, because a load builds a new machine. So a sketch that counts its own restarts in EEPROM can never be seen to count from the page. The core already does its half: core/avr's reset() keeps the cells, and a test in tests/avr/test_eeprom.py holds that. Needs: a reset of the loaded board in webui/api.py that puts the core at its reset state with the program still in place, a route for it, and the button enabled for a board that can do it. Say for each core what its reset keeps, and refuse by name on one that cannot. Done when a sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset on the page, and starts over after a load. Files it needs: webui/api.py, webui/emulator_server.py and webui/static/emulator.js, which OH-161 holds, so this claims only its new test until OH-161 is done; and it waits for OH-441 to land.

## Milestones

- [x] A loaded board resets with its program still in place: a test in tests/webui/test_board_reset.py loads a sketch, runs it, resets it, and it prints its first line again without a load; it fails without the change.
- [x] Each core says what its reset keeps, and a board whose core cannot reset is refused by name: a test in tests/webui/test_board_reset.py checks every board's answer.
- [x] POST /api/board/reset answers the reset board's state, and refuses by name with no board loaded: a test over the real server passes.
- [x] The page's Reset button is enabled for a loaded board that can reset, and calls that route: a browser test passes, and fails on the page as it was.
- [x] With OH-441's EEPROM under it, a compiled sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset, and starts over after a load.
- [x] The whole suite and every checker pass with the change, compared with the same run on origin/master.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. The files it needs, webui/api.py, webui/emulator_server.py and webui/static/emulator.js, are claimed by OH-161 (in-progress). It also waits for OH-441: its EEPROM is not on origin/master, so the sketch this ticket is done by cannot run yet. Take it once both are done.

## What it does

- `BoardSession.reset` puts the core at its reset vector and writes the same image again. What the bench last drove onto the pins is driven again, since the wires stay put when RESET is pressed.
- Each board core's machine.py says in `RESET_KEEPS` what its reset keeps, and has the `reset` that does it. The AVR keeps the EEPROM. All three write the image back and clear the registers and SRAM. Real silicon does not clear SRAM on a reset, and the comment beside each text says so.
- A core that states no `RESET_KEEPS` is refused as `cannot-reset`, by name, and the page leaves Reset disabled for it. A board that faulted on the host is refused too, as is one that faults during the reset: only a load makes a new core.
- `POST /api/board/reset` answers the board's state, and the load's answer carries `reset_keeps`. The Reset button calls it while a board has the panes, prints what was kept, and leaves the board stopped for Run, as a load does. The core's part is timed as "reset the core" (`rules/latency-spans.md`).
- On the page, Reset is up whenever the board's Run is, so it goes off when another board is picked (OH-620). While the 8086 has the panes the button is the 8086's; a board's reset still in flight then clears only the board's own console and report.

## What was run on 02e6fac2, 2026-12-30

- The full suite in four parts, none of them failing: 3929 passed, 837 skipped, 10 expected failures. The same suite on 02e6fac2 without the change: 3909 passed, 837 skipped, 10 expected failures, so the only difference is this ticket's 20 tests. The skips looked at want PICSimLab or a vendor's files.
- tests/webui/test_board_reset.py: 20 passed, none skipped. The compiled sketch that adds one to an EEPROM cell in setup() prints a higher number after each press of Reset on the page in Chromium, and starts over after a load. On master's source at 82e88d70 the 12 tests of the time that need no browser all failed.
- The checkers: licences, deltas, banned symbols, board claims, facts, the ticket guard's self-test and the claim check pass. Layering, board contract and part schemas skip for want of a PICSimLab checkout. `tools/build_core.py` passes. There is no pnpm workspace here, so `pnpm -r typecheck` has nothing to check.
- An architect review (opus) approved the change on 82e88d70, 24fb8163, over OH-620 and once more after the last page fixes. It compared a reset board with a fresh load on 30 board and image pairs, and an Uno using timers, ADC, pin interrupts, watchdog and sleep at 40 random points, and found no difference. Each thing it said no test held has a test now, and each fails with its fix removed. Its last suggestion, that a reset overtaken by the 8086 still clears the board's own console and report, is in; that commit was written after the review, to the lines it gave.
- Found and filed apart: OH-700 (a refused watch address leaves the page showing the run from before a reset or a step) and OH-701 (a step's late answer draws over whatever took the page).

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-441 is done, nobody claims webui/static/emulator.js.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-30:** Waiting for OH-161 only: it is in progress and claims webui/api.py, webui/emulator_server.py and core/riscv32/machine.py. OH-660 has webui/static/emulator.js for its own change, which is a matter of turns. The change is on the local branch `oh-455-owner-r3`, commit 98c38d55, and in the patch above, made and tested over master at 24fb8163. Before it lands, OH-696 must give up tests/webui/test_board_reset.py. OH-700 was filed from the review and comes after this.

**Note 2026-12-30:** In progress again. The owner's stand-in allowed both loans on 2026-12-30: OH-161 lends webui/api.py, webui/emulator_server.py and core/riscv32/machine.py, and OH-696 lends tests/webui/test_board_reset.py. All four go back when this lands. webui/static/emulator.js was claimed after OH-620 and OH-697 were done.

The architect agent (opus) approved the change on 82e88d70 and the test-only follow-up on 24fb8163; its one low finding is OH-700. The ralph closeout does not record an approval that comes back from a subagent, so this note is the record of it.

**Note 2026-12-30:** Done: landed on master as a989a3ae to afa06f1c. The four borrowed files go back now, webui/api.py, webui/emulator_server.py and core/riscv32/machine.py to OH-161 and tests/webui/test_board_reset.py to OH-696, each in that ticket's own commit.
