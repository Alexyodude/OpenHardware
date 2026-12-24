---
id: OH-395
title: The HUZZAH32's colour source quotes a preview mask its board file does not
  have
status: in-progress
priority: P2
owner: oh-395-worker
created: '2026-12-24'
---

`manifest_composition` in `tools/compose_board_3d.py` gives a board whose row
states no colour the `BOARD_MASK` colour, and a `colour_source` saying "the
board file's manufacturing-preview solder mask is 0xC8008000". The HUZZAH32's
`.brd` is EAGLE 6.6.0's and has no `mfgpreviewcolor` at all, so that sentence
is false of it. The colour drawn does not change; the reason given for it does.
Found under OH-392.

Done when the sentence is chosen by what the board file states, and
`test_a_manifest_boards_colour_is_read_where_its_file_states_one` in
`tests/rules/test_compose_board_3d.py`, which now checks only the colour where
a file states none, fails for a `colour_source` that quotes a value the file
does not have.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done.

## Milestones

- [ ] A test fails on the code as it is, because the HUZZAH32's `colour_source` quotes a value its board file does not have.
- [ ] With the fix, the HUZZAH32's `colour_source` says its file states no preview mask, its colour is still `BOARD_MASK`, and a board whose file carries `0xC8008000` still quotes it.
- [ ] The whole of `tests/rules/test_compose_board_3d.py` fails nothing new, with the published boards' sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on `tools/compose_board_3d.py` that no other open ticket holds.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the sentence is written by manifest_composition() in tools/compose_board_3d.py, which OH-199 (in progress) claims, so it cannot be landed now. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read (OH-392 is done).
