---
id: OH-290
title: A XIAO SMD board's EN pad names the chip pin it reaches where the vendor's
  CAD joins it, and the tests that say a chip_pin answers for itself are restated
status: in-progress
priority: P2
owner: oh-290
created: '2026-12-03'
touches:
- tools/import_pindefs.py
- tests/rules/test_import_pindefs.py
---

Split out of OH-172, its slice 2 LEFT (2) and (3), when OH-172 closed on 2026-12-03.

OH-172 slice 2 captioned a XIAO SMD pad whose net reaches exactly one non-GPIO pad of the MCU (MG24_EN -> RESET, nRF54_EN -> ~{RESET}). The other XIAO SMD EN pads are not captioned and each for its own reason: the RP2350's pad 25 reaches TP4 and then RUN (OH-209), through a test point the one-pad trace does not walk; on the C3, C5 and C6 the EN pad is not joined to any net in Seeed's board file at all, so no trace can reach it and the caption must stay absent with that reason said.

Restated with it: test_the_board_file_and_the_module_agree_on_every_labelled_pad and the Uno's twin of it, which assume a captioned pad is a level the module reads; test_the_two_artefacts_cite_the_same_revisions_as_each_other; and assumption_for's sentence 'a pad with a chip_pin answers for itself in the pin view', which since OH-172 slice 1 is false -- the pin view's modelled flag answers that, and chip_pin is a caption.

Needs Seeed's board files (python tools/get_board_sources.py) on disk to regenerate; without them nothing can be verified.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2), and OH-290, OH-291 and OH-289 each need tools/import_pindefs.py, so one takes it at a time. When taken, it claims: tools/import_pindefs.py; tests/rules/test_import_pindefs.py; webui/boards/rp2350.py (OH-161's now); tests/webui/test_pin_view.py.

**Note 2026-12-03:** Blocked, not taken: tools/import_pindefs.py and tests/rules/test_import_pindefs.py are claimed by OH-202 (in-progress; worktree batch-oh-9 clean at 11d03c1, no lock, no live session, nothing edited under it). Borrowing them by dropping OH-202's touches was refused as loosening the claim guard, so it waits for the owner: release OH-202's claim, or lend the two files here. Findings so far, read from Seeed's own board files (digests c565678df776 RP2350, fe4d97040b09 C3 v1.3, e06eeb887f0d C5, 401ef70a8c1f C6): the second ask's premise is FALSE for C5 and C6, and doubtful for C3. Every one of the four boards has an underside test point on its EN/RUN net, as the MG24 does: RP2350 TP4 on '/04 RP2350/RUN' -> U4 RP2350-A pad 26 'RUN'; C5 TP8 on net 'EN' -> U6 ESP32-C5 pad 7 'CHIP_PU'; C6 TP8 on net 'EN' -> U4 ESP32-C6FH4 pad 4 'CHIP_PU'; C3 TP6 (DNP) on net 'EN' -> U4 ESP32-C3FH4 pad 7, whose footprint gives no pinfunction, so _follow_nets cannot read it. So C5/C6 SMD EN would caption CHIP_PU via seeed_pcb_traced(..., ('EN',)) if pad 17 is that test point (the position join against seeed-xiao's footprint is not yet checked, and seeed-xiao is not fetched here); C3's stays null, and its reason is 'the MCU pad on EN carries no pin function in Seeed's file', not 'joins no net'. The RP2350 part value to trace is 'RP2350-A'.

**Note 2026-12-03:** Position joins checked (scratch script fitting the seeed-xiao SMD footprint's underside pads onto each board file's back-side test points): RP2350-SMD, as drawn, every underside pad 15-30 on one TP whose net carries its label, EN pad 25 -> TP4 '/04 RP2350/RUN' (0.014 mm). C3/C5/C6-SMD fit only after a quarter turn (the footprint is drawn 90 deg from the board); then EN pad 17 -> TP8 net 'EN' on C5 (8/11 pads agree; VBAT, GND, PAD reach no TP) and C6 (10/10), and TP6 net 'EN' on C3 (6/8). So C5/C6 need no typed nets at all: their EN net is named for the label, and adding 'EN' to the labels of a seeed_pcb_traced source (C6 already has one for BOOT; C5 would get one) captions CHIP_PU, as MG24_EN captions RESET. The ticket's second ask should be restated as: C5/C6 SMD EN caption CHIP_PU; C3 SMD EN stays null, because the ESP32-C3FH4 pad on net EN carries no pinfunction in Seeed's v1.3 file and the registry cites no C3 board file at all. Still blocked on OH-202's claim; the owner's options are to release or lend its two files, or to run 'tickets.py start OH-202 --steal' and hand them over.
