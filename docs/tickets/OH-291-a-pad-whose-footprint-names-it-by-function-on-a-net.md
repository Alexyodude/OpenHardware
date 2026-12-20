---
id: OH-291
title: A pad whose footprint names it by function, on a net whose name carries no
  pin, is traced to the chip pad it reaches
status: in-progress
priority: P2
owner: oh-291
created: '2026-12-03'
---

Split out of OH-172 when it closed on 2026-12-03.

The XIAO ESP32-C6's D7/RX pad sits on net U0RXD, which reaches the module's GPIO17. The caption reader takes the pin from the net's NAME when the name carries one, and U0RXD does not, so the pad is left uncaptioned although Seeed's own CAD joins it to exactly one GPIO pad of the chip. Tracing such a pad the way read_seeed_traced already traces a function-named net (OH-172 slice 2) would caption it GPIO17.

A test restates the C6's labelled-pad table with D7/RX captioned and fails until the trace reaches it; every other board's caption is unchanged, which the same test asserts by comparing the regenerated files.

Needs Seeed's board files on disk (python tools/get_board_sources.py) to regenerate.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2), and OH-290, OH-291 and OH-289 each need tools/import_pindefs.py, so one takes it at a time. When taken, it claims: tools/import_pindefs.py; tests/rules/test_import_pindefs.py.

**Note 2026-12-20:** Skipped in a batch run: needs tools/import_pindefs.py and tests/rules/test_import_pindefs.py, which OH-290 (in-progress) claims. Take it once OH-290 is done.
