---
id: OH-594
title: Five comments send a reader to an ESP32 chip file for what the shared module
  says
status: blocked
priority: P3
created: '2026-12-25'
---

OH-537 moves the bodies of `install_memory` and `install_gpio_in` out of
`webui/boards/esp32c3.py` and `esp32c5.py` into
`webui/boards/esp32_riscv.py`, and leaves one call to the shared function in
each chip file. The long explanations go with the bodies. Five comments still
send a reader to the chip file or to a bare function name for them:

- `webui/api.py:1539`, `install_gpio_in` says why a bench drive wins
- `tests/riscv32/test_esp32c3_board.py:267`, `install_memory` explains the fault
- `tests/riscv32/test_esp32c3_board.py:735`, `install_gpio_in` names the
  floating pins
- `tests/riscv32/test_esp32c5_board.py:571`, `install_memory` says why it maps
  two regions
- `tests/riscv32/test_esp32c5_board.py:1039`, `install_gpio_in` says which pins
  come out with their input off

Read each against the text as it stands after OH-537, and name the file that
holds it now. Some of what they name may have stayed in the chip file, so
check before changing it. Only comments change.

Blocked until OH-537 lands and OH-161, which claims all three files, gives
them back.
