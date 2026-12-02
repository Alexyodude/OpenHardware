---
id: OH-234
title: 'For the owner: Seeed''s XIAO KiCad zips state no licence, carry a CC BY-SA
  logo, and the repo records their basis two contradictory ways'
status: done
priority: P2
owner: oh-234-a3
created: '2026-10-13'
touches:
- webui/boards/XIAO-ESP32-C5-DIP.json
- webui/boards/XIAO-ESP32-C5-SMD.json
- webui/boards/XIAO-ESP32-C6-DIP.json
- webui/boards/XIAO-ESP32-C6-SMD.json
- webui/boards/XIAO-MG24-DIP.json
- webui/boards/XIAO-nRF54LM20A-DIP.json
- webui/boards/XIAO-nRF54l15-DIP.json
- tools/import_pindefs.py
- tests/rules/test_import_pindefs.py
- webui/boards/XIAO-MG24-SMD.json
- webui/boards/XIAO-nRF54l15-SMD.json
- webui/boards/XIAO-nRF54LM20A-SMD.json
---

FOR THE OWNER: a licence decision, found by OH-231 (2026-10-13) and left for you by the stand-in, because it sets the basis behind committed board files.

Seeed's XIAO KiCad project zips, downloaded by hand from files.seeedstudio.com into the gitignored third_party/seeed-pcb/, feed two things: tools/import_pindefs.py traces their nets into committed board files (which MCU pin each pad reaches), and tools/compose_board_3d.py composes gitignored meshes from their copper, silkscreen and placements. The repository states their licence two contradictory ways:
- tools/compose_board_3d.py ~2395-2398 (PCB_CACHE) and tools/import_3d_model.py ~46-48: the archives "state no licence at all".
- tools/import_pindefs.py ~1998-2005, Package "seeed-pcb": "OSHW, per Seeed's XIAO series repository" -- but that GitHub repository is MIT and holds only footprints, not these zips' content.
The second string is copied into each traced board file's "licence" field: webui/boards/XIAO-ESP32-C5-DIP.json webui/boards/XIAO-ESP32-C5-SMD.json webui/boards/XIAO-ESP32-C6-DIP.json webui/boards/XIAO-ESP32-C6-SMD.json webui/boards/XIAO-MG24-DIP.json webui/boards/XIAO-MG24-SMD.json webui/boards/XIAO-nRF54LM20A-DIP.json webui/boards/XIAO-nRF54LM20A-SMD.json webui/boards/XIAO-nRF54l15-DIP.json webui/boards/XIAO-nRF54l15-SMD.json 

What the zips carry: no LICENSE file in any. The ESP32-C3, ESP32-C5, ESP32-C6, MG24 and nRF54LM20A zips (and the new STM32C5 zip, OH-231) carry a LOGO_CC_BY-SA_4.0 symbol reading "CC BY-SA 4.0" on their schematic sheets; the RP2350 and nRF54L15 zips carry none, yet both nRF54L15 board files carry the OSHW string. The ESP32-C3 zip feeds only the 3D model. Seeed also publishes the STM32C5's pin map under Apache-2.0 in its Zephyr board (platform-seeedboards).

OPTIONS:
1. Record "none stated" for every seeed-pcb zip, agreeing with the composer; regenerate the board files.
2. Accept the logo as a CC BY-SA 4.0 grant where it appears, and decide whether ShareAlike reaches the committed pin tables (facts) or the local meshes.
3. Ask Seeed.

OH-231 meanwhile records the STM32C5 zip as "none stated", with the logo noted as seen and not taken as a grant, and cites this ticket; it does not change the shared package or the other board files.

Claims: none until decided; tools/import_pindefs.py (OH-172's, lent to OH-231), tools/compose_board_3d.py and tools/import_3d_model.py (OH-163's, lent to OH-226) are borrowed when this starts.

**Note 2026-10-13:** 2026-10-13 (OH-231 evidence, corrected 2026-10-14 after the first version misreported the page): Seeed's site-wide https://wiki.seeedstudio.com/License/ page, which the XIAO STM32C5 wiki links, first read 2026-10-13 and fetched again 2026-10-14 (HTTP 200, 52,586 bytes). It has five sections. 'IMPORTANT NOTICE AND DISCLAIMER' says 'No license, express, implied or otherwise, is granted hereby under any patents, copyrights or other intellectual property rights of Seeed Studio or others.' and 'You should not alter, modify, copy, or otherwise misappropriate any Seeed Studio product, whether in whole or in part.'; 'board design files' appears only in its military-use clause. 'Documents and Images' says 'This work (product documents, tutorials and associated images) are licensed under a Creative Commons Attribution-ShareAlike 4.0 International License.' 'Software Library' says 'All demo software, code examples embedded in the document and any software libraray provided with the product document are licensed under MIT License unless otherwise specified.' 'Thirdparty content' says the resources 'also contains datasheets, software examples, images and other content copyrighted by 3rd party authors and companies' governed by their respective licenses. So the site's own page names CC BY-SA 4.0 for product documents, the same licence as the LOGO_CC_BY-SA_4.0 symbol reading 'CC BY-SA 4.0' on all six .kicad_sch files of XIAO_STM32C5_v1.0_SCH&PCB.zip (no LICENSE file in the zip), and it leaves open whether a KiCad archive on files.seeedstudio.com is a 'product document' (CC BY-SA 4.0), 'demo software' (MIT), third-party content, or none of these. The seeed-xiao-stm32c5 row records all of it and its licence name stays 'none stated'; which section covers the zip is the owner's decision, not this note's.

**Note 2026-12-03:** DECISION, made for the owner while they are away: option 1. Every seeed-pcb zip is recorded as 'none stated' (board_sources.NONE_STATED), the composer's reading and the one OH-231 already gave the STM32C5 zip. Why this one: it is the only option that states nothing the archives do not. Option 2 reads a schematic-sheet logo as a grant, and needs a legal call on whether ShareAlike reaches pin tables. Option 3 is outreach to Seeed, which only the owner can send. Option 1 rules out neither: if the owner later takes the logo as a grant, or Seeed answers, the string changes in one place and the board files are regenerated. The logo is recorded as seen and not taken as a grant, as on the STM32C5 row. Nothing changes in the composer or import_3d_model.py; both already say the archives state no licence.

**Note 2026-12-03:** MILESTONES. M1: a test in tests/rules/test_import_pindefs.py fails on the current tree because PACKAGES['seeed-pcb'].licence is the 'OSHW' string, and passes once it is NONE_STATED. M2: all ten traced XIAO board files carry 'none stated' for seeed-pcb, and no file under webui/boards or tools still has the string 'OSHW, per Seeed' (checked with grep). M3: the importer's own generator-match tests pass on the regenerated files (pytest tests/rules/test_import_pindefs.py). M4: python tools/checkall.py passes, apart from the known OCP pair. BLOCKED ON: tools/import_pindefs.py, its test and three SMD board files belong to OH-172, which is in progress (oh-172-11, slice 3). A loan was asked for over a session message. Claimed here: the seven unclaimed board files.

**Note 2026-12-03:** Borrows tools/import_pindefs.py, tests/rules/test_import_pindefs.py and the MG24, nRF54l15 and nRF54LM20A SMD board files from OH-172 (lent at 1985299). They go back when this lands.

**Note 2026-12-03:** MILESTONES: M1 done (new test red on 53a73db, green at 14b78ba). M2 done (grep finds no 'OSHW, per Seeed' in webui/boards or tools; all ten seeed-pcb board files say 'none stated'). M3 done (test_import_pindefs + test_board_sources + test_site_licences: 151 passed, 60 skipped). Review approved; deslop pass found nothing to remove. M4 pending: full-suite failures are being compared against a clean origin/master run.

**Note 2026-12-03:** MILESTONES: M4 done. Full suite at 0b6bfdb: 8 failed, 2694 passed. All 8 also fail on a clean origin/master (2643d34) worktree: five in test_compose_board_3d (no OCP here) and three 413/100-continue tests in test_emulator. The baseline had 13 failures, so this change adds none. The claim check against origin/master passes (262 tickets). The checkall FAIL row came from diffing against the stale local master. The baseline worktree /tmp/oh234-base is left for the owner to remove.

**Note 2026-12-03:** Landed on master; the five files lent by OH-172 (tools/import_pindefs.py, tests/rules/test_import_pindefs.py, webui/boards/XIAO-MG24-SMD.json, XIAO-nRF54l15-SMD.json, XIAO-nRF54LM20A-SMD.json) go back to OH-172.
