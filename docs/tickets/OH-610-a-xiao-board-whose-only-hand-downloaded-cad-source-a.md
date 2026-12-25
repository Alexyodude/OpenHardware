---
id: OH-610
title: A XIAO board whose only hand-downloaded CAD source answers captions keeps its
  module and board file checked in CI
status: done
priority: P3
owner: worker/batch-oh-610
created: '2026-12-20'
touches:
- tests/rules/test_import_pindefs_captions.py
---

Found by OH-290's plan review. _unfetched() in tests/rules/test_import_pindefs.py drops every board with a source whose checkout is not on disk, and CI fetches only third_party/bsp/, never Seeed's hand-downloaded third_party/seeed-pcb/. So test_the_committed_modules_match_the_generator skips a whole chip when any of its header boards reads seeed-pcb, and test_the_committed_board_files_match_the_generator skips that board. OH-200 did this to the ESP32-C5 and C6 SMD boards (and so to esp32c5.py and esp32c6.py), and OH-290 did it to XIAO-RP2350-SMD (and so to rp2350.py's HEADER), whose seeed-pcb source answers only the caption EN -> RUN, which header_table neither keys nor cites. A caption-only source cannot change a module's HEADER, so the module check could run without it in CI: e.g. compute header_table over the fetched sources only where every unfetched source is not firmware and is pinned as caption-only, or commit a fixture. Locally, with the downloads present, both tests run in full.

**Note 2026-12-20:** Claims nothing until taken: the one file it needs, tests/rules/test_import_pindefs.py, is claimed by OH-611 (and by OH-290 until it lands), and two open tickets may not claim one file (rules/ticket-claims.md §2). When taken, it claims tests/rules/test_import_pindefs.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Done in tests/rules/test_import_pindefs_captions.py: the one hand download that answers only captions (XIAO-RP2350-SMD, EN -> RUN) is pinned, so CI checks that board file and rp2350.py's HEADER; where the download is present the pin is held to the reader. No file another ticket claims was edited. The downloads that answer pins (ESP32-C5 and C6, MG24, nRF54L15, nRF54LM20A) are not caption-only and are still left out in CI.
