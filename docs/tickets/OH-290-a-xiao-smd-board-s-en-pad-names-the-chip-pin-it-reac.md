---
id: OH-290
title: A XIAO SMD board's EN pad names the chip pin it reaches where the vendor's
  CAD joins it, and the tests that say a chip_pin answers for itself are restated
status: done
priority: P2
owner: oh-290
created: '2026-12-03'
touches:
- tools/import_pindefs.py
- tests/rules/test_import_pindefs.py
- webui/boards/XIAO-nRF52840-SMD.json
- webui/boards/XIAO-ESP32-C3-DIP-SMD.json
- webui/boards/XIAO-ESP32-C3-DIP.json
- webui/boards/XIAO-ESP32-C3-SMD.json
- webui/boards/XIAO-ESP32-C5-DIP.json
- webui/boards/XIAO-ESP32-C5-SMD.json
- webui/boards/XIAO-ESP32-C6-DIP.json
- webui/boards/XIAO-ESP32-C6-SMD.json
- webui/boards/XIAO-RP2040-DIP.json
- webui/boards/XIAO-RP2040-SMD.json
- webui/boards/XIAO-RP2350-DIP.json
- webui/boards/XIAO-RP2350-SMD.json
- webui/boards/XIAO-SAMD21-DIP.json
- webui/boards/XIAO-SAMD21-SMD.json
- webui/boards/XIAO-nRF52840-DIP.json
---

Split out of OH-172, its slice 2 LEFT (2) and (3), when OH-172 closed on 2026-12-03.

OH-172 slice 2 captioned a XIAO SMD pad whose net reaches exactly one non-GPIO pad of the MCU (MG24_EN -> RESET, nRF54_EN -> ~{RESET}). The other XIAO SMD EN pads are not captioned and each for its own reason: the RP2350's pad 25 reaches TP4 and then RUN (OH-209), through a test point the one-pad trace does not walk; on the C3, C5 and C6 the EN pad is not joined to any net in Seeed's board file at all, so no trace can reach it and the caption must stay absent with that reason said.

Restated with it: test_the_board_file_and_the_module_agree_on_every_labelled_pad and the Uno's twin of it, which assume a captioned pad is a level the module reads; test_the_two_artefacts_cite_the_same_revisions_as_each_other; and assumption_for's sentence 'a pad with a chip_pin answers for itself in the pin view', which since OH-172 slice 1 is false -- the pin view's modelled flag answers that, and chip_pin is a caption.

Needs Seeed's board files (python tools/get_board_sources.py) on disk to regenerate; without them nothing can be verified.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2), and OH-290, OH-291 and OH-289 each need tools/import_pindefs.py, so one takes it at a time. When taken, it claims: tools/import_pindefs.py; tests/rules/test_import_pindefs.py; webui/boards/rp2350.py (OH-161's now); tests/webui/test_pin_view.py.

**Note 2026-12-03:** Blocked, not taken: tools/import_pindefs.py and tests/rules/test_import_pindefs.py are claimed by OH-202 (in-progress; worktree batch-oh-9 clean at 11d03c1, no lock, no live session, nothing edited under it). Borrowing them by dropping OH-202's touches was refused as loosening the claim guard, so it waits for the owner: release OH-202's claim, or lend the two files here. Findings so far, read from Seeed's own board files (digests c565678df776 RP2350, fe4d97040b09 C3 v1.3, e06eeb887f0d C5, 401ef70a8c1f C6): the second ask's premise is FALSE for C5 and C6, and doubtful for C3. Every one of the four boards has an underside test point on its EN/RUN net, as the MG24 does: RP2350 TP4 on '/04 RP2350/RUN' -> U4 RP2350-A pad 26 'RUN'; C5 TP8 on net 'EN' -> U6 ESP32-C5 pad 7 'CHIP_PU'; C6 TP8 on net 'EN' -> U4 ESP32-C6FH4 pad 4 'CHIP_PU'; C3 TP6 (DNP) on net 'EN' -> U4 ESP32-C3FH4 pad 7, whose footprint gives no pinfunction, so _follow_nets cannot read it. So C5/C6 SMD EN would caption CHIP_PU via seeed_pcb_traced(..., ('EN',)) if pad 17 is that test point (the position join against seeed-xiao's footprint is not yet checked, and seeed-xiao is not fetched here); C3's stays null, and its reason is 'the MCU pad on EN carries no pin function in Seeed's file', not 'joins no net'. The RP2350 part value to trace is 'RP2350-A'.

**Note 2026-12-03:** Position joins checked (scratch script fitting the seeed-xiao SMD footprint's underside pads onto each board file's back-side test points): RP2350-SMD, as drawn, every underside pad 15-30 on one TP whose net carries its label, EN pad 25 -> TP4 '/04 RP2350/RUN' (0.014 mm). C3/C5/C6-SMD fit only after a quarter turn (the footprint is drawn 90 deg from the board); then EN pad 17 -> TP8 net 'EN' on C5 (8/11 pads agree; VBAT, GND, PAD reach no TP) and C6 (10/10), and TP6 net 'EN' on C3 (6/8). So C5/C6 need no typed nets at all: their EN net is named for the label, and adding 'EN' to the labels of a seeed_pcb_traced source (C6 already has one for BOOT; C5 would get one) captions CHIP_PU, as MG24_EN captions RESET. The ticket's second ask should be restated as: C5/C6 SMD EN caption CHIP_PU; C3 SMD EN stays null, because the ESP32-C3FH4 pad on net EN carries no pinfunction in Seeed's v1.3 file and the registry cites no C3 board file at all. Still blocked on OH-202's claim; the owner's options are to release or lend its two files, or to run 'tickets.py start OH-202 --steal' and hand them over.

**Note 2026-12-20:** Milestones (ticked only when the named check has passed). [x] M1 C5-SMD and C6-SMD EN pads carry chip_pin CHIP_PU, chip_index null, traced by seeed_pcb_traced over Seeed's own board file -- check: a new test naming both pads fails on HEAD and passes after, and the regenerated JSONs agree with filled_board. [x] M2 RP2350-SMD EN pad carries chip_pin RUN through nets={'EN': '/04 RP2350/RUN'}, the join held by position -- check: the registry-trace position test covers it and fails without the source. [x] M3 C3-SMD and C3-DIP-SMD EN why_null says the C3's own reason (Seeed's ESP32-C3.kicad_pcb puts net EN on the ESP32-C3FH4's pad 7 and names no pin function on any pad of that footprint), every clause read back out of that file by a test. [x] M4 the four restatements land: test_the_board_file_and_the_module_agree_on_every_labelled_pad and the Uno twin compare only GPIO-named chip_pins and hold that a caption is no HEADER key; test_the_two_artefacts_cite_the_same_revisions_as_each_other excuses only a pinned set of caption-only CAD sources; assumption_for no longer says a chip_pin answers for itself -- check: grep finds 'answers for itself in the' in no board file and the tests pass. [x] M5 no OH-161 file changes and its modules still match the generator -- check: git diff names none of webui/boards/{esp32c3,esp32c5,esp32c6,rp2350}.py, webui/api.py, tests/webui/test_pin_view.py; test_the_committed_modules_match_the_generator and test_the_committed_board_files_match_the_generator pass with the BSPs pinned to the cited revisions. [ ] M6 full pytest and python tools/checkall.py pass, or each failure is named and shown pre-existing on HEAD.

**Note 2026-12-20:** M1-M5 ticked: the new EN tests fail on HEAD (10 failures with this test file at 5b71469) and pass here (tests/rules/test_import_pindefs.py 136 passed, 24 skipped for absent hand downloads); git diff names no OH-161 file; grep finds 'answers for itself in the' in no board file or tool. An opus critic asked for the tracer to be SMD-only on the RP2350, the two_artefacts excuse to be pinned per board with its labels checked, and a test holding the new assumption sentence to pad_view; all done. Follow-ups filed: OH-611 (caption the C3's EN from a source naming pad 7) and OH-610 (CI skips the module and board-file check for a caption-only CAD source). M6 not ticked: full pytest has 6 failures. Five in tests/webui/test_board_catalogue.py fail the same on HEAD (no core built here, core_built=False). The sixth is tests/rules/test_tickets.py::test_this_repositorys_tickets_parse_and_do_not_collide: OH-290 and OH-301 (blocked) both claim webui/boards/XIAO-nRF52840-SMD.json. Its only change here is the assumption sentence, and test_the_committed_board_files_match_the_generator fails if it is left as on HEAD. The old sentence cannot stay on the boards this captions, because a CHIP_PU or RUN caption is not modelled. Blocked on the owner lending that file from OH-301, as OH-301 once lent it to OH-218.

**Note 2026-12-25:** M6 ticked and closed. Landed as 451ede68, 38343262 and 2bf8e502. The full suite passed on a Linux box on the change as built (rules, cores and web, no failures). After the rebase onto master the importer, pad and pin-map tests were run again: 159 passed, 31 skipped. python tools/checkall.py on Windows failed three things: its claim row, because the branch carried three tickets' commits (each commit's claims were then checked alone and passed), and two web tests, test_a_discovered_build_loads_onto_a_board and test_an_older_state_answer_does_not_overwrite_a_newer_one, which passed when run again on the same tree. webui/boards/XIAO-nRF52840-SMD.json goes back to OH-301.
