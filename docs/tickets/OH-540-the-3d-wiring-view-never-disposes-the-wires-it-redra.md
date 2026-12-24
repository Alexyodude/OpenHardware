---
id: OH-540
title: The 3D wiring view never disposes the wires it redraws
status: in-progress
priority: P3
owner: worker/batch-oh-530
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found reviewing OH-519. _drawWires in webui/static/scene3d.js empties the wires group with this.wires.clear() and builds a TubeGeometry, a SphereGeometry and a material again for each wire. Nothing in the file disposes the old ones, and three.js keeps their GPU buffers until dispose is called. It redraws on every pointer move of a drag, so the buffers pile up for as long as the page is open. Read in the code, not measured in a browser. Done when the geometries and materials of the wires removed are disposed, shown by a test. The fix is in webui/static/scene3d.js.
