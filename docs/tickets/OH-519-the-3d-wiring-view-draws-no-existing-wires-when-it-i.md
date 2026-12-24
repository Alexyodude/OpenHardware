---
id: OH-519
title: The 3D wiring view draws no existing wires when it is built, and keeps a removed
  part's
status: done
priority: P3
owner: worker/batch-oh-512
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Scene3D._build (webui/static/scene3d.js) keeps the wires group and creates each anchor already holding wiredTo, so the _refresh that follows sees no change and never calls _drawWires. Two results, both reproduced under node with the real Scene3D, a one-pad pinmap and one drawable part wired to that pad: after the first update() the scene holds 0 wires (1 after calling _drawWires by hand), and after an update() without that part it holds 0 anchors and still 1 wire. So opening the 3D view shows no wire until some connection changes, and a removed part's jumper stays on the bench. Likely fix: draw the wires at the end of a rebuild. The same function also leaves this.selected pointing at a replaced pin, so a colour picked after a part is removed can recolour whichever pin now has that index and label (read, not run); clear it there. Found while reviewing OH-508.

**Note 2026-12-25:** Fixed on 2026-12-25 by the batch of OH-512: Scene3D._build ends by clearing this.selected and drawing the wires. test_a_rebuild_draws_the_wires_of_the_new_pins in tests/webui/test_scene3d_drag.py fails without either line. Run under node, not in a browser.

**Note 2026-12-25:** Landed on 2026-12-25; tests/webui passed after the rebase. No reviewer had read the change when it landed.
