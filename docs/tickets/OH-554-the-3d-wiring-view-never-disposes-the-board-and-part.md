---
id: OH-554
title: The 3D wiring view never disposes the board and parts a rebuild replaces
status: in-progress
priority: P3
owner: worker/batch-oh-554
created: '2026-12-25'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found reviewing OH-540, which disposes the wires only. _build in webui/static/scene3d.js takes every child of the world group but the wires out with this.world.remove and disposes none of their geometries, materials or textures, and three.js keeps their GPU buffers until dispose is called. It rebuilds whenever the board, the pin map or the parts change. Read in the code, not measured in a browser. Done when what a rebuild removes is disposed, without disposing anything the new scene still uses, shown by a test. The fix is in webui/static/scene3d.js.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Landing came back: after the rebase brought in OH-470, tests/rules/test_build_core.py found the worktree's libavr.so older than core/avr/cpu.cc (OH-264). The cores were rebuilt with tools/build_core.py; the change itself was not at fault.
