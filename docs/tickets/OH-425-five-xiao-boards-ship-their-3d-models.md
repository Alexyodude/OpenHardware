---
id: OH-425
title: 'Five XIAO boards ship their 3D models: the ESP32-S3''s and nRF52840''s, composed
  from Seeed''s licensed KiCad files'
status: done
priority: P2
owner: oh-more-boards
created: '2026-12-24'
touches:
- CLAUDE.md
- PROVENANCE.md
- tests/rules/test_compose_board_3d.py
- tests/rules/test_import_3d_model.py
- tests/rules/test_model_from_datasheet.py
- tests/rules/test_site_licences.py
- tests/rules/test_site_models.py
- tools/board_sources.py
- tools/compose_board_3d.py
- tools/facts_store.json
- tools/import_3d_model.py
- tools/model_from_datasheet.py
- tools/site_licences.py
- tools/site_models.py
- tests/rules/test_composed_xiaos.py
- docs/tickets/OH-425-*
---

Boards were withheld from the hosted site for want of a licence, though Seeed also publish the board files of two of these XIAOs under one. This ticket ships five boards and changes no other board's licence.

- XIAO-ESP32-S3-DIP, -SMD and -SMD_PAD, XIAO-nRF52840-DIP and -SMD are composed from the board files in Seeed-Studio/OPL_Kicad_Library (CC BY-SA 4.0, pinned by commit) instead of drawing Seeed's own meshes, which carry no licence. The five boards draw four files: the S3's SMD and SMD_PAD share one. PROVENANCE.md 2k says what the LICENSE covers. OH-234, about Seeed's unlicensed archives, is not touched.

The two board files are the boards simulated: tests/rules/test_composed_xiaos.py holds their header pads to the pad maps by name. The thickness is the PCB solid's in Seeed's STEPs, not the 1.6 mm the files say, which is KiCad's default. A test reads it from those STEPs and skips by name where they are not in third_party/seeed-3d/, because no command here fetches them any more.

**Not drawn, and the page does not say so: the shield can.** Both XIAOs have a metal can over their radio parts. It is in Seeed's STEPs and in neither board file, so the composed boards show the parts under it. The composition's own `geometry` text says that, but the page shows no such caption: the owner removed it on 2026-09-05 (OH-168), and this ticket does not bring it back.

**Held: the Olimex ESP32-POE.** It was in this ticket until review on 2026-12-24 and is Withheld in tools/site_licences.py, so the hosted page keeps its footprint plate. It is a manifest row and still composes on a machine that has the file, as it did before. Composed, it draws 27 placements as nothing with no ABSENT entry saying why: among them the ESP32 module (U6), the Ethernet jack (LAN_CON1), the USB socket (USB-UART1), the microSD socket and both buttons (RST1, BUT1). A model without them reads as another board. What would release it:

1. each of those 27 is drawn, or has an ABSENT entry saying why not, and the module, the jack, the sockets, the buttons and the headers are among the drawn;
2. Apache-2.0 is admitted to SHIPPABLE, and the site's notice for the model carries the licence's text and a statement that the board file was changed (Apache-2.0 section 4);
3. that notice also reproduces the board file's own: "(C) 2025" on its silkscreen, on a board whose title block names OLIMEX Ltd. An earlier draft of PROVENANCE.md said the file had no notice, which was wrong.

Kept from that work: the row that turns TVS1's SOT-23-5 half round, which test_a_sot_on_a_kicad_row_is_turned_so_its_pin_one_is_kicads holds on the board as composed locally.

CLAUDE.md and tools/facts_store.json are lent by OH-149, and tools/compose_board_3d.py by OH-199. Both take them back when this lands.

**Note 2026-12-24:** Landed on master as b0dfb4f on 2026-12-24. CLAUDE.md and tools/facts_store.json go back to OH-149 and tools/compose_board_3d.py to OH-199. The hosted site draws these models from the next release.
