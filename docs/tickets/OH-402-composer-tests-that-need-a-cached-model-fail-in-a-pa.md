---
id: OH-402
title: Composer tests that need a cached model fail in a partly fetched checkout instead
  of skipping by name
status: in-progress
priority: P3
owner: batch-oh-399-worktree
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
- docs/tickets/OH-402-*
---

Found by the review of OH-397. In `tests/rules/test_compose_board_3d.py`, some tests check only that the board file is there (and OpenCASCADE is installed) and then call `compose.component_mesh`, which downloads a model that is not cached. Since OH-397 a fixture in that file fails a test that asks for an address, so in a checkout holding the layouts and not the models they now fail where they used to download. `test_a_diodes_band_lies_along_its_land_at_the_pad_its_vendor_names_the_cathode` and `test_the_turn_nothing_can_see_is_counted_rather_than_passed_over` were seen to fail so, on 2026-12-24, with the KiCad layouts fetched and no `third_party/seeed-3d`. Uno tests that call `component_mesh`, such as `test_every_components_legs_land_on_the_board`, were read and not run.

Done when the file run with OpenCASCADE, the board files and an empty model cache skips each such test naming what is missing, as `_inputs_missing` does for `test_the_manifest_boards_compose_under_test`, and none fails.

**Note 2026-12-24:** Fixed in the test file. Measured with OpenCASCADE, the fetched board files and an empty third_party/seeed-3d: 12 tests asked for an address before and none does after; they skip naming the file. The 4 failures left in that run are OH-322's. With a partly filled cache no test that passed before stops passing: the two tests that drive compose.compose skip at the part it would download, not before it runs, because their refusal can come ahead of a part that is not cached. third_party/modelled was not built here (no Blender).

**Note 2026-12-24:** Review found two more ways a test could still ask: the module test checked the STEP and not the footprint, and _inputs_missing left out the DIP header rows compose draws. Both are fixed, the second held by its own test. Empty cache: 4 failed (OH-322), 246 passed, 48 skipped, no asks. Filled cache: 4 failed (OH-322), 263 passed, 31 skipped, and nothing that passed before stops passing.
