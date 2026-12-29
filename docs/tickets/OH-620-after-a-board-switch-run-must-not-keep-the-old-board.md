---
id: OH-620
title: After a board switch, Run must not keep the old board's program, and the load
  address message points the right way
status: in-progress
priority: P2
owner: chat/oh-620
created: '2026-12-25'
touches:
- tests/webui/test_board_switch.py
- webui/static/emulator.js
---

Two leftovers from OH-590's review, both in webui/static/emulator.js, which OH-536 holds until it lands.

1. Build a sketch for the Uno, switch to a XIAO: Run stays enabled and still holds the Uno's program. Seen by reading and in the review, not covered by a test. Decide what a switch does to a built program, and hold it with a test.
2. The refusal 'Give a load address above.' (emulator.js:671 on 2026-12-25) is wrong since OH-590: the message line now sits above the address field. Name the field instead of a direction.

Wait for OH-536 to be done before starting; do not hand out before then.

When OH-536 is done, claim webui/static/emulator.js and tests/webui/test_emulator_session.py; it claims nothing until then, because two open tickets may not hold one file.

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js, nobody claims tests/webui/test_emulator_session.py.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## What a switch does to a built program

It is kept, and it cannot be run while another board is picked. Picking another
board stops the clock and turns Run and Step off, and the report line says whose
program is loaded. Picking the first board again turns them back on. Throwing
the program away instead would cost a rebuild for every slip of the picker, and
the arrow keys change the picker one board at a time.

## Milestones

- [x] A test builds for one board, picks another, and sees Run and Step off and the report name the board the program is for; it fails on the page before
- [x] The same test picks the first board again and sees Run and Step on, with the program still there
- [x] A test picks another board while the clock runs, and sees no further run request once the tick in flight has landed
- [x] A test picks another board while a build is out, and Run stays off when the build arrives
- [x] A test asks for a raw .bin without an address, and the refusal names the field by its label and gives no direction
- [x] tests/webui passes with the change, or fails only where master does
- [x] A reviewer who did not write the change approves it

**Note 2026-12-30:** Written and tested outside this worktree, over OH-593. The order for webui/static/emulator.js, agreed by message, is OH-660, OH-620, OH-697; OH-455 comes later.

**Note 2026-12-30, after OH-660:** A switch keeps the program and turns Run and Step off until its board is picked again, because the arrow keys change the picker too and a rebuild is slow. It also stops the clock, since Stop is the same button. tests/webui over OH-660: 1,201 passed, none failed. Eleven faults put into the change on purpose are each caught by tests/webui/test_board_switch.py. In Chromium, with an Uno program and the XIAO ESP32-C3, no run request left after the switch and the program ran again on the way back. Left as they are: a Step still out at the switch can write its result over the message, and the sketch line can still say "Press Run." while Run is off.

## Over the patches that wait for emulator.js

Those that apply over OH-547 bring `whileReplacing`, which turns Run on when a load or a build ends. There `offerRun()` is called at the end of its `finally`, after the line that sets `board-go`, and not in `drawLoadedBoard`; and it does nothing while `replacing !== null`, or picking away and back during a load would turn Run on early. The local branch `oh-620-over-666` has this resolved over `oh-666-owner`, which holds OH-547, with the two edits that tests/webui/test_refused_state_load.py needs there: the new wording, and the picker put back before the held load is answered. On that branch test_refused_state_load.py gives 30 passed and test_board_switch.py 11. `boardStops` there already keeps a queued Run from starting, so the guard this ticket adds to `runLoadedBoard` is not needed. The only text conflict with the waiting branches is the line of the picker's listener that OH-593 also changed.
