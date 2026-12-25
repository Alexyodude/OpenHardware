---
id: OH-621
title: board3d-panel.js says reload() has four callers and only redraw() calls it
status: in-progress
priority: P3
owner: worker/batch-oh-621
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_board3d_panel_comments.py
---

Found by OH-593's reviewer. The first comment in `reload()` in webui/static/board3d-panel.js says "all four callers would otherwise have to agree on" the picked board. Since OH-556 its only direct caller is `redraw()`, which the polls and, through `window.boardPins.reload`, five calls in webui/static/emulator.js go through. Done when the comment gives no count, or a true one. No behaviour changes.

No claim is made here because OH-597 (open) claims webui/static/board3d-panel.js, and the claim check refuses a second one. It changes the same function, so it may take this along; otherwise claim the file once OH-597 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Fixed: the comment says 'every caller', with no count, and tests/webui/test_board3d_panel_comments.py holds it. Reviewed by a sonnet architect agent: APPROVE (Ralph's closeout cannot record a hand-back approval). Deslop pass: nothing to remove. checkall: all 12 checks pass, 3 skipped for lack of an upstream source checkout.
