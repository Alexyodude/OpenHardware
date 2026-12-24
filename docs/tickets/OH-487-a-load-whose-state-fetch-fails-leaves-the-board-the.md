---
id: OH-487
title: A load whose state fetch fails leaves the board the session runs unpainted
status: in-progress
priority: P3
owner: worker/batch-oh-485
created: '2026-12-24'
---

Found in OH-479's review. levels() in webui/static/board3d-panel.js paints nothing while the layout's read_levels is false, and only reload() sets it again. The three load paths in webui/static/emulator.js call window.boardPins.reload() only after renderBoardState(await api(boardStateUrl())) succeeds. So: pick a board that is not loaded, type 0x20000000 0x20000004 (a space, no comma) in the watch box, press Load, put the watch box right and press Run. The session then runs the drawn board, and the panel neither paints it nor posts its bench until the picker changes or the page reloads. Before OH-479 it did both. The reviewer confirmed the ValueError from _board_state by a call, and the 400 and the control flow by reading; the whole sequence was not run in a page. Done when a test shows that after a load whose state fetch fails, a later state poll paints the loaded board, and fails on the code before. Calling reload() whether or not the state fetch succeeds would do it. OH-485 is the other direction of the same cached answer, and a fix there that has the state name its board would close both.

**Note 2026-12-24:** Waits for OH-161: the fix needs webui/static/emulator.js, which OH-161 (in-progress) claims, so the claim check refuses it here. Add it with tickets.py set OH-487 --touch once OH-161 is done.
