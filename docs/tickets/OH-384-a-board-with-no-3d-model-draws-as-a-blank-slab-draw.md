---
id: OH-384
title: 'A board with no 3D model draws as a blank slab: draw each pad as a flat, named
  mark that carries its state'
status: done
priority: P1
created: '2026-12-24'
touches:
- webui/static/board3d.js
- webui/static/pad-labels.js
- tools/build_site.py
- tests/webui/test_board3d.py
- tests/webui/test_pad_labels.py
- tests/webui/test_bench_drive.py
- tests/webui/test_board_led.py
---

Seen on the live site, sim.haas-lab.com, 2026-12-24: XIAO-ESP32-C3-SMD and Arduino Uno both draw as plain white slabs. The hosted build carries no models, so this is every board there. OH-95 stopped drawing the pad cylinders at the owner's request (wires should use the real pins) and decided no cylinder on a footprint board either, leaving pad geometry for the footprint as 'a different ticket'. This is that ticket.

Wanted: on a board with no model, each pad is a FLAT mark on the board's face (the underside's on the underside) at the vendor's position, with its label beside it, in the pad's state colour. Not a cylinder, and nothing drawn once a model is placed. The board files record positions and no pad sizes, so every mark on a face is the same size. No caption says so: OH-168 removed the caption under the board at the owner's request.

Verify: in a real browser, a board with no model shows its marks and labels in both themes, a running blink changes D-pin marks, a wire still starts from a pad, and a board whose model loads shows none of the marks.

**Note 2026-12-24:** landed in d7488b4. Affected suites pass (bench_drive, board_led, board3d, pad_labels, site_build); the full run's other 4 failures were vendor files missing from the worktree. Not yet on sim.haas-lab.com: that needs a 0.1.1 release. board3d.js and test_bench_drive.py go back to OH-161.
