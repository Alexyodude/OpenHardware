---
id: OH-702
title: A sample whose first state is refused leaves the board's registers under the
  8086's name
status: open
priority: P3
created: '2026-12-30'
---

Found by OH-697's reviewer by reading, and reproduced on 2026-12-30 with the page's own functions under node (the stub of tests/webui/test_board_page_faults.py).

With a board loaded, load a sample and have the /api/state fetched after /api/load refused. `loadSelected` in webui/static/emulator.js has called `showMachine("i8086")` by then, and only `refresh` draws the 8086's own state. So `#machine` says i8086 while the registers, the pc and the status chip are still the board's, until the next 8086 state that arrives. The refusal does reach the page. The registers and the pc did this before OH-697; the chip then held an older word of the 8086's instead.

The fix needs webui/static/emulator.js, which other open tickets wait for in turn. No claim is made here, because the claim check allows a file one open ticket.

Done when a test loads a sample over a board with that state refused, finds nothing of the board's under the 8086's name, and fails on today's page.
