---
id: OH-556
title: A board that cannot be redrawn at start-up or on a picker change says nothing
status: open
priority: P3
created: '2026-12-25'
touches:
- webui/static/emulator.js
---

Found by OH-542's reviewer, read in the code and not run. webui/static/emulator.js calls window.boardPins?.reload().catch(() => {}) twice, once after the start-up board lookup and once in the board picker's change listener, so anything reload throws while drawing the board or filling the table is dropped there, as it was in the two retries OH-542 fixed in webui/static/board3d-panel.js. Done when such an error is logged, with a test.
