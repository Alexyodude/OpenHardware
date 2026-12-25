---
id: OH-649
title: Ctrl+R and Ctrl+S act on the 8086 instead of the browser
status: open
priority: P2
created: '2026-12-25'
---

Found while fixing OH-647, and run in Chromium on 2026-12-25 on the page webui/emulator_server.py serves, with the 8086 loaded.

The `keydown` handler in `wire` in webui/static/emulator.js looks at the key and not at Ctrl, Alt or the Mac's Command. So Ctrl+R ran the 8086 to its end, asking for /api/run, and its default was prevented, so the page would not reload. Command+R and Ctrl+S had their default prevented too. With a board loaded the reload is still prevented after OH-647's patch, and nothing else happens.

F5 is the Run key on purpose and is not part of this.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647, whose patch changes the same two lines. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses r and s with each of Ctrl, Alt and Command held, and finds that the 8086 was asked for nothing and the browser's own action was not prevented; that the bare keys still work; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
