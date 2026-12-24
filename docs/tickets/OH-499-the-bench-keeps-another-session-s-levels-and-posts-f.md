---
id: OH-499
title: The bench keeps another session's levels and posts for the drawn board after
  the session moves away
status: in-progress
priority: P2
owner: worker/oh-499
created: '2026-12-25'
---

Found in OH-485's design review, then reproduced by running board3d-panel.js and board3d.js under node with the harness of tests/webui/test_bench_board_change.py. Since OH-485 the panel paints only a state that names the drawn board, but the levels painted before the session moved to another board stay on the drawn pads, and the bench goes on being solved and posted from them. Seen with the Adafruit Feather ESP32-C6 drawn and the session then moved to the Arduino Uno: (1) wiring a resistor from A0 to GND posts A0 low in the Feather's name; (2) with that resistor wired, picking the Uno in the page posts A0 open in the Feather's name, because showBoard calls clearBoard and so clearBench before it sets view.posted to null; (3) with it wired, when the session comes back to the Feather without this page redrawing, nothing is posted, because view.posted still holds the old statement, so a session loaded afresh is never told what the bench drives. The server refuses the first two with a 400 (OH-479), which the bench note then shows. A fix would have the panel tell the renderer that the session has left the drawn board, so that it posts nothing until it is back and then states the bench once. Do not blank the pads with setLevels({}): that solves the bench again and posts (read, not run). The likely files are webui/static/board3d.js, which OH-161 claims, and webui/static/board3d-panel.js. Done when tests show that the first two post nothing and the third posts the bench once.

**Note 2026-12-25:** Waits for OH-161: the fix needs webui/static/board3d.js, which OH-161 (in progress) claims, so the claim check refuses it in this ticket's touches. Add it with `tickets.py set OH-499 --touch` once OH-161 is done.

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's, and webui/static/board3d-panel.js and tests/webui/test_bench_board_change.py are OH-485's (in progress), so nothing but this ticket is claimed. The fix is being written and tested in a /tmp clone, on top of OH-485's commit.

## Milestones

- [ ] A test wires a resistor from A0 to GND on the drawn board after the session moved to another, and sees nothing posted; it fails on the code before the change.
- [ ] A test picks the other board in the page with that resistor wired, and sees nothing posted for the board that was left; it fails on the code before the change.
- [ ] A test brings the session back to the drawn board without a redraw, and sees the bench posted exactly once over several state polls; it fails on the code before the change.
- [ ] tests/webui passes with the change, or fails only where its base does.
- [ ] An opus reviewer who did not write the change approves it.
- [ ] The change is on origin/master.
