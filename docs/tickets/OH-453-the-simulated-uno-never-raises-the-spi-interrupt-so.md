---
id: OH-453
title: The simulated Uno never raises the SPI interrupt, so ISR(SPI_STC_vect) does
  not run
status: in-progress
priority: P2
owner: worker/oh-453
created: '2026-12-24'
touches:
- tests/avr/test_spi_interrupt.py
- tests/avr/arduino/spi_interrupt.cpp
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/exec.cc
- tests/avr/test_ports.py
- tests/avr/test_spi.py
- webui/boards/atmega328p.py
---

Split out of OH-443, which gives core/avr an SPI master whose transfer completes and sets SPIF. SPIE in SPCR is stored there and nothing reads it, so with SPIE and I set the SPI_STC vector (17 in iom328p.h, one after timer 0's overflow) is never taken, and a sketch that sends its next byte from ISR(SPI_STC_vect) stops after the first. Arduino's SPI.transfer polls SPIF and does not need this. Needs: the vector taken when SPIF, SPIE and I are set, after a timer 0 overflow pending at the same time, and SPIF cleared when it is taken, as the datasheet's SPIF description says, without a later SPSR and SPDR access then clearing the next transfer's. OH-436 and OH-442 each add an interrupt source and a priority order, so this is better after them. A slave's receive interrupt also needs slave mode, which is not asked for here. Done when a compiled sketch whose handler sends three bytes, one per interrupt, has all three in spi_output, in order. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-442 and OH-445 are working in, and webui/boards/atmega328p.py.

**Note 2026-12-24:** Skipped by the OH-449 batch run: the SPI master it builds on is OH-443, which has not landed (in-progress), so core/avr has no transfer to raise an interrupt for, and core/avr/{cpu.h,cpu.cc,exec.cc} and webui/boards/atmega328p.py are claimed by OH-438 (in-progress) with OH-443 queued on them.

## Milestones

- [x] In core/avr, SPI_STC (vector 17) is taken when SPIF, SPIE and I are set and not with any of the three clear, after a timer 0 overflow pending at the same time and before the TWI's: tests in tests/avr/test_spi_interrupt.py pass, and fail on the core as OH-443 leaves it.
- [x] Taking the vector clears SPIF, a store to SPSR still does not, and a load of SPSR on either side of the vector does not let an access to SPDR clear the next transfer's SPIF: tests in tests/avr/test_spi_interrupt.py pass.
- [x] An idle sleep wakes on an SPI interrupt already due, and one that only a transfer nobody starts could end is refused and does not hang: a test in tests/avr/test_spi_interrupt.py passes.
- [x] A compiled sketch whose ISR(SPI_STC_vect) sends three bytes, one per interrupt, has all three in spi_output, in order: a test in tests/avr/test_spi_interrupt.py passes, and fails on the core as OH-443 leaves it.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-443's change in it.

**Note 2026-12-24:** Taken. The change is built on the local branch oh-443-spi, in a copy, and does not land before OH-443. It claims only its new test files until then: OH-438 holds core/avr and webui/boards/atmega328p.py, and OH-441, OH-440, OH-439 and OH-443 are ahead in the landing order OH-443 records.

**Note 2026-12-24:** Written, reviewed and tested on the local branch `oh-453-spi-interrupt`, three commits on top of OH-443's `oh-443-spi`. The new tests, the rest of the suite and the checkers pass there, except the three checkers that skip without a PICSimLab source checkout and the claim check, which waits for the rebase. It lands once OH-443 is on master. Rebasing it then means renumbering the ABI version, which each of the queued AVR tickets raises, and giving any interrupt row those tickets add the new `one_clears` field.

**Note 2026-12-24, landing order:** OH-443 is on master and the change applies to it unchanged (local branch oh-453-final, on the same OH-443 commit). OH-446 claimed the core files next, as the order it records says, so this ticket goes after OH-446 and before OH-449, OH-469 and OH-470. It takes the ABI version after OH-446's and claims the core and board files once OH-446 is done.

**Note 2026-12-24, checked:** On top of OH-446 and OH-443 as they are on master, every suite passes and so do the checkers that ran. `check_layering`, `check_board_contract` and `check_part_schemas` skipped, because this machine has no PICSimLab source; the change touches no part and no board contract. An opus architect approved the merge with OH-446. ABI version 14.
