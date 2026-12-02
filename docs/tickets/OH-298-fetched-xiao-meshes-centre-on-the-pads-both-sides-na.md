---
id: OH-298
title: Fetched XIAO meshes centre on the pads both sides name, and a refused placement
  is said on the page (OH-218's items 2 and 4)
status: done
priority: P2
owner: oh-298
created: '2026-12-03'
touches:
- webui/static/board3d.js
- webui/static/board3d-panel.js
- webui/static/emulator.html
- tests/webui/test_board3d.py
---

Split from OH-218, which could not do these because OH-161 holds webui/static/board3d.js and emulator.js.

1. Fetched SMD meshes are still centred on every pad, underside ones included, so their castellation metal sits about 0.3 mm off its pads (ESP32-S3 +0.315 mm, nRF52840 -0.306 mm). Centring on topside pads alone would fix the SAMD21, RP2040 and S3 SMDs but push the nRF52840 further off, because its NFC1/NFC2 pads' side is not stated (Seeed publishes no board file for that chip). State `header_pads` for fetched meshes in tools/import_3d_model.py, or the nRF52840's NFC pads' side, and centre on pads both sides name. Since OH-218 the XIAO-nRF54LM20A-DIP board file has its castellations 1-14 and 23-31 (it had only its underside test points), so its fetched mesh now centres on all 37 pads; look at it on the page.
2. A refusal in `placeModel` (no turn lands the pads; names disagree; no PCB thickness) is thrown inside `loadModel`, which is not awaited, so it reaches only the browser console: the slab stays and nothing on the page says why. Show it.
3. LOW, from OH-216's confirm review: `>=` for `>` in the names-disagree check (`crossed.length > chosen.named`) would refuse a model whose names share nothing with its board, which the docstring says the outline places; and board3d.js's "One such pad is not that" reads as if a single crossed pad were always tolerated.

Done when every fetched mesh is centred on pads both sides name (or says which it cannot be and why), a placement refusal is shown on the page, and both lows are fixed or each says why not.

**Claims nothing yet.** Its fix needs `webui/static/board3d.js` (held by OH-161), `webui/static/emulator.js`, `tools/import_3d_model.py` (held by OH-260); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds them with `tickets set --touch` once their holders are done.

**Note 2026-12-03:** Not taking tools/import_3d_model.py (OH-263 holds it now, not OH-260): the nRF52840's NFC pads' side is stated instead. The premise 'Seeed publishes no board file for that chip' is out of date: Seeed's wiki serves https://files.seeedstudio.com/wiki/XIAO-BLE/Res/260828_Seeed_Studio_XIAO_nRF52840_v1.2.zip (6,259,390 bytes), whose 'Seeed Studio XIAO nRF52840 v1.2.kicad_pcb' (sha256 4d0a45f2...e167) has NFC1 and NFC2 as SMD test pads on B.Cu only. tools/import_board.py, given that board as the module, puts pads 21 (NFC1) and 22 (NFC2) under the module, as it already does for the two nRF54 boards. emulator.js is not needed: the page note is board3d-panel.js's.

**Note 2026-12-03:** Milestones. M1: XIAO-nRF52840-SMD.json groups NFC1/NFC2 underside, and test_the_committed_xiao_board_files_state_the_importers_underside holds it against Seeed's nRF52840 board (MODULE_BOARDS). M2: a fetched mesh (no header_pads) is centred on its board file's topside pads; a node test fails on the old all-pads centre. M3: a placement refusal is caught, the slab kept, and the reason shown on the page (describe().refused and the panel's note); a node test fails without it. M4: the two lows: a model whose names share nothing with its board is placed (test), and the docstring says when a crossed pad is tolerated. M5: pytest and tools/checkall.py pass; the real fetched meshes' castellation test run where the meshes can be built, or says why not.

**Note 2026-12-03:** Milestones revised after the opus critic's review. M1 and M2 (item 1) moved to OH-301: topside centring makes the nRF52840 SMD worse (-0.306 to -0.540 mm) until its NFC pads are underside, and that board file's test (MODULE_BOARDS in tests/rules/test_import_board.py) is OH-262's, so the three land together there. Measured: topside centring with the NFC flip brings S3-SMD +0.315 -> -0.061, SAMD21-SMD -0.018 -> +0.003, nRF52840-SMD -0.306 -> -0.061 (per-mesh bias; each DIP twin unchanged). The item's nRF54LM20A-DIP premise does not hold in this tree: its board file still has only its 14 underside pads (OH-218's castellations have not landed), so topside centring would change nothing for it. M3: a placement refusal (no PCB thickness; no turn lands; names disagree) is caught in loadModel, and only those, the slab kept, describe().placement = {by: 'refused', reason}, and the panel shows it in #board-pins-fallback, hidden again on the next drawn board without erasing a WebGL failure; node tests fail without it. M4: the two lows, a name-disjoint model placed by header pads (fails with >=), and the docstring states when a crossed pad is tolerated. M5: pytest and tools/checkall.py pass.

**Note 2026-12-03:** Filed OH-304 (P3): two draws of one board while its mesh is in flight both pass loadModel's name-only guard and place the model twice, found by the critic while reviewing M3.

**Note 2026-12-03:** M3 done: placeModel's three refusals throw PlacementRefused; loadModel catches only those, keeps the slab, sets describe().placement = {by: 'refused', reason} and sends 'model-refused' on the canvas; board3d-panel.js listens once in mountBench and shows it in #board-pins-fallback for the board on screen, hidden on the next drawn board and at reload's three early exits, never over the WebGL failure's sentence. Held by test_a_refused_placement_keeps_the_footprint_and_tells_the_page_why, test_a_failure_that_is_not_a_refusal_still_throws and test_a_refused_model_is_said_under_the_canvas_until_the_next_board_is_drawn, each seen red (the instanceof guard, the !scene guard and each early-exit hide mutated out one at a time). M4 done: the > is kept and says why, the docstring states the rule, and test_a_model_whose_names_share_nothing_with_its_board_is_placed_by_its_pads fails with >=. Reviewed by an architect pass: APPROVE; its two test gaps (non-refusal throw, early exits) are the two tests added after it.

**Note 2026-12-03:** Landing came back: rebase, the board3d tests (118 passed) and the claim check passed, but the push lost the race to master twice, and on the third try the landing agent chained fetch, rebase, test, check and push into one command, which the auto-mode classifier refused. Nothing landed. Re-handed with every command issued on its own, as the landing sequence says.

**Note 2026-12-03:** Done. Items 2 and 3 landed in 9118f92: placeModel's three refusals throw PlacementRefused, which loadModel alone catches, keeping the footprint; describe().placement says {by: 'refused', reason}, and the panel says it under the canvas for the board on screen. landOnHeaderPads keeps crossed > named, and a tie of names, none of either included, is placed. Item 1 moved to OH-301, because topside centring needs the nRF52840 NFC pads' flip and OH-262's test file. The nRF54LM20A-DIP premise did not hold: its board file has only its 14 underside pads. Found on the way: OH-304. webui/static/board3d.js goes back to OH-161.
