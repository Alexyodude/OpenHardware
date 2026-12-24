---
id: OH-499
title: The bench keeps another session's levels and posts for the drawn board after
  the session moves away
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-485's design review, then reproduced by running board3d-panel.js and board3d.js under node with the harness of tests/webui/test_bench_board_change.py. Since OH-485 the panel paints only a state that names the drawn board, but the levels painted before the session moved to another board stay on the drawn pads, and the bench goes on being solved and posted from them. Seen with the Adafruit Feather ESP32-C6 drawn and the session then moved to the Arduino Uno: (1) wiring a resistor from A0 to GND posts A0 low in the Feather's name; (2) with that resistor wired, picking the Uno in the page posts A0 open in the Feather's name, because showBoard calls clearBoard and so clearBench before it sets view.posted to null; (3) with it wired, when the session comes back to the Feather without this page redrawing, nothing is posted, because view.posted still holds the old statement, so a session loaded afresh is never told what the bench drives. The server refuses the first two with a 400 (OH-479), which the bench note then shows. A fix would have the panel tell the renderer that the session has left the drawn board, so that it posts nothing until it is back and then states the bench once. Do not blank the pads with setLevels({}): that solves the bench again and posts (read, not run). The likely files are webui/static/board3d.js, which OH-161 claims, and webui/static/board3d-panel.js. Done when tests show that the first two post nothing and the third posts the bench once.

**Note 2026-12-25:** Waits for OH-161: the fix needs webui/static/board3d.js, which OH-161 (in progress) claims, so the claim check refuses it in this ticket's touches. Add it with `tickets.py set OH-499 --touch` once OH-161 is done.
