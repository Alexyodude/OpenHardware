---
id: OH-322
title: The HUZZAH32 and the ESP32-POE compose with parts nothing explains
status: blocked
priority: P2
created: '2026-12-03'
---

OH-248 made the Adafruit HUZZAH32 ESP32 Feather and the Olimex ESP32-POE manifest rows, so tools/compose_board_3d.py composes both. In an OCP venv (pip install cadquery-ocp, then python tools/compose_board_3d.py) tests/rules/test_compose_board_3d.py still fails on them, because tools/compose_board_3d.py, held by OH-199, has no reasons for their parts. CI installs no OCP and skips these tests.

What is missing:
1. ABSENT reasons for placements drawn as nothing: 8 on the HUZZAH32 (JP1, X1, JP3, CHG, D3, IC1 QFN24_4MM_SMSC, X4, X2 WROOM32_SKINNY) and 27 on the POE (LAN_CON1, RST1, L2, D5, USB-UART1, U7 SOT-563-6, BUT1, U6 ESP32-WROVER_MODULE and others). python tools/compose_board_3d.py --board B --check lists them. Fails test_every_composed_boards_placements_are_drawn_or_explained.
2. Then BODYLESS entries for both boards (test_each_manifest_board_counts_the_same_things_bodyless currently fails with a KeyError) and the POE's L2 (L_2016_MM, stated inductor, no row) in PASSIVES_NOBODY_MODELS (test_every_manifest_passive_is_drawn_as_the_kind_its_vendor_states).
3. The POE's TVS1 (SOT-23-5, OLIMEX_Diodes-FP) is turned 0, which puts its pad 1 at (1.30, -0.95), where KiCad's footprint puts it at -x, +y. That is a real drawing defect (test_a_sot_on_a_kicad_row_is_turned_so_its_pin_one_is_kicads).

The test file's own tables (EXPLAINS, INTO_HOLES, REFUSED_BY_SCHEMATIC, the lettering table) already name both boards as of OH-248.

DONE WHEN: with both boards fetched, the four tests above pass in an OCP venv, and every new ABSENT reason is read from the vendor's own file.

This ticket claims no file yet, because two open tickets may not claim one (rules/ticket-claims.md). tools/compose_board_3d.py is OH-199's (in progress). tests/rules/test_compose_board_3d.py is OH-248's until it lands, and OH-262 takes it next. Whoever takes this adds both with `tickets set --touch` once OH-199 is done and the test file is free.

**Note 2026-12-03:** Taken 2026-12-03 and given back; nothing edited. The ticket rests on OH-248's work, which is not on origin/master (d4f41fd): tools/board_manifest.py has no HUZZAH32 or ESP32-POE row (grep -i huzzah over tools/*.py finds only board_sources.py), webui/boards/ has neither board file, and tests/rules/test_compose_board_3d.py names neither board in EXPLAINS, INTO_HOLES or REFUSED_BY_SCHEMATIC, so the 'as of OH-248' tables are on OH-248's unlanded branch (origin has only master and wip/pre-move-20261115; no local branch or worktree carries it). OH-248 is in-progress. Without the rows compose_board_3d.py composes neither board, so none of the four tests can be made to fail first, let alone pass. Separately, tools/compose_board_3d.py is still OH-199's (in-progress), and no venv on this machine has cadquery-ocp. Set blocked: reopen when OH-248 has landed and OH-199 has done with or lent the composer; then claim tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py with set --touch, pip install cadquery-ocp in a worktree venv, fetch both boards (python tools/get_board_sources.py adafruit-huzzah32 olimex-esp32-poe) and run python tools/compose_board_3d.py --board B --check for the ABSENT lists.

**Note 2026-12-14:** Seen by OH-313, 2026-12-14, worktree wt-suite313 at 8d2364d: the HUZZAH32 and ESP32-POE rows are on master now (both compose), and with both boards fetched by get_board_sources.py the four tests this ticket names fail WITHOUT OpenCASCADE, so a checkout that fetches them is red, not only an OCP venv: placements_are_drawn_or_explained (8 on the HUZZAH32, the POE's list), each_manifest_board_counts_the_same_things_bodyless (KeyError 'Adafruit HUZZAH32 ESP32 Feather'), every_manifest_passive_is_drawn_as_the_kind_its_vendor_states (POE L2 L_2016_MM) and a_sot_on_a_kicad_row_is_turned_so_its_pin_one_is_kicads (POE TVS1 at (1.30, -0.95)). The block on OH-248 has lifted; tools/compose_board_3d.py is still OH-199's.

**Note 2026-12-25:** Still waiting, per MOI's blocked sweep: it waits on OH-199 to stop claiming tools/compose_board_3d.py, and nothing new has been written on the ticket since 2026-12-14. The sweep rechecks it on 2027-01-01; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tools/compose_board_3d.py, OH-536 to stop claiming tests/rules/test_compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-14. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
