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
- tests/webui/test_circuit.py
- tests/webui/test_compile.py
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
- tools/import_pindefs.py
- tests/rules/test_import_pindefs.py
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

**Note 2026-12-25:** claims tools/import_pindefs.py and its test now that OH-290 is done. The board's own file writes a resistor's value with its package and marks unfitted parts NA, and the importer has to read both to trace this board's pads.

**Note 2026-12-29:** gives webui/static/emulator.js back, and only that file; every other claim stays. Decided in the owner's name, in answer to OH-649's worker: no running session holds this ticket, it has landed nothing on that file, and a queue of tested patches waits for it, OH-503 first. The branch oh-536-snap5 changes one comment line there (webui/boards/esp32c*.py becomes esp32*.py). Claim the file again before editing it, that line included.
