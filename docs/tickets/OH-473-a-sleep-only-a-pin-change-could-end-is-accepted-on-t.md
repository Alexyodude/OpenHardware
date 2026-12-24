---
id: OH-473
title: A sleep only a pin change could end is accepted on the simulated Uno where
  no pin can end it
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-465, on its local branch with OH-446's pin interrupts under it. In idle mode with PCIE1 of PCICR the only interrupt enabled and PCMSK1 = 0, the sleep is accepted and nothing ends it. The same registers in a power-down are refused, because OH-465's Cpu::pin_can_wake reads the mask and OH-446's Cpu::can_be_raised does not. A power-down whose mask holds only a bit no pin answers to is accepted too: PCMSK1 = 0x80 was watched to halt for 20,000 steps, and that bit is reserved and always reads zero on the part (Microchip DS40002061B, section 13.2.7). Nothing on the board drives 0x40 of PCMSK1 (the reset pin) or 0xC0 of PCMSK0 (the crystal) either. No sketch that works on the part is stopped by this: one has to enable the interrupt and leave its mask empty, and it then waits without a word where the core refuses other sleeps nothing could end. Moving the mask test into can_be_raised should answer the first case, with pin_can_wake asking can_be_raised. Done when an idle sleep whose only enabled interrupt is a pin change with an empty mask is refused at the instruction, bit 7 of PCMSK1 reads zero, and a test shows each and fails without the change. Starts after OH-446 and OH-465 land. Files it needs: core/avr/cpu.cc and the pin interrupt tests, which other open tickets claim now, so touches is empty.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. On origin/master today OH-443 (in progress) claims core/avr/cpu.cc, OH-446 (in progress) claims the pin interrupt tests, and OH-465 (blocked) has not landed, so Cpu::pin_can_wake is not there. Nothing was changed. Take it once OH-446 and OH-465 have landed and cpu.cc is free.
