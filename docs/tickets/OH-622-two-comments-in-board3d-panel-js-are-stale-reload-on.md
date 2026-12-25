---
id: OH-622
title: 'Two comments in board3d-panel.js are stale: reload on a timer, and two functions
  on window.boardPins'
status: done
priority: P3
owner: batch-oh-622
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_board3d_panel_comments.py
---

Found by OH-621's reviewer and checked against the code. Two comments in webui/static/board3d-panel.js are stale. The one over 'let shown' says reload 'is called on a timer while a board runs'; the polls call levels(), which reaches reload (through redraw) only when the last pins fetch got none or the layout lacks read_levels. The header comment says the module 'publishes two functions on window.boardPins'; it publishes three, reload, levels and theme. Done when both comments are true of the code. No behaviour changes.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** A sonnet verifier approved the change before it landed: both comments true of the code, the panel diff comment-only, and no follow-up needed for the scrollIntoView comment in reload().
