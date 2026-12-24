---
id: OH-392
title: Five tests fail once the published boards' sources are fetched
status: done
priority: P2
owner: oh-392-worker
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
---

Some tests skip while `third_party/` is empty, which is how CI and a fresh
worktree run them. Fetch the sources of the published boards and they run, and
fail. Found under OH-385; each failed the same way on the code before it.

In `tests/rules/test_compose_board_3d.py`:

1. `test_a_manifest_boards_colour_is_read_where_its_file_states_one` expects a
   `soldermaskcolor` in the HUZZAH32's `.brd`, which states none.
2. `test_each_body_adafruit_substitutes_stands_where_adafruit_put_it` and
   `test_nothing_else_on_adafruits_two_boards_stands_off_adafruits_own_placement`
   import `TDF_LabelSequence` from `OCP.TDF`. OCP 8.0.1.1, which
   `pip install cadquery-ocp` gave on 2026-12-24, has no such name.
   `ocp_collections()` in `tools/import_3d_model.py` handles both versions.
3. `test_every_composed_boards_text_is_lettered_or_refused_by_name` asserts that
   a XIAO's source was fetched, so it fails where only other KiCad boards were.

In `tools/site_models.py`, which OH-245 claims:

4. `unpack()` keeps the `.brd` and `.sch` of the Uno's archive and drops
   `License.txt`, so
   `test_a_licence_read_from_a_fetched_file_is_in_that_file` in
   `tests/rules/test_board_sources.py` fails in a tree that script has run in.

Four more in the first file fail there only for want of the Uno's USB-B mesh,
which Blender builds, and the HUZZAH32's placements are OH-322's.

Done when both files pass with the nine git boards of `BOARD_MODELS` fetched
and with `third_party/` empty, apart from what OH-322 covers and what needs
Blender.

Item 4 is OH-394's, which waits for OH-245.

## Milestones

- [x] With the published git boards and the Uno's archive fetched (the test skips without the Uno's), `test_a_manifest_boards_colour_is_read_where_its_file_states_one` passes, and fails on a board whose colour is not the one its file states.
- [x] `test_every_composed_boards_text_is_lettered_or_refused_by_name` passes with the published git boards fetched and no XIAO, and still checks a XIAO that is there.
- [x] In a venv with cadquery-ocp 8.0.1.1.0, the two Adafruit placement tests run to a pass rather than an ImportError.
- [x] With `third_party/` empty, `tests/rules/test_compose_board_3d.py` and `tests/rules/test_board_sources.py` pass as they did before.
- [x] What is left failing with the boards fetched is only OH-322's, what needs Blender's mesh, and item 4, which has a ticket of its own if OH-245 still holds `tools/site_models.py`.

**Note 2026-12-24:** Items 1 to 3 are fixed in `tests/rules/test_compose_board_3d.py`. A board whose file states no preview colour has to be `BOARD_MASK`; the STEP reader takes its label sequence from `ocp_collections()`; and the text test no longer asks for a XIAO, since its last comparison already fails for any fetched board with a refusal nobody expected.

**Note 2026-12-24:** Both files, with cadquery-ocp 8.0.1.1.0, the nine git boards, the Uno's archive and Seeed's ESP32-C6 fetched: 7 failed, 271 passed, 71 skipped, where there were 11 failures before (without the C6). Four want `USB_B_PN61729.obj`, which Blender builds; two are OH-322's; one is item 4. In a clone with `third_party/` empty: 200 passed, 149 skipped. Seen red, one test each: the HUZZAH32's row given another colour; the QT Py drawn 1.6 mm thick; U1's pads shifted 0.3 mm (shifting `x_mm` changes nothing, `place` anchors on the pads); and a XIAO text counted as refused.

**Note 2026-12-24:** Item 4 is filed as OH-394. OH-395 has what the colour test does not check: the HUZZAH32's `colour_source` quotes a preview mask its file does not have.
