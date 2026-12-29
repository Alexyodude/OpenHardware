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

- [ ] A test builds for one board, picks another, and sees Run and Step off and the report name the board the program is for; it fails on the page before
- [ ] The same test picks the first board again and sees Run and Step on, with the program still there
- [ ] A test picks another board while the clock runs, and sees no further run request once the tick in flight has landed
- [ ] A test picks another board while a build is out, and Run stays off when the build arrives
- [ ] A test asks for a raw .bin without an address, and the refusal names the field by its label and gives no direction
- [ ] tests/webui passes with the change, or fails only where master does
- [ ] A reviewer who did not write the change approves it
