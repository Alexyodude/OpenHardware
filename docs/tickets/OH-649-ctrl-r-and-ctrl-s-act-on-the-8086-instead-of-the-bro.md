---
id: OH-649
title: Ctrl+R and Ctrl+S act on the 8086 instead of the browser
status: in-progress
priority: P2
owner: worker/oh-649
created: '2026-12-25'
---

Found while fixing OH-647, and run in Chromium on 2026-12-25 on the page webui/emulator_server.py serves, with the 8086 loaded.

The `keydown` handler in `wire` in webui/static/emulator.js looks at the key and not at Ctrl, Alt or the Mac's Command. So Ctrl+R ran the 8086 to its end, asking for /api/run, and its default was prevented, so the page would not reload. Command+R and Ctrl+S had their default prevented too. With a board loaded the reload is still prevented after OH-647's patch, and nothing else happens.

F5 is the Run key on purpose and is not part of this.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647, whose patch changes the same two lines. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses r and s with each of Ctrl, Alt and Command held, and finds that the 8086 was asked for nothing and the browser's own action was not prevented; that the bare keys still work; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-647's local branch, which waits for the same file.

## Milestones

- [ ] 1. A test presses r and s with each of Ctrl, Alt and Command held, and finds that the 8086 was asked for nothing and the press's default was not prevented. It fails without the fix.
- [ ] 2. A test finds that the bare r, s, F5 and F10 still run and step the 8086, and that their default is prevented.
- [ ] 3. In a real Chromium on the served page, Ctrl+R reloads the page and the server gets no /api/run, and a bare r still runs the 8086. The first half fails without the fix.
- [ ] 4. The whole of tests/webui passes over OH-647's patch and the ones under it, or fails only where that fails without this change.
- [ ] 5. An opus reviewer who did not write it approves the change.
