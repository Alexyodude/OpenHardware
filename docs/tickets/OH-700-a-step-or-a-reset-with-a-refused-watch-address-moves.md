---
id: OH-700
title: A step or a reset with a refused watch address moves the board and leaves the
  page as it was
status: open
priority: P3
created: '2026-12-30'
---

Load a board, type `zz` in the watch box and press Step. The board retires an instruction, but the page goes on showing the registers, memory and count from before, with only "invalid literal for int() with base 0: 'zz'" as the reason. The error reads as if the step had been refused.

Found on 2026-12-30 by the review of OH-455, in Chromium against the real server on master at 24fb8163: after Step the server's `retired` was 1 and the page was unchanged. The Reset button that OH-455 adds does the same.

Two places act first and read the watch second:

- `stepLoadedBoard` in webui/static/emulator.js posts `/api/board/run`, then reads `boardStateUrl()`, whose `at`, `len` and `words` come from the watch box.
- `/api/board/step` in webui/emulator_server.py runs, then `_board_state` parses the query. OH-455's `/api/board/reset` is written the same way.

What to do: since OH-511 a load draws the board without the watch when the watch is refused (`drawLoadedBoard`), and Step and Reset can do the same. In the server, the query can be parsed before the board is moved, so that a refusal means nothing happened.

Clearing the box and pressing again puts it right, hence P3. webui/static/emulator.js and webui/emulator_server.py are claimed by other tickets (OH-660 and OH-161 at the time of filing), so this ticket claims neither yet.

Done when a page test presses Step, and Reset if OH-455 is in, with a refused address in the watch box, and the page shows the count the server has beside the refusal; the test fails on the source above.
