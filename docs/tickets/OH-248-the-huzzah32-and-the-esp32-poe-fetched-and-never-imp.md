---
id: OH-248
title: 'The HUZZAH32 and the ESP32-POE, fetched and never imported, become manifest
  boards: three twin layers on a chip with no core'
status: done
priority: P2
owner: oh-248
created: '2026-11-05'
touches:
- webui/boards/Olimex ESP32-POE.json
- tools/board_manifest.py
- tools/board_sources.py
- tests/rules/test_board_manifest.py
- webui/boards/Adafruit HUZZAH32 ESP32 Feather.json
- webui/boards/catalogue.py
- tests/webui/test_board_catalogue.py
- README.md
- tests/webui/test_pin_view.py
- tools/site_licences.py
- tests/rules/test_compose_board_3d.py
- tests/rules/test_import_pindefs.py
---

Slice of OH-174 (its fourth: 'the other two fetched sources, HUZZAH32 and ESP32-POE'). Filed 2026-11-05 with no claims; take it and claim with tickets.py set --touches.

tools/board_sources.py fetches adafruit-huzzah32 (Adafruit-HUZZAH32-ESP32-Feather-PCB: 'Adafruit HUZZAH32 ESP32 Feather.brd', EAGLE 6.6.0 XML) and olimex-esp32-poe (OLIMEX/ESP32-POE HARDWARE/, KiCad revisions B1 to M2; OH-198 made its KiCad 5 revisions read). Neither is a row in tools/board_manifest.py, so neither is in webui/boards/ or in the TWINS section of tools/inventory.py. Both vendors' pins are already on disk: third_party/bsp/arduino-esp32/variants/feather_esp32/ and variants/esp32-poe/.

Both are the classic ESP32 (Xtensa LX6), which has no core and is not in catalogue.FIRMWARE_VERIFIED, so they reach three layers (geometry, model, pins) and their runs cell reads ESP32:no. That is the order OH-174 gives: boards whose chip runs first, then boards that wait for a core. Whether a manifest row may name a chip with no core, and what the page shows for one, is part of this ticket; rules/board-claims.md is what the board must not overstate.

KNOWN BEFORE STARTING. (1) Licence: the HUZZAH32 repository's licence.txt is CC BY-SA 3.0 Unported (registry row, read 2026-08-25) -- the kind of question OH-234 raises for Seeed's files -- and ShareAlike reaches what is derived from the design files; decide, by rules/licence-hygiene.md, what of a derived board file may be committed before writing one. Olimex's ESP32-POE is Apache-2.0 (its sibling ESP32-POE-ISO has no LICENSE file, only a Licensee.pdf, and is out of scope). (2) The registry's own cell calls the HUZZAH32 .sch 'proprietary binary'; the .brd on disk is EAGLE XML, and OH-23's note already corrected the same mistake for three vendors. Check the .sch before relying on it for nets. (3) Which ESP32-POE revision is the board: the newest (M2, KiCad 7) unless a reason is written down. (4) OH-198 records that the PoE's KiCad 5 revisions B1 to I mark LAN_CON1, the RJ45, virtual, and that this is not read as not fitted.

DONE WHEN both boards are manifest rows that pass board_manifest.py --check, each pad names its chip pin or says why not, compose_board_3d.py composes each from its own file (as OH-180 did the Thing Plus), TWINS lists both with runs ESP32:no, and nothing on the page or in the catalogue claims either runs firmware.

**Note 2026-12-03:** MILESTONES. M1: a new test in tests/rules/test_board_manifest.py that fails at 4b3749a holds both boards as manifest rows, and python tools/board_manifest.py --check passes for both. M2: both board files are written by board_manifest.py, and every header pad names its chip pin or carries a reason (the row's reasons, or the pin table's not_gpio). M3: compose_board_3d.py composes each board from its own vendor file, or, with cadquery-ocp absent here, that is shown SKIPPED and recorded with what would run it. M4: python tools/inventory.py TWINS lists both boards with runs ESP32:no, check_board_claims.py passes, and nothing in catalogue.FIRMWARE_VERIFIED or BOARD_FIRMWARE_VERIFIED names the ESP32 or either board. M5: python tools/checkall.py and pytest show no failure beyond the baseline taken at 4b3749a.

**Note 2026-12-03:** Borrows webui/boards/catalogue.py and tests/webui/test_board_catalogue.py from OH-210 for the ESP32 CHIPS entry test_every_rows_chip_is_the_catalogues needs; they go back when this lands.

**Note 2026-12-03:** M1 passed: three new tests in tests/rules/test_board_manifest.py (the HUZZAH32's pins, the ESP32-POE's pins, the two modules read off their own pages) fail at origin/master, where neither row exists, and pass here; board_manifest.py --check passes for both. M2 passed: both webui/boards JSONs are written by board_manifest.py; HUZZAH32 21 of 28 pads name a GPIO from arduino-esp32's feather_esp32 variant, 7 are null with reasons (14 and EN carry the row's reasons); ESP32-POE 16 of 20 name a GPIO, 4 are power or /ESP_EN. Fixed on the way: test_no_row_inherits_its_chips_evidence assumed every row's chip is in FIRMWARE_VERIFIED; a chip no core runs is now held to no evidence at all. olimex-esp32-poe now fetches LICENSE beside HARDWARE, since its licence cell names that file.

**Note 2026-12-03:** M3 passed: tools/compose_board_3d.py --board composes each board from its own vendor file (HUZZAH32 1,707,392 bytes of glTF, ESP32-POE 2,592,144; gitignored), and inventory TWINS reads 'file composed' for both. It needed cadquery-ocp 7.9.3.1.1 with vtk 9.6.2, in a throwaway venv with --system-site-packages: the 8.0.1.1.0 on this machine's python 3.14 has no OCP.TDF.TDF_LabelSequence (the same finding as OH-245). M4 passed: inventory TWINS lists both boards with runs ESP32:no; check_board_claims OK (202 surfaces, 20 claims, neither board nor ESP32 among them); ESP32 is in catalogue.CHIPS as Xtensa LX6 and in neither FIRMWARE_VERIFIED nor BOARD_FIRMWARE_VERIFIED, which test_the_first_esp32_boards_are_its_rows_and_claim_no_firmware holds.

**Note 2026-12-03:** M5 diagnosis: checkall exited 1 on its ticket_claims row because check_ticket_claims defaults to --base master and this worktree's local master is 95 commits behind origin, so other tickets' work on master read as OH-248's. After rebasing onto origin/master, 'python tools/check_ticket_claims.py --base origin/master' is OK (284 tickets). The full pytest is rerunning on the rebased tree.

**Note 2026-12-03:** Filed OH-300 for the stale-base claim check found while diagnosing M5.

**Note 2026-12-03:** Borrows tests/webui/test_pin_view.py from OH-161 and tools/site_licences.py from OH-245 (lends c5fd292, 5d7d874): the board count becomes 40, the two manifest-row tests keep only rows whose chip is in FIRMWARE_VERIFIED, and BOARD_MODELS gains the two composed GLBs. Both go back at landing.

**Note 2026-12-03:** Borrows tests/rules/test_import_pindefs.py, free since OH-202 landed (386b013): its pad count reads 40 files, 624 naming, 220 supplies, 47 specific, 891 in all, with the two new boards' share named in each history sentence. It goes back to nobody at landing, OH-202 being done; OH-199 lends tests/rules/test_compose_board_3d.py to OH-248 once OH-262 lands, and takes it back from OH-248's landing commit.

**Note 2026-12-03:** Claims tests/rules/test_compose_board_3d.py now rather than after OH-262: OH-262 narrowed to tools/eagle.py (34b9bc2) and no longer lists it, and it was unclaimed on origin. The change is EXPLAINS' two entries only, as agreed with OH-199's session; the HUZZAH32 refuses nothing and the POE refuses the five Olimex parts it shares with the C6-EVB. Goes back to OH-199 at landing with a takes-back note there. Rebased over OH-218 (6c93dca): the pad totals are now 648 named, 227 supplies, 922 in all.

**Note 2026-12-03:** Compose tests in an OCP venv (decided by an opus critic): the test file now names the two boards in EXPLAINS, INTO_HOLES (POE BUT1's two 0.7 mm holes: ink 5, text 1), REFUSED_BY_SCHEMATIC (HUZZAH32 none; POE its 13 NA parts and D2's BAT54) and the lettering table (POE's 4 knockout references). What needs tools/compose_board_3d.py, held by OH-199, goes to a follow-up ticket: ABSENT reasons for 8 HUZZAH32 and 27 POE placements, then BODYLESS and PASSIVES_NOBODY_MODELS (POE L2 L_2016_MM), and TVS1's SOT-23-5 turn. In this worktree only these two boards are fetched, so the filled-polygon, lettering and INTO_HOLES completeness checks and the three Uno tests fail on what is not fetched; CI installs no OCP and skips them all.

**Note 2026-12-03:** tests/rules/test_import_pindefs.py is out of this ticket's touches again. OH-218 (in progress) claims it on origin/master, and two open claims on one file fail check_ticket_claims. This ticket's change there is 1940197's four counts (40 files, 648 naming, 227 supplies, 47 specific), already rebased onto OH-218's 6c93dca. OH-218's session has been asked to lend it; it is claimed again only once lent or once OH-218 is done, and given back after landing.

**Note 2026-12-03:** Follow-up filed as OH-322 (on origin/master at 3bd57ee): the ABSENT reasons for 8 HUZZAH32 and 27 POE placements, BODYLESS and PASSIVES_NOBODY_MODELS (the POE's L2), and TVS1's SOT-23-5 turn, all in tools/compose_board_3d.py, which OH-199 holds. OH-322 claims no file until OH-199 is done and the compose test is free. The simplify step ran three times against origin/master. The first two stopped before any pass, because their test commands failed on what this worktree does not fetch: the compose tests (other boards' sources) and the S3 JTAG pindefs test (third_party/bsp/zephyr). The third deselected those, and its pass 1 changed nothing (+1031 -33 before and after).

**Note 2026-12-03:** Claims tests/rules/test_import_pindefs.py now that OH-218 is done (68a8f20); its count bump for the HUZZAH32 and the ESP32-POE is OH-248's.

**Note 2026-12-03:** Landing came back: the claim check failed after rebasing onto cfe97db, which gave OH-305 tests/rules/test_compose_board_3d.py while OH-248's claim on it was still only on this branch. OH-305 lent it for the landing in b5d3908, at its session's request; it goes back to OH-305, not OH-199, when OH-248 is done.

**Note 2026-12-03:** Landed on origin/master as 9e3d733. Gives back: tests/webui/test_pin_view.py to OH-161, tools/site_licences.py to OH-245, tests/rules/test_compose_board_3d.py to OH-305 (lent in b5d3908); tests/rules/test_import_pindefs.py to nobody (OH-218 is done; OH-276 claims it next); webui/boards/catalogue.py and tests/webui/test_board_catalogue.py came from OH-210, which is done. No tickets sync was run: this repository's tickets tool has no sync subcommand.
