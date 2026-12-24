---
id: OH-490
title: The bench's camera jumps when the finger drawing a wire lifts while another
  turns the board, and a mouse with a touch throws
status: in-progress
priority: P3
owner: worker/batch-oh-490
created: '2026-12-24'
touches:
- webui/static/vendor/OrbitControls.js
- tests/webui/test_orbit_pointers.py
- PROVENANCE.md
---

Found in OH-484, and there before its patch and after it. Both come from webui/static/vendor/OrbitControls.js losing count of its pointers, on the 3D bench drawn by webui/static/board3d.js.

1. One finger turns the board while another draws a wire. When the drawing finger lifts, the camera jumps, by about 12 units in the run made by OH-484's reviewer. OrbitControls is disabled while the wire is drawn, so it ignores the turning finger's moves, and it then carries on from the place it last saw that finger (cause read, not traced).
2. A mouse button is held to turn the board, a finger touches the screen, and the finger lifts. OrbitControls throws "Cannot read properties of undefined (reading 'x')" in `onPointerUp`, because it never records a position for a mouse. Reproduced under node with the vendored file alone, not in a browser.

Neither leaves a wire behind or stops the board turning later, as far as was seen. Needs: the board stays where it is when the drawing finger lifts, and the mouse-and-touch case throws nothing. Done when a test does each and fails on the code before. The first probably needs webui/static/board3d.js, which OH-161 claims now, so touches is empty; take it after OH-161 has given that file back and OH-475 and OH-484 have landed. The second is in the vendored file: look for a newer three.js that has it fixed before changing a vendor's copy.

**Note 2026-12-25:** Both parts are fixed in webui/static/vendor/OrbitControls.js, so board3d.js was not needed and OH-161 was not waited for. tests/webui/test_orbit_pointers.py: its three tests fail on the old file and pass now. In Chromium with real touch events on the XIAO-ESP32-C3-DIP bench, the turning finger's next 1px move after the drawing finger lifted took the camera 25.3 before and 0.2 after, and mouse plus touch threw twice before and nothing after. three.js 0.188.0 and its dev branch still have the fault. A new three.js needs the marked lines carried over (PROVENANCE.md).

**Note 2026-12-25:** Landing came back: check_licenses failed, the new test file had no SPDX header. The run before the commit passed because the checker reads tracked files only. Header added.
