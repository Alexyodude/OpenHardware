---
id: OH-508
title: A part set that changes while a wire is being drawn in the 3D wiring view leaves
  the drag holding the old pin
status: done
priority: P3
owner: worker/batch-oh-506
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found in the review of OH-501, in webui/static/scene3d.js. update() rebuilds the scene when the board, the pin map or the parts change. _build replaces anchors and pads and leaves this.drag as it was, so a drop after a rebuild mid-drag passes the old anchor, and the old pad if the wire was over one, to onConnect. Read in the code; not run, and how often the parts change under a held finger is not measured.

Needs: a rebuild during a drag ends it, joins nothing and gives the camera back. Done when a test rebuilds mid-drag, fails on the code before and passes after.

**Note 2026-12-25:** Fixed: a rebuild ends the drag before the pins and pads are replaced; nothing is joined. tests/webui/test_scene3d_drag.py, the rebuild test fails on the old scene3d.js. Reviewed (architect): approve. tools/checkall.py exit 0, three upstream-source checks SKIPPED on this machine.
