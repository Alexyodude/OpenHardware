---
id: OH-536
title: The Olimex ESP32-H2-DevKit-LiPo runs a sketch compiled for it
status: in-progress
priority: P2
owner: chat/oh-536
created: '2026-12-25'
touches:
- tools/board_manifest.py
- tools/board_sources.py
- tools/build_compiler.py
- tests/webui/test_olimex_esp32h2_devkit_lipo_board.py
- tests/webui/olimex_esp32h2_devkit_lipo/**
- webui/arduino/variants/olimex_esp32h2_devkit_lipo/**
- webui/compile.py
- webui/static/emulator.js
- tests/webui/test_circuit.py
- tests/webui/test_compile.py
- webui/static/emulator.html
- webui/static/clock.js
- webui/boards/esp32h2.py
- webui/boards/esp32h2_regs.py
- webui/boards/catalogue.py
- webui/boards/Olimex ESP32-H2-DevKit-LiPo.json
- tests/webui/test_board_catalogue.py
- tests/rules/test_board_claims.py
- tests/webui/test_clock.py
- tests/rules/test_compose_board_3d.py
- docs/architectures.md
- docs/features/chip-library.md
- PROVENANCE.md
- tests/rules/test_board_manifest.py
- README.md
- tools/compose_board_3d.py
---

Slices 4 to 6 of docs/superpowers/plans/2026-12-25-chip-library.md, after the
chip itself. A compile recipe whose addresses come from the IDF headers, the
board as a manifest row, and a test that loads a sketch by the board's name:
SCK (GPIO10) blinks, UART0 prints, and delay(1) is a millisecond. Needs
webui/compile.py lent by OH-161 and PROVENANCE.md by OH-513. Then the effort
is written here: the H2's own cost against the C6's, with the importer and
shared module counted once and apart.

**Note 2026-12-25:** Taken by the chat session that filed it, in the worktree `oh-536`, so please do not hand it out. That session had also built OH-535 on its own before finding it done here. Its version is dropped and master's stands. As a cross-check its 18 ESP32-H2 tests, written separately from the TRM and IDF headers, ran against master's module: 16 passed, and two failed only for `ISA` and `CPU_HZ`, names master's module leaves out.

**Note 2026-12-25:** Claim extended with the files slices 4 and 5 touch, each unclaimed or lent by OH-161 today.
