---
id: OH-274
title: 'nRF52840 GPIO: IN does not read back and PIN_CNF does not reset to 0x2'
status: in-progress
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
---

Found 2026-11-05 under OH-64. webui/boards/nrf52840.py maps PIN_CNF[n] bit 0 onto DIR bit n with the core's map_field primitive; the rest of PIN_CNF is a plain word that starts at zero, where the PS (v1.7, 6.9.2) resets it to 0x00000002 -- INPUT = disconnect. Nothing reads its other fields yet, so no answer is wrong today, and the module's comment says so. GPIO_IN (0x510) is not modelled at all: a sketch reading a button or its own output back reads whatever the core's memory holds.

Done when: PIN_CNF resets to 0x2, IN reflects driven outputs and the board's inputs with the INPUT field's buffer-disconnect honoured (disconnected reads 0), and a test reads each back. Needs OH-64.

**Note 2026-12-03:** Skipped by the OH-263 batch (2026-12-03): the fix is in webui/boards/nrf52840.py, which OH-279 (open) claims. No touches stated here, a second claim being a collision the claim check fails.

**Note 2026-12-03:** Taken 2026-12-03 and given back; no code changed. Both halves need files other open tickets claim: the core half needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-311 (in-progress) took at 4c97fd2, and the board half needs webui/boards/nrf52840.py, which OH-279 claims and which waits on OH-311. Claiming either collides in check_ticket_claims. Shape worked out for whoever takes it after OH-311: port riscv32's map_input/drive_input (core/riscv32/cpu.h ~388-423, cpu.cc 436-485) to core/cortexm0 with the pad tests as (mask, value) pairs rather than bare masks, because nRF's INPUT bit is inverted (connected when PIN_CNF bit 1 is 0) and PULL is a 2-bit field (3 = pull-up, 1 = pull-down, which reads 0 like a floating pin). Read order per pin as riscv32: disconnected 0; DIR set reads OUT; driven reads its drive_input level; pull-up 1; else 0; a pin outside pads reads 0. Bump CORTEXM0_ABI_VERSION past whatever OH-311 leaves it at. Then in nrf52840.py install_port: map IN (0x510) with map_input over P0 (pads 0xFFFFFFFF) and P1 (pads 0xFFFF), PIN_CNF base 0x700 stride 4, and write 0x2 through each PIN_CNF after its map_field so the reset value holds (check write_word dispatches through the field); add drive_pins as esp32c3.py's (~920-962), which webui/api.py BoardSession.drive already looks for. OH-316 needs the same files in the same order.
