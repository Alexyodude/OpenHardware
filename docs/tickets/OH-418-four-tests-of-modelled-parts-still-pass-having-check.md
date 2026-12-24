---
id: OH-418
title: Four tests of modelled parts still pass having checked nothing where no board
  file is fetched
status: in-progress
priority: P3
owner: oh-418-worker
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
---

In `tests/rules/test_compose_board_3d.py`, `test_every_modelled_slab_agrees_with_the_outline_the_vendor_drew`, `test_the_modelled_receptacle_is_the_length_the_vendor_states`, `test_the_receptacles_contacts_are_named_by_the_standard` and `test_the_receptacle_faces_the_way_its_own_tails_say` each `continue` past a part whose board file is absent, so with nothing fetched they pass having asserted nothing. Each should check what is there and then skip naming the absent files, as `test_rounding_the_shell_did_not_move_the_part` does since OH-411. Seen in OH-411's review.

Done when each of the four skips by name with a board file absent, and a test needing nothing fetched fails without that.
