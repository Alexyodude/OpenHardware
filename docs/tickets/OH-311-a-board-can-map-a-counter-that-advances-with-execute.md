---
id: OH-311
title: A board can map a counter that advances with executed instructions and pends
  an IRQ at a compare value
status: in-progress
priority: P2
owner: oh-311
created: '2026-12-03'
touches:
- tests/cortexm0/test_board_counter*
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
---

Found 2026-12-03 under OH-279. FreeRTOS on Seeed's nRF52 core takes its tick from RTC1: it writes PRESCALER, CC[0], EVTENSET/INTENSET and TASKS_START, then expects COUNTER to advance and EVENTS_COMPARE[0] to raise IRQ 17. The board primitives (map_register, map_alias, map_constant) are all static: nothing on the board side advances with time, so RTC1 cannot be modelled in webui/boards/nrf52840.py alone. SysTick (OH-67) advances with retired instructions inside the core, which is the deterministic time base rules/determinism.md allows. Done when: a board maps a counter whose value advances by a stated number of ticks per retired instruction, whose compare match sets an event register and pends a named external IRQ, and a test watches the IRQ handler run. Needs OH-310 for the external IRQ. Its fix also needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-310 claims; take them with tickets set --touch once OH-310 is done. Blocks OH-279.

**Note 2026-12-03:** core/cortexm0/abi.h moved from touches to the list above: OH-310 bumps the ABI version for SVC now executing and needs that file, and two open tickets cannot both claim it (rules/ticket-claims.md §2). Take it back with tickets set --touch once OH-310 is done.

**Note 2026-12-03:** Handed out by MOI on 2026-12-03 and taken; no code changed. Blocked on OH-310, as the body says. Checked at origin/master: the core has no NVIC and no external interrupts (core/cortexm0/exception.h:16, 'One exception source: SysTick'). The pending half of the fix (compare match sets an event register and pends a named external IRQ) has nothing to pend into until OH-310 lands, and the tick hook (Cpu::note_executed, cpu.h ~550) and the C ABI entry point live in cpu.h, cpu.cc, abi.h, abi.cc and abi.py, all OH-310's claims; claiming them here would collide in check_ticket_claims (rules/ticket-claims.md section 2). The free-running half already exists: Cpu::map_counter (cpu.h ~543, abi.h cortexm0_map_counter) answers executed / instructions_per_tick and rp2040.py uses it for TIMERAWL, so the fix should extend it with a compare, an event address and an IRQ number, not add a second counter. Take this once OH-310 is done.

**Note 2026-12-03:** Reopened by MOI's blocked sweep: what it waited on holds: OH-310 is done.
