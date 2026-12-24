---
id: OH-449
title: PINx on a pad under analogWrite reads its PORTx bit, not the compare output
status: in-progress
priority: P2
owner: worker/oh-449
created: '2026-12-24'
touches:
- tests/avr/test_compare_output.py
- tests/avr/arduino/pwm_read.cpp
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/test_adc.py
- tests/avr/test_arduino_sketch.py
- tests/avr/test_datasheet_edges.py
- tests/avr/test_eeprom.py
- tests/avr/test_pin_interrupts.py
- tests/avr/test_ports.py
- tests/avr/test_spi_interrupt.py
- tests/avr/test_timer.py
- tests/avr/test_timer1.py
- tests/avr/test_timer2.py
- tests/avr/test_twi.py
- tests/avr/test_watchdog.py
- webui/boards/atmega328p.py
---

Split out of OH-437, whose ticket asked for it. On the simulated Uno a pad that timer 0 drives (pins 5 and 6 with their COM bits set in TCCR0A and DDR set) reads its PORTx bit through PINx since OH-435, so digitalRead(6) after analogWrite(6, 128) answers 0 however often it is asked, unless PORTD bit 6 was set before; on the part it follows the waveform. It needs a compare unit in core/avr: timer 0 there counts one sawtooth at a fixed rate whatever WGM and CS say, so TCNT0 against OCR0x is not enough and phase-correct PWM cannot be had from it. OH-436 adds a compare match and a prescaler for timer 2, so take this after it. pin_duties in webui/boards/atmega328p.py already reads the mode, the clock and the COM bits, and says which pads have a waveform. Done when, on a board running fast PWM at OCR0A = 128, PIND bit 6 read across one period is high for 129 of 256 timer counts, phase-correct PWM gives 128 of 255, and a pad with COM 0 still reads its port. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-436 and OH-445 are working in, and webui/boards/atmega328p.py.

**Note 2026-12-24:** Skipped by the OH-449 batch run. Two reasons. The files it needs, core/avr/{cpu.h,cpu.cc,exec.cc} and webui/boards/atmega328p.py, are claimed by OH-438 (in-progress), and OH-441, OH-440, OH-439, OH-443 and OH-446 claim them after it in the order their notes record. And it is more than a P3: timer 0 in core/avr still never reads TCCR0A or TCCR0B (see the note above struct Timer in cpu.h), so before there is a compare output to read, timer 0 has to take its mode and prescaler from those registers, which also changes what millis() rests on.

## Milestones

- [x] Timer 0 follows TCCR0A and TCCR0B: with the clock select at 0 TCNT0 holds, and it counts one per 8 instructions at /8.
- [x] In fast PWM at OCR0A = 128, PIND bit 6 is high for 129 of the 256 counts, and low for 129 with COM0A = 3.
- [x] In phase-correct PWM at OCR0A = 128, PIND bit 6 is high for 128 of 255, and the two ends, 0 and 255, are constant.
- [x] With COM 0, or with the DDR bit clear, the pad still reads its port or its pull-up.
- [x] `millis()`, `delay()` and the compiled sketches of tests/avr still pass at the rates they pass at now.
- [x] INT0, INT1 and the pin-change interrupts see an edge that timer 0 or 2 makes on its pad, by a tick or by a register write.
- [ ] The change is on origin/master.

**Note 2026-12-24, the change is written:** It waits for its files: OH-448 claims core/avr/abi.h, abi.py, cpu.cc, cpu.h, tests/avr/test_timer.py and test_timer1.py, and OH-440 claims core/avr/abi.cc, webui/boards/atmega328p.py and tests/avr/test_ports.py. It is one commit on the local branch `oh-449-owner`, on top of OH-441 and OH-461, and the same commit is the patch at the end of this ticket. Nothing of it is on master, so the milestones are ticked from that branch: the whole suite, in five parts, and every checker that runs here pass (check_layering, check_board_contract and check_part_schemas skip for want of a PICSimLab source checkout). On the core as OH-438 left it eight of the first ten tests of tests/avr/test_compare_output.py fail; the others, and each rule of the level, fail under a mutation of the new code. An opus critic accepted the plan, and an opus architect refused it once over two wordings and approved it with those fixed. What changed after that is line wrapping, one local variable and one more refused address in a test.

What it does: timer 0 is the same `CompareTimer` as timer 2, so it takes its mode and clock from TCCR0A and TCCR0B, and `Timer`, `map_timer` and `timer_count` are gone. A compare unit names the pad it drives (`pad_a`, `pad_b`), and a PINx read works the level out from the count, for pins 6, 5, 11 and 3, in the PWM modes with COM 2 or 3 and the DDR bit set.

One thing this ticket says above is wrong. Arduino's `digitalRead(6)` after `analogWrite(6, 128)` answers the port bit on the part too, because `digitalRead` turns the pad's PWM off first. What sees the waveform is a direct read of PIND, or `pulseIn`, and the compiled sketch in the tests reads PIND.

For the tickets that land before or after this one:

- Timer 0 now stands still until TCCR0B selects a clock, as on the part. A test that drives the core without Arduino's `init()` and waits for TOV0 or for TCNT0 to move loops for ever unless it writes TCCR0B first. test_eeprom.py's `enable()` needed that line, and a queued ticket's test may.
- The ABI version is 10 on the branch. It takes the next one free when it lands.
- TCNT0 can be written, so the half of OH-457 that gives a refused TCNT0 store its reason has nothing left to refuse. Its TWI half stands.
- The `map_timer` half of OH-448 goes the same way: the range checks it wants have to be on `map_compare_timer`, which this change has.
- OH-450 changes the same board file, in `pin_duties`.

Landing order: after OH-440, OH-439, OH-443 and OH-446, as they agreed among themselves, and after OH-448 and OH-457 where those are done first. A ticket ahead that is blocked is passed over. To land it: claim the files in the patch, rebase `oh-449-owner` (or `git apply --3way` the patch), map any new user of timer 0 through `map_compare_timer`, set the ABI version, run `python3 tools/build_core.py`, then the tests.

Filed from this: OH-469 (pins 9 and 10 read timer 1's output) and OH-470 (toggled and non-PWM outputs, which need a latched bit).

**Landing came back 2026-12-24:** the claim check judges every commit ahead of origin/master under one ticket, so this ticket's commit could not go up together with the two that file OH-469 and OH-470. Each was then checked under its own id and pushed by itself.

## The patch

It was kept here while the change waited for its files. The change is now two commits on master, `fix(avr): timers 0 and 2 follow their registers and drive their pads` and the test commit after it, and this file's git history has the patch.

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-448, OH-440, OH-439, OH-443 and OH-446 are done and nothing open claims the core files, so the change lands now, from ceb742fc on the local branch oh-478-on-oh-469, where it is already resolved against OH-446's pin_levels.

**Note 2026-12-25, checked again on current master:** The change is ceb742fc with its message rewritten, and the ABI is 16. OH-446's pin interrupts landed after the change was first written, and they now follow the timers' pads. A new test covers the edges a register write makes with the timer stopped: before it, dropping that check from core/avr/cpu.cc failed no test. An opus architect approved the change and asked for one word back in a comment in core/avr/abi.h.

What ran: with master's core under the new tests, test_compare_output.py fails 9 of 11, test_pin_interrupts.py 2, test_timer2.py 2 and test_timer.py 1. The full suite ran one file at a time: 3507 passed, 821 skipped and one failed, tests/webui/test_handoff.py, where Chromium crashed at a machine load near 80. That file then passed three times out of three on its own. The register-write test and the comment came after that run, and tests/avr was run again with them.
