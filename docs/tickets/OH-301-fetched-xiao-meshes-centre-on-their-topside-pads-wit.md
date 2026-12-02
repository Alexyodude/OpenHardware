---
id: OH-301
title: Fetched XIAO meshes centre on their topside pads, with the nRF52840 SMD's NFC
  pads underside (OH-298's item 1)
status: open
priority: P2
created: '2026-12-03'
touches:
- webui/boards/XIAO-nRF52840-SMD.json
---

Split from OH-298, whose item 1 this is. OH-298 could not land it whole: the board file and the test that holds it must change together, and the test's file is OH-262's.

Fetched (non-composed) XIAO meshes are centred on every placed pad, underside ones included (the outline branch of `placeModel`, webui/static/board3d.js), so their castellation metal sits off its pads. Measured under node with the page's own JS (mean carved-metal centroid minus pad, topside pads, mm): S3-SMD and S3-SMD_PAD +0.315, nRF52840-SMD -0.306, SAMD21-SMD -0.018; each DIP twin 0.000 (SAMD21) or -0.064 (S3, nRF52840), a per-mesh bias.

Three changes, landed together so no board gets worse between them:
1. `placeModel`'s outline branch centres on `setBy` (the topside pads; every pad where all are underside) instead of every placed pad. Alone, this takes S3-SMD to -0.061 and SAMD21-SMD to +0.003, but nRF52840-SMD to -0.540, because its NFC1/NFC2 (pads 21, 22) are grouped header-top.
2. webui/boards/XIAO-nRF52840-SMD.json groups pads 21 and 22 `underside`, its group field only, as OH-216 (1efa71e) did. Evidence: Seeed's wiki serves https://files.seeedstudio.com/wiki/XIAO-BLE/Res/260828_Seeed_Studio_XIAO_nRF52840_v1.2.zip (6,259,390 bytes); its 'Seeed Studio XIAO nRF52840 v1.2.kicad_pcb' (sha256 4d0a45f2427ba6750d1017441a266375ef59ea2088825e4dc96eeb507a75e167) has NFC1/NFC2 on B.Cu only, and tools/import_board.py with that board as --module puts SMD pads 15-22 under the module (15-20 without it; the DIP gets none either way). With 1 and 2, nRF52840-SMD measures -0.061, its DIP's bias.
3. `"nRF52840": "nRF52840"` in `MODULE_BOARDS` (tests/rules/test_import_board.py), or test_the_committed_xiao_board_files_state_the_importers_underside fails on 2. Record where third_party/seeed-pcb/nRF52840.kicad_pcb comes from (URL, size, sha256 above) where the other module boards' sources are recorded, so a fresh checkout does not skip it silently: tools/get_board_sources.py is unclaimed; tools/import_pindefs.py is OH-202's.

Tests: a node test through PLACEMENT_PROBE in tests/webui/test_board3d.py, where a synthetic fetched mesh (no header_pads) with off-centre underside pads is centred on its topside pads (fails on the all-pads centre), and a second case where every pad is underside centres on all of them (XIAO-nRF54LM20A-DIP today). For RP2040, MG24 and nRF54LM20A, which carve no metal, compare the PCB centre with the topside pads' middle.

**Claims only the board file.** Add with `tickets set --touch` once their holders are done: webui/static/board3d.js (OH-161; OH-298 borrowed and returns it), tests/rules/test_import_board.py (OH-262), tests/webui/test_board3d.py (OH-298 until it lands).

**OH-218 must know:** its item 1 regenerates the XIAO board files with --module; run without nRF52840 in MODULE_BOARDS, it puts NFC1/NFC2 back on top. Note this on OH-218 when this lands.
