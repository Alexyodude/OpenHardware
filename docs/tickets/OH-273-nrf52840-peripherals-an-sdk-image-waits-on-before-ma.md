---
id: OH-273
title: 'nRF52840 peripherals an SDK image waits on before main: CLOCK, POWER, NVMC,
  FICR/UICR'
status: in-progress
priority: P2
owner: oh-273
created: '2026-11-05'
touches:
- docs/tickets/OH-273-*
- webui/boards/nrf52840.py
- tests/webui/test_nrf52840_peripherals.py
- tests/webui/nrf52840/premain.*
- tests/webui/test_nrf52840_board.py
---

Found 2026-11-05 under OH-64. webui/boards/nrf52840.py models GPIO OUT, DIR, their SET/CLR windows and PIN_CNF.DIR, and nothing else; the blink image (tests/webui/nrf52840/blink.c) is bare metal for exactly that reason. A Zephyr, nRF5 SDK or Seeed Arduino image starts HFCLK and polls EVENTS_HFCLKSTARTED, reads FICR and UICR, may write NVMC and POWER, and starts RTC1 or a TIMER for its tick, so it spins or stops before main.

Done when: an image built by a vendor's own toolchain for the XIAO nRF52840 -- Seeed's Arduino core's Blink is the obvious one, and needs OH-271 (the FPU) too -- reaches its first LED toggle on the board by name, watched by a named test, with each peripheral register it touches modelled from the nRF52840 PS v1.7 and cited. Needs OH-64.

**Note 2026-12-03:** Milestones (tools/tickets.py has no milestone command, so they are listed here and ticked by later notes): M1 tests/webui/test_nrf52840_peripherals.py holds register-level tests for CLOCK (TASKS_HFCLKSTART/LFCLKSTART set EVENTS_*STARTED, read as zero), POWER RESETREAS, NVMC READY/READYNEXT/CONFIG, FICR INFO.PART/CODEPAGESIZE/CODESIZE and the UICR configuration words, each value cited to nRF52840 PS v1.7, and they are red against origin/master's webui/boards/nrf52840.py; M2 webui/boards/nrf52840.py models those registers and the same tests are green; M3 tests/webui/nrf52840/premain.bin, built from an MIT premain.c that makes the register accesses Nordic's SystemInit and Seeed's init() make before main plus an HFCLKSTARTED poll, reaches its first LED toggle by name in a named test, and that test MemoryFaults on the unfixed board; M4 the committed premain.bin matches its source when rebuilt with arm-none-eabi-gcc; M5 the vendor-toolchain Blink Done-when is moved to a new ticket that names what still blocks it, and python tools/checkall.py plus bare pytest pass.

**Note 2026-12-03:** M1 done: with origin/master's webui/boards/nrf52840.py, tests/webui/test_nrf52840_peripherals.py gave 7 failed. The headline test failed with MemoryFault: data access at 0x4000010c (instruction at 0x0000000e).

**Note 2026-12-03:** M2, M3 and M4 done: webui/boards/nrf52840.py gains install_clock and install_nvm, and every register test passes. test_an_image_that_starts_the_clocks_before_main_lights_its_led watches LED_RED go input, low, high, low on both boards. test_the_committed_premain_matches_its_source passes with arm-none-eabi-gcc on PATH.
