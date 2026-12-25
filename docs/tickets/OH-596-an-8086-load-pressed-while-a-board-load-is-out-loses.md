---
id: OH-596
title: An 8086 Load pressed while a board Load is out loses the panes to the board
status: in-progress
priority: P2
owner: worker/oh-596
created: '2026-12-25'
---

Found by OH-557's reviewer and seen again by its worker, in a probe that runs the page's own webui/static/emulator.js against a fake server. Press Load for a board, and before the server answers press the 8086's Load. The panes show the 8086 program, and then the board's answer arrives and draws the board over it, so the machine shown is not the one asked for last. It is the same before and after OH-557, which only made the 8086's Load wait for a Step or a tick that is out. loadSelected does not go through whileReplacing, so nothing makes it wait for a board Load.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-557. The probe in tests/webui/test_refused_state_load.py, in those patches, already holds a load back and answers the 8086's.

Done when a test presses each board Load and Build with the answer held back, then the 8086's Load, lets the answer go, and the panes are the 8086's.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch worker/batch-oh-596, no code changed. The fix needs webui/static/emulator.js, which OH-536 (in progress) claims, read with tickets owner today, and it also says to go in after OH-557, which is still blocked.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-595's local branch oh-595-owner (788dcc16), which waits for the same file.
