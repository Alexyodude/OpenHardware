---
id: OH-526
title: No test hears the 3D bench canvas's own pointer listeners, so one can be taken
  out and nothing fails
status: done
priority: P3
owner: worker/batch-oh-524
created: '2026-12-25'
touches:
- tests/webui/test_board3d.py
---

Found in the review of OH-507. webui/static/board3d.js adds onPointerDown, onPointerMove and onPointerUp to the canvas in its set-up, and the DRAG probe in tests/webui/test_bench_drive.py calls those handlers itself on a canvas put in after it. Measured with OH-507's change in place: taking the pointercancel listener out passes every test in that file, while in Chromium a cancelled touch then leaves the wire being drawn and the camera stopped.

Needs: a test that fails when the pointerdown, pointermove, pointerup or pointercancel listener is taken out, or when pointerdown stops being heard in the capture phase. tests/webui/test_board3d.py already holds pointerleave by reading the source for its line, which may be enough here. Done when each of those five changes to board3d.js fails a test.

OH-161 claims tests/webui/test_bench_drive.py and webui/static/board3d.js now, so touches is empty and this waits for it. The change goes in the first of them, and OH-475, OH-484 and OH-507 change the same probe, so this comes after them.

**Note 2026-12-25:** Added test_the_canvas_hands_each_pointer_event_to_its_handler to tests/webui/test_board3d.py, a source-level test like the pointerleave one, so OH-161's test_bench_drive.py is not needed. Measured on a copy under /tmp: removing each of the pointerdown, pointermove, pointerup and pointercancel lines, and dropping pointerdown's capture argument, each fail it; it passes on the current board3d.js and on oh-507-owner's. It holds that the lines are there, not that the browser delivers the events.

**Note 2026-12-25:** A separate architect agent (sonnet) reviewed the test and approved it, after rejecting a first docstring that named a test which is not on master. Ralph's own approval record is missing: ralph closeout refused, as it does under other MOI workers.
