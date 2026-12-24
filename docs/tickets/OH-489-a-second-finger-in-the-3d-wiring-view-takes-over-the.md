---
id: OH-489
title: A second finger in the 3D wiring view takes over the wire, and the first finger's
  drop joins the wrong pin
status: open
priority: P2
created: '2026-12-24'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found in OH-484, which fixes the same thing on the other bench. This is the "3D wiring" view of the PICSimLab bridge page (webui/static/app.js draws it with webui/static/scene3d.js). In `_bindPointer` a press on a part's pin sets `this.drag` without looking for a drag already running, and the move and lift handlers never look at which pointer the event came from. Run under node with the page's own handlers: pointer 7 presses pin A, pointer 8 presses pin B, and pointer 7 lifts over header pin 3. The page then joins B to pin 3, which is not the pin that finger pressed, A keeps its highlight, and pointer 8 is still captured. With one press, another pointer's move or lift drives the wire too. Two fingers on a touch screen would do it (reasoned, not tried on a device or in a browser). Needs: a press during a drag starts no second one, and only the pointer that began the drag moves or ends it. Done when a test with two pointer ids fails on the code before and passes after. The `isBystander` guard in OH-484's patch is the shape to copy; here `this.drag` has to be given its pointer's id first.
