---
id: OH-655
title: Shift+F5 and Shift+F10 act on the 8086 instead of the browser
status: in-progress
priority: P3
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
