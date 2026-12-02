---
id: OH-290
title: A XIAO SMD board's EN pad names the chip pin it reaches where the vendor's
  CAD joins it, and the tests that say a chip_pin answers for itself are restated
status: open
priority: P2
created: '2026-12-03'
---

Split out of OH-172, its slice 2 LEFT (2) and (3), when OH-172 closed on 2026-12-03.

OH-172 slice 2 captioned a XIAO SMD pad whose net reaches exactly one non-GPIO pad of the MCU (MG24_EN -> RESET, nRF54_EN -> ~{RESET}). The other XIAO SMD EN pads are not captioned and each for its own reason: the RP2350's pad 25 reaches TP4 and then RUN (OH-209), through a test point the one-pad trace does not walk; on the C3, C5 and C6 the EN pad is not joined to any net in Seeed's board file at all, so no trace can reach it and the caption must stay absent with that reason said.

Restated with it: test_the_board_file_and_the_module_agree_on_every_labelled_pad and the Uno's twin of it, which assume a captioned pad is a level the module reads; test_the_two_artefacts_cite_the_same_revisions_as_each_other; and assumption_for's sentence 'a pad with a chip_pin answers for itself in the pin view', which since OH-172 slice 1 is false -- the pin view's modelled flag answers that, and chip_pin is a caption.

Needs Seeed's board files (python tools/get_board_sources.py) on disk to regenerate; without them nothing can be verified.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2), and OH-290, OH-291 and OH-289 each need tools/import_pindefs.py, so one takes it at a time. When taken, it claims: tools/import_pindefs.py; tests/rules/test_import_pindefs.py; webui/boards/rp2350.py (OH-161's now); tests/webui/test_pin_view.py.
