---
id: OH-311
title: A board can map a counter that advances with executed instructions and pends
  an IRQ at a compare value
status: open
priority: P2
created: '2026-12-03'
touches:
- tests/cortexm0/test_board_counter*
---

Found 2026-12-03 under OH-279. FreeRTOS on Seeed's nRF52 core takes its tick from RTC1: it writes PRESCALER, CC[0], EVTENSET/INTENSET and TASKS_START, then expects COUNTER to advance and EVENTS_COMPARE[0] to raise IRQ 17. The board primitives (map_register, map_alias, map_constant) are all static: nothing on the board side advances with time, so RTC1 cannot be modelled in webui/boards/nrf52840.py alone. SysTick (OH-67) advances with retired instructions inside the core, which is the deterministic time base rules/determinism.md allows. Done when: a board maps a counter whose value advances by a stated number of ticks per retired instruction, whose compare match sets an event register and pends a named external IRQ, and a test watches the IRQ handler run. Needs OH-310 for the external IRQ. Its fix also needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-310 claims; take them with tickets set --touch once OH-310 is done. Blocks OH-279.

**Note 2026-12-03:** core/cortexm0/abi.h moved from touches to the list above: OH-310 bumps the ABI version for SVC now executing and needs that file, and two open tickets cannot both claim it (rules/ticket-claims.md §2). Take it back with tickets set --touch once OH-310 is done.
