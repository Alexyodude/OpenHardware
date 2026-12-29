---
id: OH-660
title: The 8086's Load leaves Stop on when the state after it is refused
status: done
priority: P2
owner: worker/oh-660
created: '2026-12-25'
touches:
- tests/webui/test_load_leaves_stop.py
- webui/static/emulator.js
---

Found by OH-651's reviewer, and reproduced on 2026-12-25 in a copy of the probe of tests/webui/test_refused_state_load.py, over the thirteen patches under OH-651 and its own. The reviewer found it without OH-651's patch too.

Press the 8086's Load, with nothing running or with a board loaded, and have the /api/state fetched after it refused. Stop is then left on, with nothing for it to stop, until the next state is drawn. `showMachine("i8086")` in webui/static/emulator.js turns all five of the 8086's controls on, and leaves it to the next redraw to turn Stop off, which a refused state never does. Pressing Stop there does nothing, so the harm is a button that says something is running.

Step and Run are on there too, which is right: the program did load.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-651, which adds tests to the same file. No claim is made here, because the claim check allows a file one open ticket. Not tried: have `showMachine` turn Stop on only while `running` is set.

Done when a test presses Load with nothing running, and again over a board, has the state after it refused, and finds Stop off and Step and Run on each time; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-660 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). No claim is made and nothing is written for it. On master, showMachine still turns Stop on with the other four of the 8086's controls; it goes in after OH-651, as the body says.

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branches of the patches that wait for the same file.

## Milestones

- [x] 1. A test of its own file presses the 8086's Load with nothing running and has the state after it refused: Stop is off, Step and Run on. It fails on master's emulator.js.
- [x] 2. The same test does it over a loaded board. It fails on master's emulator.js.
- [x] 3. A test has a Load's state refused while a run goes on: Stop stays on, and pressing it stops the run. It fails where Stop is always turned off.
- [x] 4. tests/webui passes with the change, or fails only where master does.
- [x] 5. A reviewer who did not write the change approves it.
- [x] 6. The change is on origin/master.

## Milestones of the version on oh-660-owner, all met on 2026-12-26

- 1. A test presses the 8086's Load with nothing running, has the state after it refused, and finds Stop off and Step and Run on. It fails without the fix.
- 2. The same over a loaded board. It fails without the fix.
- 3. A test presses Run while a Load is out, has the state after that Load refused, and finds Stop still on, and that pressing it stops the run.
- 4. In a real Chromium on the served page, Stop is off after such a Load, and on without the fix.
- 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- 6. An opus reviewer who did not write it approves the change.

Milestone 3 said "presses Load during a run" at first. Over OH-650 a Load ends the run it is pressed over, so that order never gets to the line this adds. Run pressed while the Load is out does, with OH-650 and without.

## The fix

`showMachine` in webui/static/emulator.js sets Stop from `running` after it has turned the five controls on: on over a run, off where there is nothing to stop. It is one line. For a board Stop is off either way, because `running` is false by then. The loop's list keeps "stop", because tests/webui/test_editor.py holds that exact list.

It went on master without the thirteen patches that the version on `oh-660-owner` (3079bc9c, 2026-12-26) stood on, and its tests are in a file of their own, tests/webui/test_load_leaves_stop.py. That version, its patch and its checks are in this file's history before 2026-12-30. It is not to be landed as well.

### What was checked on 2026-12-30

- Without the line, the tests for nothing running and for a board fail. With `showMachine` always turning Stop off, or with a Stop button that does nothing, the test for a run fails.
- With the line added to the emulator.js of oh-650-owner, oh-651-owner, oh-652-owner, oh-657-owner, oh-661-owner, oh-662-owner, oh-663-owner, oh-666-owner, oh-667-owner and oh-455-owner, one at a time, the three tests pass. Those files were taken whole, not merged with master.
- The whole of tests/webui at ac911ae2: 1190 passed, none failed, 9 expected failures, 358 skipped for tools and models this worktree has not got.
- A reviewer who did not write it approved ac911ae2 and asked for nothing.
- The Chromium check of 2026-12-26 was made on the earlier version and not again on this one.

### What it does not cover

- A run whose last state is refused leaves Stop on and Run off: OH-651.
- A Load pressed during a run, its state refused, also leaves Run on until the next state is drawn. Pressing it there starts a second loop, and OH-652 makes that press do nothing.
- Stop is off from the press of Run until the run's first state is drawn. OH-652's ticket records it.

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-660-owner`, commit 3079bc9c, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-651. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2026-12-30:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.

**Note 2026-12-30:** Taken again. OH-511 holds webui/static/emulator.js and is landing, so nothing is claimed yet. The one line goes on master without waiting for OH-651 and the twelve before it: the fault OH-651 mends, a run whose last state is refused, is another one, and `running` means the same on master. The tests go in a new file, tests/webui/test_load_leaves_stop.py, so that they conflict with none of the waiting patches, which all change test_refused_state_load.py.

**Note 2026-12-30:** The fix, its tests, the whole of tests/webui and the review are done; what is left is the landing. OH-620 has webui/static/emulator.js next, then OH-697.

**Note 2026-12-30:** Landed on master as b9627e1e. OH-620 has webui/static/emulator.js next, then OH-697.
