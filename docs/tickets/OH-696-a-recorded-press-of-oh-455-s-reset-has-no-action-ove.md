---
id: OH-696
title: A recorded press of OH-455's Reset has no action over it in the page's trace
status: open
priority: P3
created: '2026-12-29'
touches:
- webui/static/trace-seams.js
- tests/webui/test_board_reset.py
---

Found in the review of OH-695 on 2026-12-29. Wait for OH-455 to land: nothing here can be done before it.

`rules/latency-spans.md` §1 says a button that starts work has its function in `ACTIONS`, in webui/static/trace-seams.js, with the routes it asks. OH-455 gives the page `resetLoadedBoard`, which its Reset button runs for a loaded board, and its patch adds no such entry. OH-695 named the route, so a recording will show "request: reset the board" and the drawings, with no action that holds them. No test fails for this.

The entry cannot go in earlier: `timeThePage` throws for a function the page does not have. It was tried in a copy with the emulator.js of `oh-455-over-528` and of `oh-455-over-547`, and tests/webui/test_trace_seams.py gave 19 passed with each:

```js
  resetLoadedBoard: { title: "reset the board",
    asks: ["/api/board/reset"] },
```

tests/webui/test_board_reset.py is claimed here because it is OH-455's, which makes this wait for OH-455, and because its browser tests already press Reset.

Done when a test records a press of Reset on a loaded board and finds the request inside a "reset the board" action, and fails without the entry.

**Note 2026-12-30:** tests/webui/test_board_reset.py is on loan to OH-455, which adds the file; dropped from touches until OH-455 lands, and goes back then. The owner's stand-in allowed this on 2026-12-30. No session, branch or note showed anyone working on OH-696; OH-455's session made this loan, and nothing else here changed.

**Note 2026-12-30:** tests/webui/test_board_reset.py is back from OH-455, which landed (a989a3ae to afa06f1c), so `resetLoadedBoard` is on the page now and this ticket can go ahead.
