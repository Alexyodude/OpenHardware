---
id: OH-538
title: A load or a redraw of the same board drops every wire on the page's bench
status: open
priority: P2
created: '2026-12-25'
---

Found reviewing OH-512. showBoard in webui/static/board3d.js calls clearBoard on every draw, and clearBoard calls clearBench, which drops every wire because a wire names a pad on the board that goes. board3d-panel.js draws again after every load and every pick, so loading a sketch onto the board already shown drops the wires a person made on it. The new session is then told of the bench without them, and told twice: once from clearBench and once after view.posted is re-armed. The reviewer ran this under node; the call chain was read again. To change: keep the wires when the board drawn again is the same one with the same pads. Done when a test wires a part, reloads the running board and still sees the wire, and its pin in what is posted. It needs webui/static/board3d.js, which OH-161 claims.

**Note 2026-12-25:** Skipped by the OH-530 batch, not started: the fix is in webui/static/board3d.js (showBoard, clearBoard, clearBench), which OH-161 holds and is in progress. Take it once OH-161 is done. Restoring the wires from board3d-panel.js alone was looked at and left: connect() takes a pad by name, so it would lose the pad a person picked and every part-to-part wire, and clearBench would still post the empty bench first.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
