---
id: OH-304
title: Two draws of one board while its mesh is in flight place the model twice
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/webui/test_board3d_model_token.py
---

Found while taking OH-298. loadModel (webui/static/board3d.js) checks only that the board on screen has the same NAME as the one whose mesh it fetched (view.board.userData.board !== layout.board), and showBoard builds a new view.board group every time it runs. So when the panel's reload() draws the same board twice while that board's vendor mesh is still in flight -- reload runs after every load and every pick, unawaited -- both fetches pass the guard and both run placeModel on the newest group: two models in one board, or the first left behind when view.model is overwritten. Fix: let showBoard hand loadModel a token (the group it built, or a counter) and drop a mesh whose token is not the current one, instead of comparing names. A node test in tests/webui/test_board3d.py draws one board twice before the fetch resolves and asserts one model. board3d.js is held by OH-161 and tests/webui/test_board3d.py by OH-298 at filing; add them to touches when they are free, per rules/ticket-claims.md section 2.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: its fix needs webui/static/board3d.js, claimed by in-progress OH-161. Take it once OH-161 is done; tests/webui/test_board3d.py is unclaimed now.

**Note 2026-12-20:** Milestones (tickets.py has no milestone command, so they are kept here): 1. a node test in tests/webui/test_board3d_model_token.py draws one board twice before its mesh resolves and fails against board3d.js as it is (two models placed) -- landed as xfail(strict) because board3d.js is OH-161's; 2. the same test passes against a copy of webui/static with the token fix applied; 3. python tools/checkall.py and pytest tests/webui pass with the test in; 4. once OH-161 is done: the fix lands in board3d.js and the xfail marker comes off.
