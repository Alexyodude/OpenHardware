---
id: OH-304
title: Two draws of one board while its mesh is in flight place the model twice
status: blocked
priority: P2
created: '2026-12-03'
touches:
- tests/webui/test_board3d_model_token.py
---

Found while taking OH-298. loadModel (webui/static/board3d.js) checks only that the board on screen has the same NAME as the one whose mesh it fetched (view.board.userData.board !== layout.board), and showBoard builds a new view.board group every time it runs. So when the panel's reload() draws the same board twice while that board's vendor mesh is still in flight -- reload runs after every load and every pick, unawaited -- both fetches pass the guard and both run placeModel on the newest group: two models in one board, or the first left behind when view.model is overwritten. Fix: let showBoard hand loadModel a token (the group it built, or a counter) and drop a mesh whose token is not the current one, instead of comparing names. A node test in tests/webui/test_board3d.py draws one board twice before the fetch resolves and asserts one model. board3d.js is held by OH-161 and tests/webui/test_board3d.py by OH-298 at filing; add them to touches when they are free, per rules/ticket-claims.md section 2.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: its fix needs webui/static/board3d.js, claimed by in-progress OH-161. Take it once OH-161 is done; tests/webui/test_board3d.py is unclaimed now.

**Note 2026-12-20:** Milestones (tickets.py has no milestone command, so they are kept here): 1. a node test in tests/webui/test_board3d_model_token.py draws one board twice before its mesh resolves and fails against board3d.js as it is (two models placed) -- landed as xfail(strict) because board3d.js is OH-161's; 2. the same test passes against a copy of webui/static with the token fix applied; 3. python tools/checkall.py and pytest tests/webui pass with the test in; 4. once OH-161 is done: the fix lands in board3d.js and the xfail marker comes off.

**Note 2026-12-20:** Test landed, fix waits for OH-161 (which claims webui/static/board3d.js; lending it is refused in auto mode, so the ticket waits rather than borrowing). tests/webui/test_board3d_model_token.py draws one board twice under node with both mesh fetches held, releases them in each order, and asserts one model placed and view.model among them; it is in its own file so this ticket does not also hold test_board3d.py. Seen red against board3d.js as it is: 2 models in both twice-drawn cases. It is xfail(strict=True), so pytest stays green now and fails as XPASS the moment the fix lands until the marker is taken off. THE FIX, proven in a temp copy of HEAD (new test XPASS, all 118 other test_board3d.py tests pass): in showBoard, 'loadModel(layout, model, view.board)'; signature 'async function loadModel(layout, model, board = view.board)' (the default keeps test_board3d.py's PLACEMENT_PROBE, which calls loadModel(layout, {file}) right after showBoard, working); guard 'if (!board || view.board !== board) return;' in place of the userData.board name compare. Then update the comment above 'view.board.userData.board = layout.board' in showBoard, which says that field is what drops a late mesh (it stays: the code near 'const board = view.board?.userData.board' still reads it), and remove the xfail marker and the 'Seen green' wording in the test's docstring.

**Note 2026-12-20:** The test imports its harness (PLACEMENT_HOOKS, one_triangle_glb, STATIC) from tests/webui/test_board3d.py by path, so renaming any of those there breaks test_board3d_model_token.py at import, loudly. Deslop pass: dropped the unused static= parameter (it existed only to aim the probe at the patched temp tree) and folded the fetched-count check into the one tuple assertion; re-seen xfail here and XPASS(strict) against the patched tree.

**Note 2026-12-27:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/board3d.js, and nothing new has been written on the ticket since 2026-12-20. The sweep rechecks it on 2027-01-03; if that is not what blocks it, add a note saying what does.
