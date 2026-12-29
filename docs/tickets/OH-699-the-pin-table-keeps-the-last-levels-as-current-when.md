---
id: OH-699
title: The pin table keeps the last levels as current when the pins could not be read
status: open
priority: P3
created: '2026-12-29'
---

When reading the pins faults on the host, GET /api/board/state answers `pins: null` with a `pins` entry in `faults` (OH-230). `levels` in webui/static/board3d-panel.js skips its repaint on that, so the table and the 3D board keep the levels of the last good read with nothing on them to say so.

Seen 2026-12-29 in Chromium while checking OH-302: XIAO-RP2040-DIP, `webui.api.pin_levels` made to raise OSError during a run. `#board-pins-rows` and `#board-pins-note` ("12 of 15 pads answerable") were as before. Since OH-302 the fault is listed over the panes in `#board-faults`, in another part of the page.

DONE WHEN the pin panel says its levels could not be read while they could not, stops saying so after a good read, and a test fails on today's page.

**Claims nothing yet.** The fix needs `webui/static/board3d-panel.js`; check `tickets.py owner` and the queued patches over it (OH-475, OH-484, OH-507, OH-490, OH-526) first.
