---
id: OH-464
title: The simulated Uno's UCSR0C reads 0 at reset where the part reads 0x06
status: in-progress
priority: P2
owner: worker/oh-464
created: '2026-12-24'
---

Found by the review of OH-439. The ATmega328P starts UCSR0C (data 0xC2) at 0x06, eight data bits (datasheet 7810D, 19.10.4). The simulated Uno reads it as 0 after `board.install`, measured 2026-12-24, which is five data bits. Serial.begin writes the whole register, so an Arduino sketch does not notice. A bare program that relies on the documented default, or that changes one bit with a read and a write back, reads and stores a frame format the part would not have. The model does not use the frame format to send, so nothing printed is lost. Done when UCSR0C reads 0x06 on a new machine and after a reset, a watchdog restart included, in a test that fails without the fix. Files it needs: core/avr/cpu.cc, core/avr/cpu.h and the USART's mapping in core/avr/{abi.h,abi.cc,abi.py}, or webui/boards/atmega328p.py alone if the board can state it, and tests/avr/test_usart.py. Other open tickets hold the core and the board file, and Cpu::restart, where a reset puts each register back, comes with OH-439, so it starts after that lands.

**Note 2026-12-24:** Skipped by batch-oh-463 on 2026-12-24, nothing changed. Every file the fix needs is held by an open ticket: OH-448 has core/avr/cpu.cc, cpu.h, abi.h, abi.py and tests/avr/test_usart.py; OH-440 has core/avr/abi.cc and webui/boards/atmega328p.py. Take it once both are done, and after OH-439, which brings Cpu::restart.

## Milestones

- [ ] On a core whose USART is mapped, UCSR0C reads 0x06 on a new machine and after `reset`, and a program's own write to it is kept until then: tests in tests/avr/test_usart.py pass, and fail on the core as it was.
- [ ] After a watchdog restart UCSR0C reads 0x06 again, whatever the program had written: a test in tests/avr/test_watchdog.py passes, and fails on OH-439's core as it was.
- [ ] A USART whose UCSRnC falls outside the data space is refused, and configuring a machine again with a smaller space writes nothing outside it: a test in tests/avr/test_usart.py passes.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-439's change in it.

**Note 2026-12-24:** Taken. OH-448 and OH-440 still hold every file the fix needs, and OH-439, which brings `Cpu::restart`, is on the local branch oh-439 (f23da159) and not on master. The fix is built and tested on top of that commit in a scratch clone in the meantime, and claims nothing. tools/tickets.py has no milestone command, so the list above is written by hand.
