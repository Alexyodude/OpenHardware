---
id: OH-407
title: A KiCad row whose board file has no stackup says its stackup names no colour
status: in-progress
priority: P2
owner: oh-407-worktree
created: '2026-12-24'
---

`_kicad_manifest_composition` in `tools/compose_board_3d.py` tells a KiCad 5 file,
whose format has no stackup, from any other, and gives every other file that
states no mask a `colour_source` saying "the board file's stackup names no colour
for its top solder mask". The Olimex ESP32-C3-DevKit-Lipo's file, `version
20221018`, has no `(stackup ...)` at all, so that sentence is false of it. The
colour drawn, `BOARD_MASK`, does not change. Of the seven KiCad rows' files,
fetched on 2026-12-24, it is the only one that is not KiCad 5's and has none.
Found under OH-399, whose waiting patch covers only a file that is not fetched.

Done when a file with no `(stackup ...)` is said to have none, one whose stackup
names no mask colour still says that, and a test in
`tests/rules/test_compose_board_3d.py` that needs no source fetched fails without
the first. `test_a_kicad_rows_colour_and_thickness_are_what_its_stackup_states`
already composes a file with no stackup, as `bare`, and checks only its colour.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done, after OH-399's patch lands.

## Milestones

- [ ] A test that needs no source fetched fails on the code as it is, because a KiCad file with no `(stackup ...)` is said to have a stackup that names no colour.
- [ ] With the fix that file is said to have none, and one whose stackup names no mask colour still says its stackup names none.
- [ ] With the seven KiCad rows' sources fetched, only the ESP32-C3-DevKit-Lipo's `colour_source` changes, and no row's colour does.
- [ ] `tests/rules/test_compose_board_3d.py` fails nothing new, with those sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on both files that no other open ticket holds.

**Note 2026-12-24:** Skipped by the small-ticket batch of 2026-12-24 and set to P2: the fix is in tools/compose_board_3d.py, which OH-199 (in-progress) claims, and this ticket already says it follows OH-399's patch, which waits there too. Nothing outside this file was changed.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims `tools/compose_board_3d.py`
and OH-418 (open) claims `tests/rules/test_compose_board_3d.py`, so the fix is built
and tested in a scratch clone, on top of OH-399's waiting patch.
