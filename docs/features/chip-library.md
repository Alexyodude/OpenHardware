# Feature ledger: chip library

Strategy: `docs/superpowers/plans/2026-12-25-chip-library.md`. Parsed by
`tools/ledger.py`, so this file holds one table.

- **SVD** is `espressif/svd` at `be20aa1`, Apache-2.0.
- **IDF** is ESP-IDF v5.5's own headers at `8c750b0`.
- **C6** is `webui/boards/esp32c6.py`, itself held to firmware by its tests.
- **GCC** is a sketch compiled against the board's own Arduino variant.

| id | tier | oracle | tolerance | status | fixture |
|---|---|---|---|---|---|
| chiplib.svd.read | F0 | IDF | exact | done | tests/rules/test_import_svd.py |
| chiplib.svd.compare | F0 | IDF | exact | done | tests/rules/test_import_svd.py |
| chiplib.blocks.same-calls | F0 | C6 | exact | done | tests/webui/test_esp32_riscv.py |
| chiplib.h2.registers | F0 | IDF | exact | done | tests/rules/test_import_svd.py |
| chiplib.h2.pads | F0 | ESP32-H2 TRM v1.2 table 6.13-1 | exact | done | tests/webui/test_esp32h2_board.py |
| chiplib.h2.blink | F0 | GCC | exact | planned | - |
| chiplib.h2.uart | F0 | GCC | exact | planned | - |
| chiplib.h2.delay | F1 | GCC | one poll loop | planned | - |
