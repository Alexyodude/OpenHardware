---
id: OH-305
title: EAGLE silkscreen polygons with a curved edge are counted and not drawn
status: in-progress
priority: P2
owner: oh-303
created: '2026-12-03'
touches:
- tools/eagle.py
- tests/rules/test_eagle.py
- tests/rules/test_compose_board_3d.py
---

Split out of OH-262 (2026-12-03). An EAGLE silkscreen <polygon> with a curved edge -- a vertex carrying a `curve` attribute -- is counted as `polygon` by tools/eagle.py's _ink and not drawn. One per SparkFun board: the open-source-hardware gear on the Pro Micro ESP32-C3, the Qwiic Pocket ESP32-C6 and the Thing Plus ESP32-C6. The fix flattens each curved edge with eagle.arc_points, as OH-262 does for curved wires, and draws the result as a Fill.

Paths it will want, claimed when it is started rather than now because open tickets may not share a claim: tools/eagle.py and tests/rules/test_eagle.py (held by OH-262 until it lands); tests/rules/test_compose_board_3d.py, which pins {"polygon": 1} for those boards near line 3314 (held by OH-199).

Done when: no fetched EAGLE board leaves a `polygon` unread on its ink layers, and the composer's pin is moved to match.

**Note 2026-12-03:** Handed out by MOI on 2026-12-03 and not taken; no code changed. All three files it needs are claimed by in-progress tickets: tools/eagle.py and tests/rules/test_eagle.py by OH-262 (taken 05:55, 34b9bc2, narrowed to the EAGLE reader), and tests/rules/test_compose_board_3d.py, where the {"polygon": 1} pin lives, by OH-199 (owner oh-199-worktree). Claiming any of them here would collide in check_ticket_claims (rules/ticket-claims.md §2), and the guard refuses the write. Take this once OH-262 is done. It also waits for OH-199: drawing the polygon in eagle.py breaks the composer test that pins it as unread, so the two halves land together. MOI hands this out because OH-305 has no touches, and adding touches would collide while those two are open (same as OH-250).

**Note 2026-12-03:** Taken and set blocked: all three files the fix needs belong to in-progress tickets that are working in them today. tools/eagle.py and tests/rules/test_eagle.py belong to OH-262, which has uncommitted edits to both and already flattens curved ink wires with arc_points, so this fix goes on top of that work. tests/rules/test_compose_board_3d.py belongs to OH-199, which has two commits that have not landed. A survey of the fetched boards found exactly one curved ink polygon on each of three boards, all solid pours: LOGO3 (OSHW-LOGO-S, MR0) on SparkFun_Dev_ESP32_C3_MINI, LOGO2 (OSHW-LOGO-S) on Qwiic_Pocket_Dev_ESP32_C6, and LOGO3 (OSHW-LOGO-M, MR0) on Thing_Plus_ESP32_C6. A scratch prototype flattened each curved vertex's edge to the next vertex (taken cyclically) with arc_points, dropping each arc's last point. On those three boards it reads each gear as one valid simple polygon, with areas 3.678, 3.678 and 10.195 mm^2, and leaves no polygon unread.

**Note 2026-12-03:** Milestones. M1: a polygon with a curved vertex is read as a Fill of its flattened edges, the closing edge included, placed through its element and mirrored with it; a new test in tests/rules/test_eagle.py fails on the old reader. M2: no fetched EAGLE board leaves a polygon unread on its ink layers; a fetched-board test in tests/rules/test_eagle.py checks it, alongside OH-262's arc and circle test. M3: test_an_eagle_silkscreen_polygon_is_read_as_a_fill_where_its_element_puts_it pins {'polygon': 2} plus the flattened fills, and test_every_filled_polygon_of_ink_is_filled_to_its_own_area passes with any changed pins justified. M4: pytest and python tools/checkall.py pass. Unblocks when OH-262 and OH-199 are done (or lend those files); claim them then with tickets set --touch.

**Note 2026-12-03:** Drafted while blocked, outside the repo, against OH-262's da1a334 with the fill change applied: the M1 test (a curved edge, a curved closing edge, a refused curve and a hatch) and the M2 fetched-board test each pass with the change and fail without it (SparkFun_Dev_ESP32_C3_MINI.brd counts a polygon); the composer pin moves to {"polygon": 2} with the two curved fills checked by their ends; test_every_filled_polygon_of_ink_is_filled_to_its_own_area passes unchanged, so its crossing counts stay as pinned. Nothing in the repo is edited until OH-262 and OH-199 let go of the files.

**Note 2026-12-03:** lends tests/rules/test_compose_board_3d.py to OH-248 for its landing; dropped from touches until OH-248 is done. OH-305's edit there (the polygon pin near line 3294) does not overlap OH-248's table entries. Lent at oh-303-d1's request, committed by OH-248's session.

**Note 2026-12-03:** tests/rules/test_compose_board_3d.py back from OH-248, which landed in 731dd5e.

**Note 2026-12-03:** M1, M2 and M3 checked on the fix commit (first made as a13fd84). M1: test_a_curved_silkscreen_polygon_is_filled_along_its_arcs_where_its_element_puts_it, and M2: test_no_fetched_eagle_board_leaves_a_silkscreen_polygon_unread, each failed on the old reader (M2 on SparkFun_Dev_ESP32_C3_MINI.brd, {'polygon': 1}) and pass now. M3: the composer pin is {'polygon': 2} plus the two flattened fills; test_every_filled_polygon_of_ink_is_filled_to_its_own_area passes unchanged. pytest -k 'polygon or fill' over test_eagle and test_compose_board_3d: 20 passed. The full run of test_eagle, test_import_board and test_compose_board_3d: 354 passed, 27 failed, 17 skipped. All 27 are the installed cadquery-ocp missing TDF_LabelSequence, TopoDS.Face_s or Solid_s (OH-315), the same 27 OH-262 saw. M4 (checkall) waits for OH-248 to hand test_compose_board_3d.py back.

**Note 2026-12-03:** An opus critic approved the fix, with no critical or major findings. It reproduced M1 and M2 failing on the old reader, and M1 failing on a flipped sign, a dropped closing edge and the curve read as the arriving edge. Each of those conventions makes all three SparkFun gears cross themselves; the committed one makes none cross. Fixed from its minor findings: the fill comment now gives that gear evidence as the source of the convention; silk_fills says solid polygons; the fetched-board test also asserts that a curved ink polygon exists, so it cannot pass with nothing to check (it finds 3). Left as they are: a non-numeric curve raises and a zero-length curved edge counts the polygon unread, both as a curved wire already behaves, and no fetched board has either. Deslop: the test's own area helper is replaced by compose.signed_area.

**Note 2026-12-03:** M4 ticked: no full-suite failure is OH-305's. Full pytest at cd67b63: 224 failed, all stale core DLL AbiErrors (riscv32/cortexm0, with RemoteDisconnected from servers on them), cadquery-ocp (OH-315), or failing identically with origin/master's eagle.py (OH-313/314/322). test_eagle.py + test_compose_board_3d.py: 27 failed / 354 passed, all 27 in import_3d_model's OCP calls. check_ticket_claims --base origin/master: OK. Each milestone re-verified by a separate architect pass.
