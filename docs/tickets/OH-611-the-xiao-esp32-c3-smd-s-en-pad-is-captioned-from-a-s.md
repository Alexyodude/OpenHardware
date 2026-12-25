---
id: OH-611
title: The XIAO ESP32-C3 SMD's EN pad is captioned from a source that names the ESP32-C3FH4's
  pad 7
status: in-progress
priority: P2
owner: worker/oh-611
created: '2026-12-20'
---

Split out of OH-290. Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net EN on pad 7 of the ESP32-C3FH4, but its footprint names a pin function on none of its pads, so the tracer cannot caption the C3 SMD's and C3 DIP-SMD's EN as it captions the C5's and C6's CHIP_PU. OH-290 gave both pads the reason _ESP32C3_EN instead, and test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to reads every clause of it back. What is left: name pad 7 from a source that does name it, most likely Espressif's own ESP32-C3 datasheet pin table (QFN32; pad 7 is believed to be CHIP_EN, not yet checked against the PDF) or a KiCad footprint with pin functions for the same package, citing it the way the registry cites every other source, and then caption EN with chip_index null. The reason's clause 'no pin is read here from a pad number' is what such a source would retire. Needs no webui/boards module edit: a caption is no HEADER row.

**Note 2026-12-25:** Claims nothing until taken: tools/import_pindefs.py and its test go from OH-290 to OH-536 next. When taken, it claims tools/import_pindefs.py, tests/rules/test_import_pindefs.py, webui/boards/XIAO-ESP32-C3-SMD.json and webui/boards/XIAO-ESP32-C3-DIP-SMD.json.

**Note 2026-12-25:** Skipped by a batch of small tickets, unchanged: the fix is in tools/import_pindefs.py with its test in tests/rules/test_import_pindefs.py, and OH-536 (in-progress) claims both. The two board files are generated from the registry, so they cannot be captioned on their own.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] Pad 7 of the ESP32-C3FH4 is read off Espressif's own PDF, and its name, page, version and sha256 are in this ticket
- [ ] A test in tests/rules/test_import_pindefs.py has `EN` of XIAO-ESP32-C3-SMD and XIAO-ESP32-C3-DIP-SMD captioned `CHIP_EN` with `chip_index` null, and fails without the change
- [ ] A test holds the datasheet's pad numbers to Seeed's own footprint: each D pad's net reaches the pad the table gives the GPIO that the board-support packages name
- [ ] A test has a pad that the table does not name, and a chip that is not the table's, refused and not read as no pin
- [ ] The two board files are the generator's own output, and no other file in webui/boards changes
- [ ] The rules checkers and the whole test suite pass with the change, or fail only where the base does
- [ ] A reviewer who did not write the change approves it, and it is on origin/master, or, while its files are claimed, the patch in this ticket applies to origin/master and passes its tests
