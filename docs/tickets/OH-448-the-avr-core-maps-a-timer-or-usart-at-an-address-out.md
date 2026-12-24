---
id: OH-448
title: The AVR core maps a timer or USART at an address outside its data space
status: in-progress
priority: P2
owner: worker/oh-448
created: '2026-12-24'
touches:
- tests/avr/test_timer.py
- tests/avr/test_usart.py
- tests/avr/test_timer1.py
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/abi.h
---

Found by the review of OH-435. In core/avr/abi.py, map_timer and map_usart pass their addresses to ctypes as c_uint16, which keeps the low 16 bits before core/avr/cpu.cc checks them. Measured 2026-12-24: map_timer(counter=0x10046, ...) and map_usart(data=0x100C6, ...) are both accepted, and map 0x46 and 0xC6. OH-435 fixed the same thing in map_port and drive_port by checking in Python first. Second, by reading only: Cpu::configure drops the mapped ports but not the timer or the USART, whose addresses index data_ without a further check, so configuring a smaller data space after map_timer would read and write past its end. No board does either today. Done when both calls raise AbiError for an address outside the data space, and configure forgets the timer and the USART, each with a test in tests/avr. Files it needs: core/avr/abi.py, core/avr/cpu.cc and a test under tests/avr.

## Milestones

- [x] `map_timer` raises AbiError for each address or vector outside its space, including one that is right once cut to the width ctypes passes: a test in tests/avr/test_timer.py passes, and fails on the binding as it was.
- [x] `map_usart` raises AbiError for each such address: a test in tests/avr/test_usart.py passes, and fails on the binding as it was.
- [x] `configure` forgets timer 0 and its interrupt, and the USART: a test in each of those files passes, and fails on the core as it was.
- [x] The whole suite and tools/checkall.py pass on the change.

**Note 2026-12-24:** Skipped, not started. The fix needs core/avr/abi.py and core/avr/cpu.cc, which OH-442 (in-progress) claims on 2026-12-24, and OH-436 to OH-446 are queued on the same files. Raised from P3 to P2 for that reason. No touches were added, because a second claim on those files would fail the claim check: take this once the AVR queue has landed. Still true on master at 5fd03613: map_timer and map_usart in abi.py pass addresses straight to ctypes, and Cpu::configure clears ports_ only. Read the same day, the unlanded branches add map_compare_timer (oh-436), map_watchdog (oh-439), map_eeprom (oh-441), map_twi (oh-442), map_spi (oh-443-spi), map_external_interrupt and map_pin_change (oh-446). Their checks were not read, so look at each for the same two faults.

**Note 2026-12-24:** This ticket claimed core/avr/abi.py, cpu.cc, cpu.h and abi.h in 65f58e0, a minute after OH-438 had claimed them, and was pushed without the claim check run again after the rebase, so that commit fails it. The files are OH-438's and are given back here. This ticket holds its two test files until OH-438 is done, then claims the core files again and lands on top of it.

**Note 2026-12-24:** The fix is written and tested in a scratch copy at 7239fba and waits for OH-438: the binding checks every argument of `map_timer` and `map_usart`, `Cpu::configure` clears both, and four new tests fail without it. On this PC tests/avr is red on untouched master for reasons that are not this ticket's: two tests by OH-461 and the four of test_tone.py by OH-462. The last milestone reads against that.

**Note 2026-12-24, after OH-438:** OH-438 is done, and OH-441 claimed the core files next (10921d9), before this ticket did, so this one waits for OH-441. It is not in the landing order OH-436 records. It asks for one short turn when OH-441 is done, whenever the files are free then: the change is about ten lines in core/avr/abi.py and `Cpu::configure`, with comments, and moves no ABI version. Timer 1 has neither fault: `map_timer16` checks its addresses in Python first and `configure` drops it.

**Note 2026-12-24, after OH-441:** OH-441 is done and has given the core files back, so this ticket has them for its one short turn. A correction to the note above: `map_timer16` checks its addresses in Python but not its four vectors, so a vector of a good value plus 2^32 was cut to the good one and mapped. Measured with a new case in tests/avr/test_timer1.py, and fixed here with the rest.

**Note 2026-12-24, done:** `map_timer` and `map_usart` now refuse every argument out of range before ctypes can cut it, `map_timer16` refuses its vectors the same way, and `configure` drops timer 0 and the USART with the rest. Each test fails without its part of the change. On this PC the whole suite and every checkall row were run on the change over 912b740 with the core rebuilt: one test failed, tests/rules/test_get_blender.py's test_it_prints_only_the_directory_blender_is_in, which is OH-463 and fails on master too, and three checkers skipped for want of a PICSimLab source checkout. What else the review found, memory calls that wrap an address, is OH-467.
