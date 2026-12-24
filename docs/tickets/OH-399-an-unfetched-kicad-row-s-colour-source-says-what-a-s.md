---
id: OH-399
title: An unfetched KiCad row's colour source says what a stackup nobody read names
status: open
priority: P3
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
