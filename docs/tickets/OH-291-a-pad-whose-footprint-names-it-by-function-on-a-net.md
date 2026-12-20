---
id: OH-291
title: A pad whose footprint names it by function, on a net whose name carries no
  pin, is traced to the chip pad it reaches
status: done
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

**Note 2026-12-20:** MILESTONES (tools/tickets.py has no milestone command, so they are kept here). M1: Seeed's ESP32-C6.kicad_pcb is read and the D7{slash}RX net's only pad on the ESP32-C6FH4 is shown with its pinfunction, and whether GPIO17 appears anywhere in the board file; check: a script over _footprints and a grep. M2: both C6 board files' D7 caption is stated from the committed JSON and held by test_the_committed_board_files_match_the_generator; check: that test passes here with the board files and BSPs on disk. M3: every Seeed board file is swept for a pad on a net whose name carries no pin that reaches exactly one function-named MCU pad, so the C6's D7/RX is known to be the only instance or not; check: the sweep's output. M4: what tracing D7/RX returns today is measured, not argued; check: read_seeed_traced on the C6 file. M5: the outcome (code change, or close on a refuted premise) is confirmed by an opus critic; check: its verdict.

**Note 2026-12-20:** M1 done. Read from Seeed's ESP32-C6.kicad_pcb (digest 401ef70a8c1f, the revision both C6 board files cite): the net is D7{slash}RX, not U0RXD as this ticket says; its one pad on the ESP32-C6FH4 (U4) is pad 22, pinfunction U0RXD, pintype passive. The string GPIO17 occurs 0 times in the file. So the premise 'Seeed's own CAD joins it to exactly one GPIO pad of the chip' is FALSE: the CAD joins it to one pad that it names by function, and that U0RXD is GPIO17 is a fact of Espressif's datasheet pin table, which no source in this registry reads. Nothing in the board file or the symbol library a tracer could read says GPIO17.

**Note 2026-12-20:** M2 done. The pad is NOT uncaptioned: webui/boards/XIAO-ESP32-C6-DIP.json and XIAO-ESP32-C6-SMD.json both carry D7 with chip_pin GPIO17, chip_index 17, from arduino-esp32 (2787dab) and zephyr (0a2e408), which agree. test_the_committed_board_files_match_the_generator passes here with the BSPs and Seeed's board files on disk (skipped only for Adafruit KB2040 and PCBCUPID Glyph Mini RP2040, no arm compiler, every other board checked), as do test_every_registered_board_file_carries_the_join and test_the_board_file_and_the_module_agree_on_every_labelled_pad.

**Note 2026-12-20:** M3 done. Swept all seven Seeed board files (C3, C5, C6, MG24, nRF54L15, nRF54LM20A, RP2350) for a net on exactly one MCU pad whose function fails _CHIP_PIN_NAME and whose own name carries no pin word: the only one a XIAO header label sits on that is a GPIO by Espressif's numbering is the C6's D7{slash}RX -> U0RXD. The rest are already captions (MG24 RESET, nRF54 SWD/reset, RP2350 RUN/SWD), EN nets (OH-290's), or MCU-internal (flash SPI, crystal, antenna, regulator) with no XIAO pad. The C5's D7 net is D7{slash}RX{slash}GPIO12, whose name carries the pin, so read_seeed_net_names already answers it.

**Note 2026-12-20:** M4 done. Measured: read_seeed_traced(C6 file, part='ESP32-C6', labels=('RX',)) returns {'RX': ChipPin('U0RXD', None)}, a caption, and labels=('D7',) raises 'on no net', because _last_part of D7{slash}RX is RX and the board's pad is labelled D7. So wiring this pad into the tracer, as the ticket proposes, would put the caption U0RXD beside the packages' GPIO17 and dispute a pad that is right today (OH-172 slice 2's review measured the same: 'a package's GPIO beside that caption disputes the pad'). Captioning it GPIO17 from CAD needs a new kind of source, Espressif's per-chip pin table, for one pad that two packages already answer.

**Note 2026-12-20:** M5 done. An opus critic re-measured M1-M4 independently and APPROVED closing with no code change. Its corrections, recorded here: (1) the seven-file sweep did not include XIAO-STM32C5's board file (seeed-xiao-stm32c5, not on disk); its committed JSON was checked instead, and its only caption is NRST_7, a real non-GPIO, so there is no instance there either. (2) M1's 'or the symbol library' was unchecked when written; checked since in the seeed-xiao checkout (Seeed Studio XIAO Series Library/Seeed_Studio_XIAO_Series.kicad_sym): neither U0RXD nor GPIO17 occurs in it, and it holds XIAO module symbols, not the ESP32-C6's. (3) Manifest rows trace through _trace, which reads a datasheet PinTable and never captions from a footprint pinfunction, so this defect cannot arise there.

**Note 2026-12-20:** CLOSED, no code change: the premise is refuted (M1, M2). The pad is captioned GPIO17 today by two agreeing packages, and Seeed's CAD names its chip pad only U0RXD, so tracing it would dispute a right answer rather than supply a missing one. LATENT, and not filed because it has no instance: on a board no package covers, _follow_nets would caption a pad like this one with its function (U0RXD) and no GPIO number. The sentence it writes ('no GPIO number') is true, but copper alone cannot tell U0RXD, which is GPIO17, from RESET, which is no GPIO; only a per-chip pin table can. Worth building only when such a board appears. Nothing edited outside docs/tickets/OH-291; tools/import_pindefs.py stays OH-290's.
