---
id: OH-417
title: The hand-download line for the XIAO STM32C5 archive does not say to extract
  the board file
status: in-progress
priority: P3
owner: oh-417-worker
created: '2026-12-24'
touches:
- tools/get_board_sources.py
- tools/board_sources.py
- tests/rules/test_board_sources.py
---

`tools/get_board_sources.py seeed-xiao-stm32c5` fetches nothing: it says to download the vendor's zip by hand into `third_party/seeed-xiao-stm32c5`, and not to extract `XIAO STM32C5.kicad_pcb` from it, which only a comment on the row in `tools/board_sources.py` says. The composer and `tools/model_from_datasheet.py` both name that command when the board file is absent, so a reader who does as it says gets the same SKIPPED line again. Seen in OH-410's review.

Done when the line printed for that row says which file to extract, and a test fails without it.
