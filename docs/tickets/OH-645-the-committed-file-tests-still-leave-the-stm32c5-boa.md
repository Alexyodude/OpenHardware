---
id: OH-645
title: The committed-file tests still leave the STM32C5 board and the get_board_sources
  boards out in CI
status: done
priority: P3
owner: session/batch-oh-645
created: '2026-12-25'
touches:
- tests/rules/test_import_pindefs_captions.py
---

Found reviewing OH-643, which covers the seeed-pcb download alone. tests/rules/test_import_pindefs.py::_unfetched() also names, on a checkout with third_party/bsp only: XIAO-STM32C5-SMD (hand download seeed-xiao-stm32c5) and the Adafruit, Olimex, PCBCUPID and SparkFun boards read from a tools/get_board_sources.py fetch. CI runs import_pindefs.py --fetch alone, so the committed-file tests in that file leave all of these out there. Not checked: whether another test already holds some of their committed files. Choose between fetching in CI (.github/workflows/rules.yml; the push credential lacks workflow scope) and pinned answers as in tests/rules/test_import_pindefs_captions.py.

**Note 2026-12-25:** Done the second way, with pinned answers: tests/rules/test_import_pindefs_captions.py now stands in every source --fetch does not clone (TRACED for the get_board_sources files, a STM32C5 row in ANSWERS), so CI checks those boards' committed JSON and header blocks. A no-GPIO net pins the path traced, which the board file quotes in why_null. Left out without arm-none-eabi-g++, which CI lacks: Adafruit KB2040 and PCBCUPID Glyph Mini RP2040, named in the test's skip. Their pinned answers are held to the download by the second test where the files are on disk.

**Note 2026-12-25:** Reopened by MOI's spec review: an item the ticket asks for is missing from what landed (1 commit; 2 met, 1 unmet, 0 unverified).

- MET: XIAO-STM32C5-SMD committed files are checked in CI without the hand download (`tests/rules/test_import_pindefs_captions.py` adds a STM32C5 row to `ANSWERS` and stands in every non-cloned source before comparing the committed JSON and header blocks (b370a7b0).)
- MET: The other `get_board_sources.py` boards (Adafruit, Olimex, PCBCUPID, SparkFun, apart from KB2040 and Glyph Mini RP2040) are checked in CI (The same file adds `TRACED` rows for their board files, and `_downloaded_boards()` now selects every board with a non-cloned source (b370a7b0).)
- UNMET: Adafruit KB2040 and PCBCUPID Glyph Mini RP2040 committed files are checked in CI (In `tests/rules/test_import_pindefs_captions.py`, boards in `_unread_without_a_compiler()` skip the committed-JSON comparison. The ticket note says CI lacks `arm-none-eabi-g++`, so these two are still)

Walk test of the brief MOI handed out for it, against the repository after the work landed, warnings only (MOI-2502):

- checks: the brief asks for pnpm checks, but the repository has no package.json, so they check nothing: name its own test command
- paths: the brief names tools/tickets/tickets.mjs, which is not in the repository
- paths: the brief names .claude/CLAUDE.md, which is not in the repository

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Met: CI now compares the KB2040 and Glyph Mini RP2040 committed files. The compiler's reading of both variants is pinned in tests/rules/test_import_pindefs_captions.py, with a digest of the code of the three arduino-pico files read and a check that no build flag names a _PIN_ macro. A code change in those files now reddens CI until it is read again with the compiler. Not covered: flags inside the @platform_def.txt response files are not expanded. Sonnet architect review rejected once (a boards.txt define passed) and approved the fix; ralph's approval record is missing, as it cannot be recorded under MOI.

**Note 2026-12-25:** MOI's spec review: passed; no item is unmet in what landed (2 commits; 2 met, 0 unmet, 0 unverified).

- MET: XIAO-STM32C5-SMD committed files are checked in CI without the hand download (`tests/rules/test_import_pindefs_captions.py` adds a STM32C5 row to `ANSWERS`, stands in every non-cloned source and compares the committed JSON and header blocks (b370a7b0).)
- MET: The committed files of the Adafruit, Olimex, PCBCUPID and SparkFun `get_board_sources.py` boards are checked in CI (The same file adds `TRACED` stand-ins and selects every board with a non-cloned source (b370a7b0). 4babd5b8 adds `COMPILED` answers for KB2040 and Glyph Mini and removes their skip, so they are compar)

Walk test of the brief MOI handed out for it, against the repository after the work landed, warnings only (MOI-2502):

- checks: the brief asks for pnpm checks, but the repository has no package.json, so they check nothing: name its own test command
- paths: the brief names tools/tickets/tickets.mjs, which is not in the repository
- paths: the brief names .claude/CLAUDE.md, which is not in the repository
