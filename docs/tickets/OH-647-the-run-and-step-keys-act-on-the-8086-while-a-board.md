---
id: OH-647
title: The Run and Step keys act on the 8086 while a board is loaded
status: in-progress
priority: P2
owner: worker/oh-647
created: '2026-12-25'
---

Raised by OH-642's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server, over OH-642's patch.

A loaded board takes the panes, and `showMachine` disables the 8086's Step, Run, Stop, Reset and Address (OH-137). The keys F5 and r, and F10 and s, do not ask whose panes they are: the `keydown` handler in `wire` checks only the view and that no text box has the focus. With a board loaded, calling what F5 calls, `runContinuously`, ran a burst on the 8086 nobody sees and wrote "Cannot read properties of null (reading 'status')" on the board's detail line. The key press itself was not sent, as the probe's page has no key events. By reading, F10 and s step the unseen 8086 without a word.

A comment in `refresh` says `runContinuously` never dereferences the null it returns; that holds only while the keys cannot start a run over a board.

The keys should do nothing where their buttons are disabled. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-642. No claim is made here, because the claim check allows a file one open ticket.

Done when a test loads a board, presses F5, r, F10 and s, and finds that the 8086 was asked for nothing and the detail line is as it was, that the keys still work once the 8086 has the panes back, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-642's local branch oh-642-owner (d98574aa), which waits for the same file.

## Milestones

- [ ] 1. A test loads a board, presses F5, r, F10 and s, and finds that the 8086 was asked for nothing and the detail line is as it was. It fails without the fix.
- [ ] 2. A test finds that each of the four keys still does what its button does once the 8086 has the panes back.
- [ ] 3. The same keys, pressed in a real Chromium on the served page, ask the 8086 for nothing over a loaded board, and run and step it otherwise.
- [ ] 4. The whole of tests/webui passes over OH-642's eleven patches on current master, or fails only where that fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
