---
id: OH-301
title: Fetched XIAO meshes centre on their topside pads, with the nRF52840 SMD's NFC
  pads underside (OH-298's item 1)
status: blocked
priority: P2
owner: oh-301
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

**Note 2026-12-03:** Taken and set blocked: nothing in the fix can land without a file another in-progress ticket holds, and each holder is working in it today. webui/static/board3d.js and tests/webui/test_board3d.py are OH-298's (taken 2026-12-03 06:08 for its items 2 and 3, which edit board3d.js too); tests/rules/test_import_board.py is OH-262's, which has uncommitted edits to it in its worktree now. The board file alone cannot land first: grouping pads 21/22 underside without nRF52840 in MODULE_BOARDS fails test_the_committed_xiao_board_files_state_the_importers_underside.

**Note 2026-12-03:** Correction to change 3: tools/get_board_sources.py is not where the module boards' sources are recorded and cannot be. It names no vendor (tests/rules/test_board_sources.py::test_the_fetcher_names_no_vendor) and records nothing; it fetches what tools/board_sources.py (OH-248's) lists. The XIAO module boards' URL and size are recorded in PCB_SOURCES in tools/compose_board_3d.py (OH-199's), which fetch_pcb downloads into third_party/seeed-pcb/ and size-checks. MG24 and nRF54LM20A are not in PCB_SOURCES either, so a fresh checkout skips them the same way today. The nRF52840 entry (URL and 6,259,390 bytes; fetch_pcb writes the zip's one .kicad_pcb as nRF52840.kicad_pcb whatever it is called, and refuses a zip with more than one, so check that zip holds exactly one) belongs in PCB_SOURCES once OH-199 is done. Add it to touches then.

**Note 2026-12-03:** Milestones. M1: XIAO-nRF52840-SMD.json groups pads 21 and 22 underside (group field only), and tests/rules/test_import_board_pads.py::test_the_committed_xiao_board_files_are_what_the_importer_writes passes with nRF52840 in MODULE_BOARDS against third_party/seeed-pcb/nRF52840.kicad_pcb. M2: PCB_SOURCES records the nRF52840 archive, and fetch_pcb('nRF52840') lands that board from a clean third_party/. M3: placeModel's outline branch centres on the topside pads (all pads where all are underside); a node test through PLACEMENT_PROBE fails on the all-pads centre, and a second case with every pad underside centres on all of them. M4: pytest and python tools/checkall.py pass. Unblocks when OH-298, OH-262 and OH-199 are done (or lend board3d.js, test_board3d.py, test_import_board.py and compose_board_3d.py); add them then with tickets set --touch.

**Note 2026-12-03:** lends webui/boards/XIAO-nRF52840-SMD.json to OH-218, whose item 1 regenerates all 25 XIAO board files from today's importer. It writes pads 21 and 22 (NFC1, NFC2) as header-column-2 and header-column-3, topside as header-top had them, so this ticket's change 2 still applies to the regenerated file. No session held OH-301 when OH-218 needed the file, so OH-218's session made this lend on OH-301's behalf while OH-301 is blocked; the file comes back when OH-218 lands.

**Note 2026-12-03:** webui/boards/XIAO-nRF52840-SMD.json comes back from OH-218, which landed as 6c93dca and is done (68a8f20). The regenerated file writes pads 21 and 22 (NFC1, NFC2) as header-column-2 and header-column-3, topside, so change 2 still applies to it.

**Note 2026-12-14:** Made by OH-349's session on OH-301's behalf: no session held OH-301. M1 above named tests/rules/test_import_board.py::test_the_committed_xiao_board_files_state_the_importers_underside, which OH-349 retired; it now names tests/rules/test_import_board_pads.py::test_the_committed_xiao_board_files_are_what_the_importer_writes (OH-218), which reads the same MODULE_BOARDS and compares every pad's group with the rest of the pad, so change 3's MODULE_BOARDS entry is what that test needs too. MODULE_BOARDS stays in tests/rules/test_import_board.py.

**Note 2026-12-25:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/board3d.js, OH-551 to stop claiming tests/webui/test_board3d.py, OH-199 to stop claiming tools/compose_board_3d.py, and nothing new has been written on the ticket since 2026-12-14. The sweep rechecks it on 2027-01-01; if that is not what blocks it, add a note saying what does.

**Note 2026-12-25:** lends webui/boards/XIAO-nRF52840-SMD.json to OH-290, whose generator change rewrites a sentence in it; dropped from touches until OH-290 lands, after which OH-301 claims it again. The owner allowed this lend on 2026-12-25; no session was working on OH-301, so another session wrote it.

**Note 2026-12-25:** webui/boards/XIAO-nRF52840-SMD.json is back from OH-290, which landed in 38343262 and is done. Only a sentence and the EN pad's caption were its business there; pads 21 and 22 are still topside, so change 2 still applies.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-199 to be done, OH-161 to stop claiming webui/static/board3d.js, OH-690 to stop claiming tests/webui/test_board3d.py, OH-536 to stop claiming tools/compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
