---
id: OH-349
title: Retire the XIAO underside test that OH-218's exact-regeneration test subsumes;
  its docstring is now false
status: done
priority: P3
created: '2026-12-03'
touches:
- tests/rules/test_import_board.py
---

tests/rules/test_import_board.py::test_the_committed_xiao_board_files_state_the_importers_underside (OH-216) checks that every XIAO board file groups underside exactly the pads tools/import_board.py does. tests/rules/test_import_board_pads.py::test_the_committed_xiao_board_files_are_what_the_importer_writes (OH-218) compares every pad's number, label, pin, place and group, in order, with the same MODULE_BOARDS and the same skips, so it holds everything the older test holds. The older test's docstring is also false since OH-218 regenerated the files: it says none of them is what the importer regenerates today and that they carry the retired importer's header-top/header-bottom. OH-218 could not retire it because OH-262 held test_import_board.py; OH-262 is done. Retire the test (keep MODULE_BOARDS and _has_symbol, which the newer test imports), or, if it is kept, correct its docstring. OH-301's M1 names the older test; with nRF52840 added to MODULE_BOARDS the exact-regeneration test checks the same thing, so OH-301 should name that one instead. Done when: the older test is gone or its docstring is true, test_import_board_pads.py still passes, and OH-301's M1 names a test that exists.

**Note 2026-12-14:** Done 2026-12-14: tests/rules/test_import_board.py::test_the_committed_xiao_board_files_state_the_importers_underside is retired (1474ef2); MODULE_BOARDS and _has_symbol stay, with a comment saying test_import_board_pads.py reads them. test_import_board.py and test_import_board_pads.py: 52 passed, 39 skipped; in this checkout both XIAO tests skip because third_party/seeed-xiao's KiCad library is not fetched, so the exact-regeneration test was not seen running here. OH-301's M1 now names tests/rules/test_import_board_pads.py::test_the_committed_xiao_board_files_are_what_the_importer_writes, with a note on OH-301 made on its behalf (no session held it). A retirement has no red-then-green; nothing else in the tree names the old test outside dated notes.
