---
id: OH-473
title: A sleep only a pin change could end is accepted on the simulated Uno where
  no pin can end it
status: in-progress
priority: P2
owner: worker/oh-473
created: '2026-12-24'
touches:
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.cc
- webui/boards/atmega328p.py
- tests/avr/test_pin_interrupts.py
- tests/avr/test_ports.py
- core/avr/abi.py
---

Found in OH-465, on its local branch with OH-446's pin interrupts under it. In idle mode with PCIE1 of PCICR the only interrupt enabled and PCMSK1 = 0, the sleep is accepted and nothing ends it. The same registers in a power-down are refused, because OH-465's Cpu::pin_can_wake reads the mask and OH-446's Cpu::can_be_raised does not. A power-down whose mask holds only a bit no pin answers to is accepted too: PCMSK1 = 0x80 was watched to halt for 20,000 steps, and that bit is reserved and always reads zero on the part (Microchip DS40002061B, section 13.2.7). Nothing on the board drives 0x40 of PCMSK1 (the reset pin) or 0xC0 of PCMSK0 (the crystal) either. No sketch that works on the part is stopped by this: one has to enable the interrupt and leave its mask empty, and it then waits without a word where the core refuses other sleeps nothing could end. Moving the mask test into can_be_raised should answer the first case, with pin_can_wake asking can_be_raised. Done when an idle sleep whose only enabled interrupt is a pin change with an empty mask is refused at the instruction, bit 7 of PCMSK1 reads zero, and a test shows each and fails without the change. Starts after OH-446 and OH-465 land. Files it needs: core/avr/cpu.cc and the pin interrupt tests, which other open tickets claim now, so touches is empty.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. On origin/master today OH-443 (in progress) claims core/avr/cpu.cc, OH-446 (in progress) claims the pin interrupt tests, and OH-465 (blocked) has not landed, so Cpu::pin_can_wake is not there. Nothing was changed. Take it once OH-446 and OH-465 have landed and cpu.cc is free.

## Milestones

- [ ] An idle sleep whose only enabled interrupt is a pin change with an empty mask is refused at the instruction, and the test of it fails with the mask test taken out of `Cpu::can_be_raised`
- [ ] Bit 7 of PCMSK1 reads zero after 0xFF is written, while PCMSK0 and PCMSK2 keep all eight bits, and the test of it fails on the core as it was
- [ ] An idle sleep with PCIE1 enabled and PCMSK1 written 0x80 is refused at the instruction, and the test of it fails on the core as it was
- [ ] A last bit outside 0 to 7 is refused by the binding and by the library itself
- [ ] The whole pytest suite and every checker that runs here pass on the change rebased onto origin/master

**Note 2026-12-24:** Taken. OH-446 landed with the mask test already in Cpu::can_be_raised, and with test_a_sleep_no_watched_pin_could_end_is_refused, so the first case is answered on master. What is left is bit 7 of PCMSK1: map_pin_change has to be told the highest bit its mask has, which changes the C ABI and so needs core/avr/abi.py, which OH-472 holds. Bit 6 of PCMSK1 and bits 6 and 7 of PCMSK0 exist on the part and read back there, and a sleep on one halts there too, so they stay as they are. pin_can_wake is OH-465's and is not on master; it is to ask can_be_raised when it lands.
