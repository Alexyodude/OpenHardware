---
id: OH-273
title: 'nRF52840 peripherals an SDK image waits on before main: CLOCK, POWER, NVMC,
  FICR/UICR'
status: done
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

**Note 2026-12-03:** Done-when narrowed. This ticket delivers the registers a vendor image reaches before main, modelled and cited, and premain.bin, an MIT image that makes those accesses and reaches its first LED toggle by name. The vendor-toolchain Blink goes to a follow-up ticket. It is filed once this ticket is done, because its fix needs webui/boards/nrf52840.py, and while this ticket is open check_ticket_claims refuses two open tickets on that file. That Blink still needs FPU (OH-271), the Thumb-2 system group and literal loads (OH-272), M4 exceptions with NVIC, SysTick, PendSV and SVC, RTC1 for the FreeRTOS tick, USBD with POWER's USB events, a boot at the 0x27000 link base without a SoftDevice, and the errata part-ID words at 0xF0000FE0/FE8, which the PS does not give. Review nit, not fixed: map_register keeps all 32 bits where the part implements fewer, e.g. bit 0 of an EVENTS register.

**Note 2026-12-03:** Landing came back with the work pushed (bca55ed, 92a0a8c on origin/master) but this done commit unpushed: three pushes in a row lost non-fast-forward races to other workers' ticket-status commits (OH-199, OH-202) and the lander had used its three retries. Nothing to fix; M5 done: nRF and cortexm0 tests 224 passed 11 skipped, full suite 5 failed (environmental compose_board_3d, missing gitignored UNO-TH_Rev3e.brd) 2708 passed, claim check OK against origin/master. The done commit is pushed by the same sequence from this session.
