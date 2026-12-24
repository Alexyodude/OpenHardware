---
id: OH-453
title: The simulated Uno never raises the SPI interrupt, so ISR(SPI_STC_vect) does
  not run
status: open
priority: P2
created: '2026-12-24'
touches:
- tests/avr/test_spi_interrupt.py
---

Split out of OH-443, which gives core/avr an SPI master whose transfer completes and sets SPIF. SPIE in SPCR is stored there and nothing reads it, so with SPIE and I set the SPI_STC vector (17 in iom328p.h, one after timer 0's overflow) is never taken, and a sketch that sends its next byte from ISR(SPI_STC_vect) stops after the first. Arduino's SPI.transfer polls SPIF and does not need this. Needs: the vector taken when SPIF, SPIE and I are set, after a timer 0 overflow pending at the same time, and SPIF cleared when it is taken, as the datasheet's SPIF description says, without a later SPSR and SPDR access then clearing the next transfer's. OH-436 and OH-442 each add an interrupt source and a priority order, so this is better after them. A slave's receive interrupt also needs slave mode, which is not asked for here. Done when a compiled sketch whose handler sends three bytes, one per interrupt, has all three in spi_output, in order. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-442 and OH-445 are working in, and webui/boards/atmega328p.py.

**Note 2026-12-24:** Skipped by the OH-449 batch run: the SPI master it builds on is OH-443, which has not landed (in-progress), so core/avr has no transfer to raise an interrupt for, and core/avr/{cpu.h,cpu.cc,exec.cc} and webui/boards/atmega328p.py are claimed by OH-438 (in-progress) with OH-443 queued on them.
