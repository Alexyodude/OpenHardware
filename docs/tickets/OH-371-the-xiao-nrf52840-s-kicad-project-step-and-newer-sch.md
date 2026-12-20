---
id: OH-371
title: The XIAO nRF52840's KiCad project, STEP and newer schematics on Seeed's wiki
  have no board-sources row
status: done
priority: P3
created: '2026-12-20'
touches:
- tools/board_sources.py
- tests/rules/test_board_sources.py
---

Found under OH-331, 2026-12-20. Seeed's XIAO nRF52840 wiki page (https://wiki.seeedstudio.com/XIAO_BLE/, read 2026-12-20) no longer links the v1.1 schematic PDF that OH-331 registered as seeed-xiao-nrf52840-schematic. It now links more than that, and tools/board_sources.py has no row for any of it. Each was downloaded and opened in a scratch directory on 2026-12-20:

- Sense: Seeed_Studio_XIAO_nRF52840_PDF.pdf, 646,363 bytes, a schematic with a text layer.
- Sense: Seeed-Studio-XIAO-nRF52840V1.1-KiCad-Project-260105.zip, 545,981 bytes. It holds three .kicad_sch, a .kicad_pcb in KiCad 9's format (1,241,738 bytes) and one -eagle-import.kicad_sym, and no .kicad_mod. It carries a LOGO_CC_BY-SA_4.0 symbol, which was seen and not taken as a grant (cf. OH-234).
- seeed-studio-xiao-nrf52840-3d-model.zip, 8,849,412 bytes, holding XIAO-nRF52840 v15.step (2,629,097 bytes).
- Plain board: Res/260828_XIAO_nRF52840.pdf, 236,331 bytes, and Res/260828_Seeed_Studio_XIAO_nRF52840_v1.2.zip.

The URLs are on the wiki page. Each file's size and sha256 should be read again on the day the row is written, not copied from here.

Done when: tools/board_sources.py has rows for these, as OH-231 did for the XIAO STM32C5 -- each a pinned https-file (OH-331's transport, which fetches one file against its size and sha256) or a pinned https-archive, with its artefact grades OPENED and its licence as stated or NONE_STATED -- and tests/rules/test_board_sources.py holds each pin and grade. tools/board_sources.py and tests/rules/test_board_sources.py are claimed by OH-331 until it gives them back, so no touches are stated here: claim them with tickets set --touch when taking this.

**Note 2026-12-20:** Landed as 0f32aef (rebased onto origin/master): five rows added to tools/board_sources.py, two pinned HTTPS_FILE PDFs the fetcher accepts and three HTTPS_ARCHIVE zips with size and sha256 in the row, all checked against the downloads 2026-12-20; python tools/checkall.py: all 12 checks pass.
