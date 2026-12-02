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

**Note 2026-12-03:** Handed out by MOI on 2026-12-03 and not taken; no code changed. All four files it needs are claimed by in-progress tickets: tools/kicad.py and tests/rules/test_kicad.py by OH-261, which is landing reader-side changes to tools/kicad.py now (two commits in worktree oh-261 not yet on master, 6621fc4 records its fourth landing bounce), and tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py by OH-199 (owner oh-199-worktree, taken 03:24 in de1bb53). Claiming any of them here would collide in check_ticket_claims (rules/ticket-claims.md §2). Take the SILK_UNREAD half once OH-261 is done and the round-stroke-end half once OH-199 is done; its done-when test against a vendor Gerber belongs in tests/rules/test_compose_board_3d.py, so it cannot land without that file either. MOI hands this out because OH-306 has no touches, and adding touches would collide while those two are open (same as OH-305 and OH-250). For whoever looks at OH-199: on 2026-12-03 no worktree on this machine is named oh-199 and none has commits or uncommitted edits to the composer or its test beyond origin/master, so its claim may be stale; that is for its owner or MOI to decide, not stolen here.
