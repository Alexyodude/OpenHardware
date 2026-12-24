---
id: OH-479
title: A board picked while the session runs another is painted with the other's levels
  and posts them back
status: in-progress
priority: P3
owner: worker/batch-oh-478
created: '2026-12-24'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
- tests/webui/test_board3d.py
---

Found in the review of OH-477. The picker does not stop the board clock, so after picking a board the session does not run, each state poll of the running board is still painted by pin name on the picked board (`levels` in webui/static/board3d-panel.js), solved, and posted with the picked board named. POST /api/board/drive answers 400 (`the bench was solved for ... and the session runs ...`), a console error for a bench nobody wired. A board that states input thresholds, such as the Adafruit Feather ESP32-C6, posts on any state that has one of its pins as an input; the last step of the first test in tests/webui/test_bench_board_change.py shows that post from a layout whose `read_levels` is false. Acceptance: a test shows a state poll posts nothing for a drawn board the session does not run.
