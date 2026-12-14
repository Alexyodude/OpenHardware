---
id: OH-282
title: contact().proud reads 0 for a node on or beyond a box's edge, its tube buried
  in both faces
status: done
priority: P3
created: '2026-12-03'
touches:
- webui/static/wires.js
- tests/webui/test_wires.py
---

Found 2026-12-03 under OH-251. proudOfBox in webui/static/wires.js measures a node against one face only, and only when the node lies strictly within the box's other two slabs. A node on or beyond an edge therefore reads proud 0, though its tube is buried in both faces that meet there. Measured with the box min [-6,0,-3], max [6,3.5,3] and a tube radius of 0.16. A node at (-6, 3.5, 0), exactly on the top -X edge, reads proud 0; its tube is half buried. A node at (-6.05, 3.55, 0), 0.05 off each face, reads 0; its tube reaches 0.11 into both. A node at (0, 3.55, 0) over the face reads 0.11. A lead draped over a box rests its corner node exactly there, so the probe undercounts the contact it was written to see. OH-251 hit this: its thickness test in test_wires.py moved its pins from +-14 to +-10 because the +-14 arch reached the face only by cutting the corner, and the probe could not see that. Fix: measure proud as the depth of the tube into the box, i.e. r minus the distance from the node to the box when that distance is below r. That covers faces, edges and corners alike. Test it with the three nodes above, asserting about 0.16, about 0.0893 (0.16 - 0.05*sqrt(2)) and 0.11.

It needs webui/static/wires.js and tests/webui/test_wires.py. It claims nothing yet, because no two open tickets may claim one file (rules/ticket-claims.md section 2), and the other ticket filed alongside it from OH-251 needs wires.js too. Claim the files with `tickets.py set --touch` when starting it.

**Note 2026-12-14:** Done. proudOfBox in webui/static/wires.js is now the radius less the node's distance to the box (the length of the per-axis gaps past it), one formula for a face, an edge and a corner; contact()'s proud line says so. New test test_a_tube_at_a_boxs_edge_reports_how_far_it_reaches_into_both_faces in tests/webui/test_wires.py, red against the old code (onTheEdge proud 0, expected 0.16), green after. Measured, box [-6,0,-3]-[6,3.5,3], tube 0.16: (-6,3.5,0) 0 -> 0.16; (-6.05,3.55,0) 0 -> 0.0893 (0.16 - 0.05*sqrt(2)); (0,3.55,0) 0.11 -> 0.11; a corner 0.05 off three faces 0.16 - 0.05*sqrt(3); 0.12 off two faces reads 0. Mutation run and restored: counting the y gap only fails the OH-132 test's beside assertion, which its docstring now records in place of the old other-two-slabs mutation. tests/webui/test_wires.py, test_wire_probe.py and test_board3d.py: 156 passed, 5 skipped.
