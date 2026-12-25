---
id: OH-559
title: A wire made again in the update that rebuilds the 3D view keeps its old colour
status: in-progress
priority: P3
owner: worker/batch-oh-554
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found by the final review of OH-539, which ran it on a copy. Wire a part pin, unwire it, pick a swatch, then hand Scene3D.update one model in which that pin is wired again and a part is added. The wire comes back in its old colour, not the picked one: the rebuild stores wiredTo from the new model (_build), so _refresh sees no change, and colourFor returns the colour it had stored. In the page this needs the wiring and the part or board change both to happen while the 2D view is up, since webui/static/app.js updates the scene only in the 3D view. A drag in the 3D view does not reach it. Done when the wiring last seen is compared across a rebuild, with a test.

**Note 2026-12-25:** The fix is in webui/static/scene3d.js and its test in tests/webui/test_scene3d_drag.py. OH-554 (open) claims both, so the claim check refuses them here and touches is empty. Claim them once OH-554 is done.
