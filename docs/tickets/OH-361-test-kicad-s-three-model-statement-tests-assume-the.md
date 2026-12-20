---
id: OH-361
title: test_kicad's three model-statement tests assume the five XIAO layouts and fail
  on a checkout holding only other KiCad boards
status: open
priority: P2
created: '2026-12-14'
---

Found by OH-313 (its item 5). tests/rules/test_kicad.py test_the_model_blocks_are_read_and_four_boards_of_five_carry_them, test_a_whole_xiao_board_is_never_a_usable_model_for_a_part_on_one and test_a_stated_model_never_silently_replaces_the_measured_correspondence count over _kicad_boards(), which is every fetched .kicad_pcb composition. Their docstrings and numbers are about Seeed's five XIAO layouts (third_party/seeed-pcb, fetched by compose_board_3d.py from files.seeedstudio.com), and they skip only when no KiCad layout at all is on disk. With the XIAO layouts absent and other KiCad boards fetched they fail instead of skipping: on the owner's Windows checkout with only the two Glyph boards, 'only 2 of 2 boards state any model at all', 'no whole-board alternate found at all' and 'only 0 stated models agree with CORRESPONDENCE; it was 17'. Reproduced 2026-12-14 in worktree wt-suite313 with every git-sparse source fetched (get_board_sources.py) and seeed-pcb absent: the second and third fail ('only 1 stated models agree'); the first passes only because seven non-XIAO boards now carry models. Fix: count over the XIAO layouts (spec.pcb_chip is not None) and skip naming the unfetched ones, as test_the_visible_alternate_on_the_half_hole_footprint_is_the_wrong_board already does for the RP2350. Not done under OH-313 because tests/rules/test_kicad.py is OH-261's (in progress); whoever takes this adds it with set --touch once OH-261 is done or lends it.

**Note 2026-12-20:** Skipped by the OH-359 batch 2026-12-20: tests/rules/test_kicad.py is OH-261's (in-progress). Back to P2; take it with set --touch once OH-261 is done.
