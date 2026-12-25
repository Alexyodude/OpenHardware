---
id: OH-645
title: The committed-file tests still leave the STM32C5 board and the get_board_sources
  boards out in CI
status: in-progress
priority: P3
owner: session/batch-oh-644
created: '2026-12-25'
touches:
- tests/rules/test_import_pindefs_captions.py
---

Found reviewing OH-643, which covers the seeed-pcb download alone. tests/rules/test_import_pindefs.py::_unfetched() also names, on a checkout with third_party/bsp only: XIAO-STM32C5-SMD (hand download seeed-xiao-stm32c5) and the Adafruit, Olimex, PCBCUPID and SparkFun boards read from a tools/get_board_sources.py fetch. CI runs import_pindefs.py --fetch alone, so the committed-file tests in that file leave all of these out there. Not checked: whether another test already holds some of their committed files. Choose between fetching in CI (.github/workflows/rules.yml; the push credential lacks workflow scope) and pinned answers as in tests/rules/test_import_pindefs_captions.py.

**Note 2026-12-25:** Done the second way, with pinned answers: tests/rules/test_import_pindefs_captions.py now stands in every source --fetch does not clone (TRACED for the get_board_sources files, a STM32C5 row in ANSWERS), so CI checks those boards' committed JSON and header blocks. A no-GPIO net pins the path traced, which the board file quotes in why_null. Left out without arm-none-eabi-g++, which CI lacks: Adafruit KB2040 and PCBCUPID Glyph Mini RP2040, named in the test's skip. Their pinned answers are held to the download by the second test where the files are on disk.
