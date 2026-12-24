---
id: OH-539
title: The 3D wiring view's colour picker does not colour new wires
status: open
priority: P3
created: '2026-12-25'
---

Found reviewing OH-519. setWireColour in webui/static/scene3d.js says in its docstring that the colour is used for new wires. It stores it in nextColour, but only the ghost wire drawn during a drag reads that: colourFor, which colours every finished wire, ignores it. So a person picks a swatch, drags a wire in that colour, and on release it takes another. Read in the code, not run in a browser. Done when a wire made after a swatch is picked keeps that colour through a redraw, with a test. The fix is in webui/static/scene3d.js.
