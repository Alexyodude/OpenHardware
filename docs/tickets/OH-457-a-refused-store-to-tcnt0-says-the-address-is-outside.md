---
id: OH-457
title: A refused store to TCNT0 says the address is outside the data memory
status: in-progress
priority: P2
owner: worker/oh-457
created: '2026-12-24'
---

Found in OH-440. core/avr refuses a store to timer 0's counter, on purpose. Measured 2026-12-24 on the Uno: the message is '0x0046 is outside the 2304 bytes of data memory', which is false, and sends whoever reads it looking for a bad pointer. The cause is that core/avr/abi.py's _fault_message knows one reason for a refused access. OH-440 adds a second: Cpu::refusal and avr_fault_reason carry a peripheral's own words, and refuse_adc in core/avr/cpu.cc is the pattern. Needs: the timer's refusal to give its reason the same way, and the same for any other peripheral on the core that refuses an address inside the space. Done when a store to TCNT0 raises MemoryFault with a message that names the timer's counter and does not say 'outside', with a test in tests/avr/test_timer.py that fails without it. Files it needs: core/avr/cpu.cc and tests/avr/test_timer.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.cc is claimed by OH-438 (in-progress) and tests/avr/test_timer.py by OH-448 (in-progress). The way it asks the reason to be given, Cpu::refusal and avr_fault_reason, comes with OH-440 and is not on origin/master either.

## Milestones

- [ ] A store to TCNT0 raises MemoryFault with a message that names timer 0's counter and does not say 'outside': a test in tests/avr/test_timer.py passes, and fails on the core as it was.
- [ ] Every other place in core/avr that refuses a data address inside the space says why in its own words, and a test per place fails if the words are taken out.
- [ ] tests/avr and tools/checkall.py pass on the change.
- [ ] The change is on origin/master, or, while other open tickets hold its files, its tested patch is in this ticket and applies to origin/master and to the AVR branches ahead of it.
