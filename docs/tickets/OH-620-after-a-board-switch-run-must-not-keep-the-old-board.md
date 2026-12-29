---
id: OH-620
title: After a board switch, Run must not keep the old board's program, and the load
  address message points the right way
status: open
priority: P2
owner: chat/oh-620
created: '2026-12-25'
---

Two leftovers from OH-590's review, both in webui/static/emulator.js, which OH-536 holds until it lands.

1. Build a sketch for the Uno, switch to a XIAO: Run stays enabled and still holds the Uno's program. Seen by reading and in the review, not covered by a test. Decide what a switch does to a built program, and hold it with a test.
2. The refusal 'Give a load address above.' (emulator.js:671 on 2026-12-25) is wrong since OH-590: the message line now sits above the address field. Name the field instead of a direction.

Wait for OH-536 to be done before starting; do not hand out before then.

When OH-536 is done, claim webui/static/emulator.js and tests/webui/test_emulator_session.py; it claims nothing until then, because two open tickets may not hold one file.

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js, nobody claims tests/webui/test_emulator_session.py.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
