---
id: OH-698
title: The serial panel says the board has no UART when reading its UART faulted on
  the host
status: open
priority: P3
created: '2026-12-29'
---

Since OH-230 a host fault reading the UART answers `uart: {present: false, note: <why>}`, and `renderBoardConsole` in webui/static/emulator.js writes "no UART in this board description" into `#board-console-note` for every `present: false`. The board has one; the read of it failed. It also replaces what the program had printed.

Seen 2026-12-29 in Chromium while checking OH-302: XIAO-RP2040-DIP, `webui.api.uart_view` made to raise OSError during a run. The note read "no UART in this board description" over the pane's "reading the UART's output faulted on the host: ...". Since OH-302 the fault is also listed over the panes in `#board-faults`.

DONE WHEN the note says the UART could not be read where `state.faults` has a `uart` entry, still says there is none where there is none, and a test fails on today's page.

**Claims nothing yet.** The fix needs `webui/static/emulator.js`, which OH-302 holds until it is done.
