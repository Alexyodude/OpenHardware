---
id: OH-361
title: test_kicad's three model-statement tests assume the five XIAO layouts and fail
  on a checkout holding only other KiCad boards
status: blocked
priority: P2
created: '2026-12-14'
---

Found by OH-313 (its item 5). tests/rules/test_kicad.py test_the_model_blocks_are_read_and_four_boards_of_five_carry_them, test_a_whole_xiao_board_is_never_a_usable_model_for_a_part_on_one and test_a_stated_model_never_silently_replaces_the_measured_correspondence count over _kicad_boards(), which is every fetched .kicad_pcb composition. Their docstrings and numbers are about Seeed's five XIAO layouts (third_party/seeed-pcb, fetched by compose_board_3d.py from files.seeedstudio.com), and they skip only when no KiCad layout at all is on disk. With the XIAO layouts absent and other KiCad boards fetched they fail instead of skipping: on the owner's Windows checkout with only the two Glyph boards, 'only 2 of 2 boards state any model at all', 'no whole-board alternate found at all' and 'only 0 stated models agree with CORRESPONDENCE; it was 17'. Reproduced 2026-12-14 in worktree wt-suite313 with every git-sparse source fetched (get_board_sources.py) and seeed-pcb absent: the second and third fail ('only 1 stated models agree'); the first passes only because seven non-XIAO boards now carry models. Fix: count over the XIAO layouts (spec.pcb_chip is not None) and skip naming the unfetched ones, as test_the_visible_alternate_on_the_half_hole_footprint_is_the_wrong_board already does for the RP2350. Not done under OH-313 because tests/rules/test_kicad.py is OH-261's (in progress); whoever takes this adds it with set --touch once OH-261 is done or lends it.

**Note 2026-12-20:** Skipped by the OH-359 batch 2026-12-20: tests/rules/test_kicad.py is OH-261's (in-progress). Back to P2; take it with set --touch once OH-261 is done.

**Note 2026-12-20:** Not taken a second time, 2026-12-20: the whole fix is in tests/rules/test_kicad.py, which OH-261 claims in-progress, and adding it here with set --touch would make two open tickets claim one file (rules/ticket-claims.md §2). OH-261 is not idle work: its worktree oh-261 holds an unlanded branch (tip 6621fc4, 3 Dec) adding three tests and one import to test_kicad.py, and its fourth landing stopped when the auto-mode classifier refused the push retry, so that push waits for the owner. That diff does not touch the three tests named above, so this fix will not conflict with it textually; only the claim holds it. Its child ids OH-310..OH-314 have since been taken on origin/master by other tickets (OH-313 among them), so it must be renumbered before it lands. Set blocked: unblock by landing OH-261 (owner), or by the owner lending test_kicad.py to this ticket; then set this open and take it with set --touch tests/rules/test_kicad.py.

**Note 2026-12-20:** Waiting on OH-261, per MOI's blocked sweep: MOI's decider chose to wait (OH-261 claims tests/rules/test_kicad.py, and two open tickets may not claim one file (rules/ticket-claims.md §2); OH-261's refused push is the owner's to land, so this ticket waits for it to finish instead of taking a lent file). The sweep reopens it once OH-261 is done.

**Note 2026-12-27:** Waiting on OH-261, per MOI's blocked sweep: MOI's decider chose to wait (re-dated by the sweep: OH-261 still open on 2026-12-27). The sweep reopens it once OH-261 is done, and rechecks it on 2027-01-03.

**Note 2027-01-03:** Waiting on the owner, per MOI's blocked sweep: Close this, or say in a note what it waits on and tick this item to hand it back: it waits on OH-261. MOI's blocked sweep first noted it on 2026-12-20, and its rechecks found no change. It is on the To do list as blocked-openhardware-64049d-OH-361; ticking it done there reopens this ticket.
