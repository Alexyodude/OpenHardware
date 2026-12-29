---
id: OH-697
title: The status chip says running while the board the panes show has stopped or
  faulted
status: open
priority: P2
created: '2026-12-29'
---

With a board loaded, `#status` in "Inside the processor" keeps the 8086 session's word. `renderStatus` in webui/static/emulator.js is its only writer and draws the 8086 only, so it reads "running" (or "ready") beside `#machine` naming the board, whatever `state.status` of GET /api/board/state says.

Seen 2026-12-29 in Chromium while checking OH-302: XIAO-RP2040-DIP with a faked host fault, `#board-report` "... and faulted: reading the UART's output faulted on the host ..." and `#status` "running".

DONE WHEN the chip gives the drawn board's own status after a load, a run tick and a step, gives the 8086's again when it takes the panes, and a test fails on today's page.

**Claims nothing yet.** The fix needs `webui/static/emulator.js`, which OH-302 holds until it is done, and the queued patches of OH-511 to OH-667 are written over that file: see their tickets for the order.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
