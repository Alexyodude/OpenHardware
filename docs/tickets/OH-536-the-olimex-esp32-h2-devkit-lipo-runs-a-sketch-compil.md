---
id: OH-536
title: The Olimex ESP32-H2-DevKit-LiPo runs a sketch compiled for it
status: open
priority: P2
created: '2026-12-25'
touches:
- tools/board_manifest.py
- tools/board_sources.py
- tools/build_compiler.py
- tests/webui/test_olimex_esp32h2_devkit_lipo_board.py
- tests/webui/olimex_esp32h2_devkit_lipo/**
- webui/arduino/variants/olimex_esp32h2_devkit_lipo/**
---

Slices 4 to 6 of docs/superpowers/plans/2026-12-25-chip-library.md, after the
chip itself. A compile recipe whose addresses come from the IDF headers, the
board as a manifest row, and a test that loads a sketch by the board's name:
SCK (GPIO10) blinks, UART0 prints, and delay(1) is a millisecond. Needs
webui/compile.py lent by OH-161 and PROVENANCE.md by OH-513. Then the effort
is written here: the H2's own cost against the C6's, with the importer and
shared module counted once and apart.
