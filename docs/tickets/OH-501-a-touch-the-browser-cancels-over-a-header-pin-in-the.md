---
id: OH-501
title: A touch the browser cancels over a header pin in the 3D wiring view is joined
  as if it were dropped there
status: in-progress
priority: P3
owner: worker/batch-oh-501
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found in OH-489. In the "3D wiring" view of the PICSimLab bridge page (webui/static/scene3d.js), `_bindPointer` binds one handler, `finish`, to both `pointerup` and `pointercancel`. A browser sends `pointercancel` when it takes a touch away from the page, so the person did not let go there. If the wire is over a header pin at that moment, `finish` joins it all the same. Seen in Chromium with a real `touchCancel`: a finger presses pin A, moves over header pin 3 and is cancelled, and A is joined to pin 3. It happens under node too, with the probe in tests/webui/test_scene3d_drag.py and the steps pointerdown 7 A, pointermove 7 P3, pointercancel 7 P3.

Needs: a cancelled drag drops the wire, gives the camera back and clears the highlight, and joins nothing. Done when a test with those steps fails on the code before and passes after.

webui/static/board3d.js binds `onPointerUp` to `pointercancel` in the same way, and by reading it would leave a cancelled wire on the terminal under it. That was not run. OH-161 claims that file, so if it proves true it is a ticket of its own.

Its test belongs in tests/webui/test_scene3d_drag.py.

**Note 2026-12-25:** Fixed: scene3d.js takes no pad from a pointercancel, so the drag ends as a drop on bare bench does. The new node test failed before (A joined to pin 3) and passes after; the full suite passes with the cores built. A sonnet architect review approved. Not rerun in Chromium.
