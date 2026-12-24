---
id: OH-541
title: A lost pins request on a board change leaves the old board's pin table up
status: in-progress
priority: P3
owner: worker/batch-oh-530
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
---

Found reviewing OH-512, and left over from it. In webui/static/board3d-panel.js, reload takes the old board off the canvas when the picker leaves it, but if the new board's pins request is lost it returns early, so the old board's pin table and note stay under the new pick until a state poll fetches again. A stopped board is not polled, so they stay until Step or Run. Before OH-512 they stayed for good. The same function has a second, smaller edge: an older reload of the same board that fails after a newer one succeeded still sets unfetched, which costs one extra redraw, and a redraw drops the bench's wires (OH-538). Both were read in the code, not run. Done when a lost request on a board change shows nothing of the old board, and a late failure does not undo a newer answer, each with a test. The fix is in webui/static/board3d-panel.js.
