---
id: OH-274
title: 'nRF52840 GPIO: IN does not read back and PIN_CNF does not reset to 0x2'
status: done
priority: P2
owner: oh-274-worker
created: '2026-11-05'
touches:
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/cortexm0/test_input_register*
- webui/boards/nrf52840.py
- tests/webui/test_nrf52840_gpio_in.py
---

Found 2026-11-05 under OH-64. webui/boards/nrf52840.py maps PIN_CNF[n] bit 0 onto DIR bit n with the core's map_field primitive; the rest of PIN_CNF is a plain word that starts at zero, where the PS (v1.7, 6.9.2) resets it to 0x00000002 -- INPUT = disconnect. Nothing reads its other fields yet, so no answer is wrong today, and the module's comment says so. GPIO_IN (0x510) is not modelled at all: a sketch reading a button or its own output back reads whatever the core's memory holds.

Done when: PIN_CNF resets to 0x2, IN reflects driven outputs and the board's inputs with the INPUT field's buffer-disconnect honoured (disconnected reads 0), and a test reads each back. Needs OH-64.

**Note 2026-12-03:** Skipped by the OH-263 batch (2026-12-03): the fix is in webui/boards/nrf52840.py, which OH-279 (open) claims. No touches stated here, a second claim being a collision the claim check fails.

**Note 2026-12-03:** Taken 2026-12-03 and given back; no code changed. Both halves need files other open tickets claim: the core half needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-311 (in-progress) took at 4c97fd2, and the board half needs webui/boards/nrf52840.py, which OH-279 claims and which waits on OH-311. Claiming either collides in check_ticket_claims. Shape worked out for whoever takes it after OH-311: port riscv32's map_input/drive_input (core/riscv32/cpu.h ~388-423, cpu.cc 436-485) to core/cortexm0 with the pad tests as (mask, value) pairs rather than bare masks, because nRF's INPUT bit is inverted (connected when PIN_CNF bit 1 is 0) and PULL is a 2-bit field (3 = pull-up, 1 = pull-down, which reads 0 like a floating pin). Read order per pin as riscv32: disconnected 0; DIR set reads OUT; driven reads its drive_input level; pull-up 1; else 0; a pin outside pads reads 0. Bump CORTEXM0_ABI_VERSION past whatever OH-311 leaves it at. Then in nrf52840.py install_port: map IN (0x510) with map_input over P0 (pads 0xFFFFFFFF) and P1 (pads 0xFFFF), PIN_CNF base 0x700 stride 4, and write 0x2 through each PIN_CNF after its map_field so the reset value holds (check write_word dispatches through the field); add drive_pins as esp32c3.py's (~920-962), which webui/api.py BoardSession.drive already looks for. OH-316 needs the same files in the same order.

**Note 2026-12-03:** Milestones (tick only after the check passes): M1 tests/cortexm0/test_input_register.py drives cortexm0 map_input/drive_input through every read-order case (disconnected reads 0, DIR set reads OUT, a driven pin reads its level, pull-up reads 1, pull-down and floating read 0, a pin outside pads reads 0, a write is ignored, remapping forgets the drive, an unreadable pad register faults) and fails against origin/master's core. M2 core/cortexm0 gains map_input/drive_input with (mask, value) pad tests at ABI 20 and M1 passes. M3 tests/webui/test_nrf52840_gpio_in.py asserts PIN_CNF[n] reads 0x2 after install on both ports, IN reads OUT for a connected output, a drive_pins level for a connected input, 1 for a pull-up and 0 for a disconnected buffer, and fails against origin/master's board. M4 webui/boards/nrf52840.py maps IN over P0 and P1, resets PIN_CNF to 0x2 and adds drive_pins; M3 and the existing nRF52840 suites pass. M5 python tools/checkall.py and bare pytest show no failure in a file this ticket changes.

**Note 2026-12-03:** M1 ticked: tests/cortexm0/test_input_register.py failed against origin/master's core (3 failed, 16 errors, map_input/drive_input missing) before any core change. M2 ticked: with map_input/drive_input at ABI 20 it passes 22/22, and tests/cortexm0 passes 329 with 22 skipped. The opus critic confirmed the shape with changes: OUT/DIR unreadable faults too, every map_* forgets an input at its address and map_input forgets a counter or stream there, is_plain_word refuses an input (its word is not writable), all tested. Its MAJOR point: a board function named drive_pins is discovered by api.py and then test_board_run.py and test_circuit.py require hold_volts, IO_MUX_PADS and SUPPLY, files OH-161 owns; so the board's function is drive_gpio, called directly by the board test, and joining the bench is a follow-up ticket. Known limit: an open-drain DRIVE (S0D1, H0D1, D0S1, D0H1) with its released side selected reads OUT here, where the part reads the outside or the pull.

**Note 2026-12-03:** M3 and M4 name the drive function drive_pins; it is drive_gpio, for the reason the M1/M2 note gives (api.py discovers drive_pins and then OH-161's catalogue tests demand bench attributes). Otherwise the milestones stand as written. M3 ticked: tests/webui/test_nrf52840_gpio_in.py failed 9 of 9 against the unchanged board (IN at 0x50000510 faulted, PIN_CNF read 0) and covers reset 0x2 on all 48 pins, IN 0 at reset while driven, a connected output reading OUT, an SDK-style output (DIR with INPUT disconnect) reading 0, a connected input reading its drive, pulls, drive_gpio as a whole statement across ports, an unknown GPIO refused, IN read-only. M4 ticked: with install_port mapping IN through map_input and writing 0x2 through each PIN_CNF, it passes 9 of 9, and tests/cortexm0 plus the four nRF suites plus test_board_run.py give 460 passed, 59 skipped.

**Note 2026-12-03:** Filed OH-350 for joining the page bench (SUPPLY with cited VIH/VIL, hold_volts, the pad table, then drive_gpio -> drive_pins). It claims nothing until taken, as OH-289 does, because every file it needs is held by an open ticket.

**Note 2026-12-03:** Architect review (sonnet) approved, and noted that an input whose OUT, DIR or pad is an input register, itself or another reading it back, recursed until the stack overflowed. The core now refuses to read a word through an input and faults at IN; the new test dumped core before the fix (c88b662). M5 ticked: bare pytest gives 5 failed, 2940 passed, 802 skipped, and all five are tests/rules/test_compose_board_3d.py failing on vendor CAD not in this worktree (third_party/arduino-uno/UNO-TH_Rev3e.brd), which is OH-250's. checkall gives the same five on its suite row; its claim row compared against a stale local master, and check_ticket_claims --base origin/master is OK. Every other checker is OK or SKIPPED for want of a PICSimLab source checkout. The ralph simplify step's cli.js at a C:/ path does not exist on this machine and was skipped, as was the findings.mjs precedent query. The deslop pass over the changed files found nothing to cut.

**Note 2026-12-03:** Landed on master in 8a4a0e168dc824593e5459ab933f68df184001ae.
