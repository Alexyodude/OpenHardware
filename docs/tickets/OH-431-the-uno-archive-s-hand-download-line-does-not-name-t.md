---
id: OH-431
title: The Uno archive's hand-download line does not name the board and schematic
  files to extract
status: done
priority: P3
owner: batch-oh-421
created: '2026-12-24'
touches:
- tools/board_sources.py
- tests/rules/test_board_sources.py
---

Found in OH-417's review. `tools/get_board_sources.py arduino-uno` says to download the vendor's zip by hand into `third_party/arduino-uno`, and not to extract anything from it. The composer names that command when `UNO-TH_Rev3e.brd` is absent, and it reads `UNO-TH_Rev3e.sch` from the same zip, so a reader who only downloads the zip is told the same thing again.

Since OH-417 a row names those files in `Fetch.extract`. Fill it on the `arduino-uno` row.

Done when the line printed for that row names both files, and a test fails without it.

**Note 2026-12-24:** Fixed: the arduino-uno row lists UNO-TH_Rev3e.brd and UNO-TH_Rev3e.sch in Fetch.extract, so the printed line names both. Verified: the new test fails without the change; the live vendor zip holds both files under A000066-cad-files/; review approved.
