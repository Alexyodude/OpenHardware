---
id: OH-322
title: The HUZZAH32 and the ESP32-POE compose with parts nothing explains
status: in-progress
priority: P2
owner: oh-322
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
