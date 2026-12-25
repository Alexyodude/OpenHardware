---
id: OH-538
title: A load or a redraw of the same board drops every wire on the page's bench
status: in-progress
priority: P2
owner: worker/oh-538
created: '2026-12-25'
---

Found reviewing OH-512. showBoard in webui/static/board3d.js calls clearBoard on every draw, and clearBoard calls clearBench, which drops every wire because a wire names a pad on the board that goes. board3d-panel.js draws again after every load and every pick, so loading a sketch onto the board already shown drops the wires a person made on it. The new session is then told of the bench without them, and told twice: once from clearBench and once after view.posted is re-armed. The reviewer ran this under node; the call chain was read again. To change: keep the wires when the board drawn again is the same one with the same pads. Done when a test wires a part, reloads the running board and still sees the wire, and its pin in what is posted. It needs webui/static/board3d.js, which OH-161 claims.

**Note 2026-12-25:** Skipped by the OH-530 batch, not started: the fix is in webui/static/board3d.js (showBoard, clearBoard, clearBench), which OH-161 holds and is in progress. Take it once OH-161 is done. Restoring the wires from board3d-panel.js alone was looked at and left: connect() takes a pad by name, so it would lose the pad a person picked and every part-to-part wire, and clearBench would still post the empty bench first.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's (in progress), and webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py are OH-556's, so nothing but this ticket is claimed. The fix is being written and tested in a /tmp clone; its tests go in a new file, tests/webui/test_bench_redraw.py.

## Milestones

- [ ] A test wires a part, reloads the running board, and sees the same wires, with the wired pin in the one statement posted after the reload; it fails on the code before the change.
- [ ] A test wires the second pad of a name that several pads share, and a lead of one part to a lead of another, and sees both kept on those same ends after a redraw; it fails on the code before the change.
- [ ] A test draws another board, and the same board with other pads, and sees every wire dropped, as before the change.
- [ ] tests/webui passes with the change, or fails only where its base does.
- [ ] A reviewer who did not write the change approves it.
- [ ] The change is on origin/master.
