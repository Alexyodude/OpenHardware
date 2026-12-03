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
- tests/rules/test_compose_board_3d.py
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

- OH-305: EAGLE polygons with a curved edge (one OSHW gear per SparkFun
  board) -- the composer's test pins `{"polygon": 1}` for them.
- OH-306: KiCad's unread silkscreen (circle, curve, bbox, dimension) and round
  stroke ends in `stroke_outline`.

## Milestones

- [x] M1. A curved silkscreen wire is drawn as an unbroken chain of strokes on
  its arc, where its element puts it, on the face a mirror sends it to:
  `test_a_curved_silkscreen_wire_is_drawn_along_its_arc_where_its_element_puts_it`.
- [x] M2. A ring circle is drawn as a closed ring of strokes, and a filled
  circle as a filled disc: `test_a_silkscreen_circle_is_a_ring_of_strokes_or_a_filled_disc`.
- [x] M3. A dot -- a pen at least as wide as its radius -- is drawn as a disc
  of radius plus half its pen, with at least `CIRCLE_SEGMENTS` vertices, never
  a 4-point fill the composer would count as a Feather quad: same test.
- [x] M4. No fetched EAGLE board leaves an `arc` or `circle` unread:
  `test_no_fetched_eagle_board_leaves_a_silkscreen_arc_or_circle_undrawn`.
- [x] M5. The Uno's silkscreen counts are re-pinned to what is now drawn:
  `test_the_unos_silkscreen_is_gathered_into_strokes`.
- [x] M6. `python tools/checkall.py` and bare `pytest` pass, including the
  composer's `test_no_composed_boards_artwork_lies_in_a_hole_and_what_would_is_counted`
  with the Pro Micro's one new into-hole stroke pinned.

NOT MATCHED: EAGLE plots a wire with round ends, and the composer's
`stroke_outline` draws each stroke as the rectangle its pen sweeps, stopping at
its end points. A curved wire flattened to chords therefore leaves a small
wedge open on the outside of each joint. Round stroke ends are the composer's, and filed with the KiCad half.

**Note 2026-12-03:** Skipped by the batch-oh-230 run: it wants tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py, which OH-199 holds in progress, and it is bigger than a P3: KiCad and EAGLE shapes of several kinds, drawing some of which changes three composed boards. Split it before taking it.

**Note 2026-12-03:** Drawing the Pro Micro ESP32-C3's silkscreen circles puts
one stroke into the 0.650 mm peg hole of its USB-C socket J1 at (13.050,
28.115); the composer drops it, and `INTO_HOLES` in
`tests/rules/test_compose_board_3d.py` must say `{"ink": 1}` for that board. No
other composed board's into-hole count moves. That file is OH-199's until it
lands; its session agreed OH-262 takes it then, adds the entry and gives it
back. OH-250 and OH-277 wait on the same file.

**Note 2026-12-03:** 2026-12-03 07:35: Implementation, review fixes and the deslop pass are committed locally (da1a334, f56bfb4, c4dae67). Landing waits on OH-199 handing back tests/rules/test_compose_board_3d.py; OH-262 needs one INTO_HOLES line there for the Pro Micro's J1 peg hole, which the drawn arc crosses. I asked oh-199-2c when it will land.

**Note 2026-12-03:** M6 checked on this machine. Bare pytest gave 3196 passed, 470 skipped and 36 failed. Every failure is environmental and none comes from OH-262:
- 35 are cadquery-ocp's Python 3.14 build missing `TDF_LabelSequence`, `TopoDS.Face_s` and `Solid_s` (test_compose_board_3d, test_import_3d_model, and test_eagle's qt_py outline test).
- 1 is test_discover_boards' path-encoding test, which fails the same way without this change.

The composer's into-hole test passes with the Pro Micro's `{"ink": 1}`. checkall passed every row except two:
- **claims:** it compares against a stale local `master`; `python tools/check_ticket_claims.py --base origin/master` passes.
- **tests:** fails on the same 36 failures.

**Note 2026-12-03:** Landing came back: the rebase onto origin/master 68a8f20 was clean, and the tests gave 356 passed, 13 skipped and 27 failed. All 27 failures are cadquery-ocp's missing TDF_LabelSequence, Face_s and Solid_s (OH-315), and the composer's into-hole test passed. Plain check_ticket_claims exited 1 because it diffs against the stale local master, which this worktree must not move; with --base origin/master it passes (315 tickets). The next landing uses --base origin/master.
