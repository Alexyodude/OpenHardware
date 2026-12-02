---
id: OH-262
title: EAGLE silkscreen curved wires and circles are counted and not drawn
status: in-progress
priority: P2
created: '2026-11-05'
touches:
- tools/eagle.py
- tests/rules/test_eagle.py
- tests/rules/test_import_board.py
---

OH-163 step 3 drew silkscreen lines, rects, KiCad arcs and filled polygons. An
EAGLE board's curved wires on its ink layers (21, 22) and its `<circle>`s there
are still counted -- curved wires as `arc`, on purpose since OH-235 -- and not
drawn: the Uno's DIP notches, Adafruit's rounded corners, everyone's pin-1 dots.

**Scope, narrowed when it was started (2026-12-03).** This ticket is the EAGLE
reader only, `tools/eagle.py`: a curved wire becomes the strokes `arc_points`
flattens it to, a ring circle a closed ring of strokes, and a filled circle or
a dot whose pen covers its centre a filled disc. The rest of the original
ticket needs `tools/compose_board_3d.py` and its tests, which OH-199 holds, or
`tools/kicad.py`, and is filed separately:

- EAGLE polygons with a curved edge (one OSHW gear per SparkFun board) -- the
  composer's test pins `{"polygon": 1}` for them.
- KiCad's unread silkscreen (circle, curve, bbox, dimension) and round stroke
  ends in `stroke_outline`.

## Milestones

- [ ] M1. A curved silkscreen wire is drawn as an unbroken chain of strokes on
  its arc, where its element puts it, on the face a mirror sends it to:
  `test_a_curved_silkscreen_wire_is_drawn_along_its_arc_where_its_element_puts_it`.
- [ ] M2. A ring circle is drawn as a closed ring of strokes, and a filled
  circle as a filled disc: `test_a_silkscreen_circle_is_a_ring_of_strokes_or_a_filled_disc`.
- [ ] M3. A dot -- a pen at least as wide as its radius -- is drawn as a disc
  of radius plus half its pen, with at least `CIRCLE_SEGMENTS` vertices, never
  a 4-point fill the composer would count as a Feather quad: same test.
- [ ] M4. No fetched EAGLE board leaves an `arc` or `circle` unread:
  `test_no_fetched_eagle_board_leaves_a_silkscreen_arc_or_circle_undrawn`.
- [ ] M5. The Uno's silkscreen counts are re-pinned to what is now drawn:
  `test_the_unos_silkscreen_is_gathered_into_strokes`.
- [ ] M6. `python tools/checkall.py` and bare `pytest` pass.

NOT MATCHED: EAGLE plots a wire with round ends, and the composer's
`stroke_outline` draws each stroke as the rectangle its pen sweeps, stopping at
its end points. A curved wire flattened to chords therefore leaves a small
wedge open on the outside of each joint. Round stroke ends are the composer's, and filed with the KiCad half.

**Note 2026-12-03:** Skipped by the batch-oh-230 run: it wants tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py, which OH-199 holds in progress, and it is bigger than a P3: KiCad and EAGLE shapes of several kinds, drawing some of which changes three composed boards. Split it before taking it.
