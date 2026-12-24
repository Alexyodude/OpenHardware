---
id: OH-410
title: build_socket says to run the composer for a board file the composer does not
  fetch
status: in-progress
priority: P3
owner: batch-oh-407
created: '2026-12-24'
touches:
- tools/model_from_datasheet.py
- tests/rules/test_model_from_datasheet.py
---

tools/model_from_datasheet.py build_socket prints, when spec.pcb is absent, 'SKIPPED: <pcb> is not fetched. Run: python tools/compose_board_3d.py'. For the XIAO STM32C5 socket that command does not fetch the file: its Composition has fetch_with='python tools/get_board_sources.py seeed-xiao-stm32c5' and no pcb_chip. The message should name the command that does fetch each board file. Seen while fixing OH-405, whose test skip names both commands.
