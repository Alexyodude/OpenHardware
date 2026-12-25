---
id: OH-655
title: Shift+F5 and Shift+F10 act on the 8086 instead of the browser
status: in-progress
priority: P2
owner: worker/oh-655
created: '2026-12-25'
---

The Shift+F5 half was found by OH-649's reviewer. Both halves were then run on 2026-12-25 with real key presses in a windowed Chromium, on the page webui/emulator_server.py serves, with OH-649's patch in.

In a browser Shift+F5 reloads the page without its cache, and Shift+F10 opens the context menu, which is how a keyboard without a menu key opens it. The `keydown` handler in `wire` in webui/static/emulator.js looks at F5 and F10 and not at Shift. So Shift+F5 asked for /api/run and did not reload, and Shift+F10 asked for /api/step. The default of both was prevented.

OH-649's patch gives a key held with Ctrl, Alt or Command back to the browser. It leaves Shift out, because its ticket named only those three. By reading, Shift+R and Shift+S already do nothing, as the key is then R or S and the handler compares with r and s. With Caps Lock on, Shift+R gives r again.

Over a loaded board a bare F5 is prevented on purpose, as a reload would lose the board (OH-647). Whether Shift+F5 should reload there is for this ticket to settle.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-649. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses F5 and F10 with Shift held, and finds that the 8086 was asked for nothing and the browser's own action was not prevented; that the bare keys still work; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by its batch worker, nothing written. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161). It also goes in after OH-649, which is itself blocked on that file: its fix is commit f5f27e7f on the local branch oh-649-owner. Raised to P2 as the batch's rule for a skipped ticket. Untested suggestion for whoever takes it: on top of OH-649, add event.shiftKey to the line that returns for Ctrl, Alt and Command, which stays below the Escape line. That gives Shift+F5 back to the browser over a loaded board too, where a hard reload is asked for on purpose; the bare F5 stays prevented there.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-649's local branch, which waits for the same file. Settled: Shift+F5 over a loaded board is given back to the browser too, as Ctrl+F5 is after OH-649. Only the bare F5 is prevented there.

## Milestones

- [ ] 1. A test presses F5 and F10 with Shift held, over a loaded board and with the 8086 back, and finds that the 8086 was asked for nothing and the press's default was not prevented. It fails without the fix.
- [ ] 2. The test of the bare keys still passes: r, s, F5 and F10 run and step the 8086, and their default is prevented.
- [ ] 3. In a real Chromium on the served page, Shift+F5 reloads the page and the server gets no /api/run, and Shift+F10 is not prevented and gets no /api/step. Both fail without the fix.
- [ ] 4. The whole of tests/webui passes over OH-649's patch and the ones under it, or fails only where that fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
