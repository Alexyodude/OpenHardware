---
id: OH-306
title: KiCad silkscreen circles, curves, bboxes and dimensions are not drawn, and
  stroke ends are square
status: open
priority: P2
created: '2026-12-03'
---

Split out of OH-262 (2026-12-03). KiCad silkscreen shapes in tools/kicad.py's SILK_UNREAD -- circle, curve (bezier), bbox, and dimension (a dimension's leader, arrow and text frame) -- are counted and not drawn, as compose_board_3d.py --check prints per board by kind.

NOT MATCHED, in the composer: KiCad and EAGLE both plot a stroke with round ends, and stroke_outline in tools/compose_board_3d.py draws each stroke as the rectangle its pen sweeps, stopping at its end points. A chain of short strokes -- a flattened arc, since OH-262 an EAGLE curved wire or ring circle -- therefore leaves a small wedge open on the outside of each joint.

Paths it will want, claimed when it is started rather than now: tools/kicad.py, tests/rules/test_kicad.py, tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py (the last two held by OH-199).

Done when: SILK_UNREAD is empty or each remaining kind is a stated decision, and a stroke's end is drawn round, held to a vendor's silkscreen Gerber.
