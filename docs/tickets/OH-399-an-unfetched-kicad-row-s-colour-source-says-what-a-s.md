---
id: OH-399
title: An unfetched KiCad row's colour source says what a stackup nobody read names
status: open
priority: P2
created: '2026-12-24'
---

`_kicad_manifest_composition` in `tools/compose_board_3d.py` leaves the mask unread
while the board file is not fetched, and then gives a `colour_source` saying "the
board file's stackup names no colour for its top solder mask". In a clone with
`third_party/` empty all seven KiCad rows say it on 2026-12-24, of files nobody
has read. No board is drawn with it, since `compose` refuses an unfetched board
first. Found under OH-395, whose waiting patch makes an EAGLE row say "is not
fetched" instead.

Done when an unfetched KiCad row's `colour_source` says its file is not fetched,
and a test in `tests/rules/test_compose_board_3d.py` that needs no source fetched
fails without that.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done, after OH-395's patch lands.

## Milestones

- [ ] A test that needs no source fetched fails on the code as it is, because an unfetched KiCad row's `colour_source` names what the stackup says.
- [ ] With the fix, every unfetched KiCad row says its file is not fetched, its colour is still `BOARD_MASK`, and a fetched file with no mask colour still says its stackup names none.
- [ ] The whole of `tests/rules/test_compose_board_3d.py` fails nothing new, with the KiCad rows' sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on `tools/compose_board_3d.py` that no other open ticket holds.

**Note 2026-12-24:** Skipped by the batch of 2026-12-24 (OH-399, OH-402, OH-403): the fix is in tools/compose_board_3d.py, which OH-199 (in-progress, oh-199-worktree) claims, so this ticket cannot claim it. It waits for OH-199 to be done and for OH-395's patch to land, as above. Nothing was built.
