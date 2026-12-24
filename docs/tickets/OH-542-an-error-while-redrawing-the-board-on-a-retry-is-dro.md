---
id: OH-542
title: An error while redrawing the board on a retry is dropped without a word
status: in-progress
priority: P3
owner: worker/batch-oh-530
created: '2026-12-25'
touches:
- webui/static/board3d-panel.js
- tests/webui/test_bench_board_change.py
---

Found in the clean-up pass over OH-512. webui/static/board3d-panel.js calls reload().catch(() => {}) in two places in levels, the retry added by OH-512 and the older one after a load whose state fetch failed. reload logs a failed pins fetch itself, but anything it throws after that, while drawing the board or filling the table, is thrown away, so a broken redraw leaves no sign in the console. Read in the code, not run. Done when such an error is logged, with a test. The fix is in webui/static/board3d-panel.js.
