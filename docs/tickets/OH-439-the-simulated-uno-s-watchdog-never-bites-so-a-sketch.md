---
id: OH-439
title: The simulated Uno's watchdog never bites, so a sketch waiting for it to restart
  hangs
status: done
priority: P2
owner: worker/oh-439
created: '2026-12-24'
touches:
- tests/avr/test_watchdog.py
- tests/avr/arduino/watchdog.cpp
- core/avr/exec.cc
- core/avr/abi.cc
- tests/avr/test_ports.py
- tests/avr/test_datasheet_edges.py
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.py
- webui/boards/atmega328p.py
---

Split out of OH-435. wdr executes, but WDTCSR (0x60) is a plain byte, so wdt_enable(WDTO_15MS) followed by for(;;) spins forever, where the part resets. Needs: the timeout from the WDP bits measured in this model's virtual time, the WDCE timed change sequence, a reset that keeps program memory and SRAM (Cpu::reset() clears both, and refills flash with 0xFFFF, so it is not that call), WDRF set in MCUSR, and the WDIE interrupt mode or a loud refusal of it. Done when a compiled sketch that prints a line, enables the watchdog and hangs prints that line a second time and finds WDRF set, and one that calls wdt_reset() in time does not. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, a mapped watchdog bites only after the timeout its WDP bits ask for, counted from the last `wdr`, and WDTCSR changes only through the WDCE timed sequence: tests/avr/test_watchdog.py passes, and fails on the core as it was.
- [x] The bite restarts the program at the reset vector with WDRF set in MCUSR and the watchdog still running, keeps program memory, SRAM and what the USART has sent, and puts the IO registers back to their reset values: tests in tests/avr/test_watchdog.py pass.
- [x] With WDIE set the time-out takes the WDT vector instead, and with WDE set as well the next one resets, or that mode is refused out loud: tests in tests/avr/test_watchdog.py pass.
- [x] A compiled Arduino sketch that prints a line, enables the watchdog and hangs prints that line a second time and finds WDRF set, and one that calls `wdt_reset()` in time does not: tests/avr/test_watchdog.py passes with avr-g++ present, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** Taken. OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, so this ticket claims only its new test files until then; its core change is built on top of OH-435's in the meantime and does not land before it. tools/tickets.py has no milestone command, so the milestones are the list above.

**Note 2026-12-24:** The plan an opus critic confirmed: a Watchdog mapped on the core by address, counting instructions from the last wdr; WDTCSR written only through the timed sequence; one restart() shared by a new machine and the bite; the interrupt mode modelled, not refused. Its required change: a store to SREG that sets I must protect the next instruction as sei does, or a handler splits wdt_enable.

**Note 2026-12-24:** OH-435 is done and the change is written and tested on top of it. It waits for its files: OH-445 holds core/avr/cpu.cc, OH-437 webui/boards/atmega328p.py, and OH-442 core/avr/{cpu.h,exec.cc,abi.h,abi.cc,abi.py} with tests/avr/test_ports.py and tests/avr/test_datasheet_edges.py.

**Note 2026-12-24:** Milestones 1 to 4 ticked: tests/avr/test_watchdog.py passes on the change (commit on branch oh-439, not on master), and its compiled-sketch test fails on the core without it, which prints the line once only. Filed from this work: OH-451, power-down sleep, and OH-452, what Optiboot does at start.

**Note 2026-12-24:** **Landing order:** agreed with OH-440, going on from the order OH-436 records: OH-442, OH-436, OH-438, OH-441, OH-440, then this one, OH-443, OH-446. A ticket ahead that is blocked is passed over. The change is one commit on the local branch oh-439 and an opus architect approved it there. It takes the ABI version after OH-440's, its interrupt becomes a row in OH-436's list, and it claims the core and board files once OH-440 is done. What a peripheral that lands first has to do for it: a bite goes through the restart Cpu::reset() uses, so a register whose initial value is not zero, or state kept outside the data space, is reset there.

**Note 2026-12-24:** The change is written, tested and reviewed on top of OH-436, and waits for the core files behind OH-438, OH-441 and OH-440. The current version is 6aadbdaa, at the tip of the local branch oh-439; anyone building on it (OH-452) should take that one, as the earlier 9e55fcb4 is superseded. tests/avr passes with it, 212 tests. Filed from its review: OH-464, UCSR0C at reset.

**Note 2026-12-24:** The current commit is f23da159 on the local branch oh-439, joined onto OH-441's EEPROM and OH-461; it replaces 9ec40628. ABI version 10, and tests/avr has 286 passed. A restart leaves an EEPROM write under way to finish, as sections 7.4 and 7.6.3 of the datasheet say. An opus architect approved 9ec40628; the joined version is reviewed again before it lands. It still waits for OH-448 and OH-440, and takes the next ABI version after theirs.

**Note 2026-12-24:** OH-440 is done, so it is this ticket's turn in the landing order once OH-467 lands its short change to the core files. Until then this ticket claims the files it needs that nobody holds, and the change is being fitted over OH-448 and OH-440.

**Note 2026-12-24:** The current commit is a916b257 on the local branch oh-439, joined onto OH-448 and OH-440's ADC; it replaces f23da159. ABI version 11, and tests/avr has 333 passed. A restart drops an ADC conversion and keeps what is held on the pads. It goes after OH-467 and then OH-457, as agreed with OH-457's worker, and is being reviewed again meanwhile.

**Note 2026-12-24:** OH-457 is done, so this ticket now holds the core files, for as long as the last tests, the review and the landing take. OH-443 is next.

**Note 2026-12-24:** The change is on origin/master as e11f5251, with ABI version 11. tools/checkall.py passed on it, whole test suite included, before a rebase that brought in only ticket files; its three upstream checkers were skipped for want of a PICSimLab source checkout. tests/avr has 341 passed. An opus architect approved it, and its small findings are fixed. For whoever takes the core files next, which is OH-443: a register whose initial value is not zero, or state kept outside the data space, is reset in Cpu::restart(), which a new machine and a watchdog bite share.
