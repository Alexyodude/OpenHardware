---
id: OH-556
title: A board that cannot be redrawn at start-up or on a picker change says nothing
status: in-progress
priority: P3
owner: worker/batch-oh-554
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
- tests/webui/test_board3d.py
---

Found by OH-542's reviewer, read in the code and not run. webui/static/emulator.js calls window.boardPins?.reload().catch(() => {}) twice, once after the start-up board lookup and once in the board picker's change listener, so anything reload throws while drawing the board or filling the table is dropped there, as it was in the two retries OH-542 fixed in webui/static/board3d-panel.js. Done when such an error is logged, with a test.

**Note 2026-12-25:** OH-536 (in progress) claims webui/static/emulator.js, so the claim check refuses it here and it is not in touches. The fix does not need it: webui/static/board3d-panel.js hands reload to that file in `window.boardPins`, and can log there what reload throws. The three other calls of `window.boardPins?.reload()` in emulator.js have no catch, so the browser already prints their errors; check that a fix in the panel neither hides those nor logs them twice.
