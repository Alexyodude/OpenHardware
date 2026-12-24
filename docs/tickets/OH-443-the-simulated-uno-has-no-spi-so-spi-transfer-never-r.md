---
id: OH-443
title: The simulated Uno has no SPI, so SPI.transfer never returns
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. SPI.transfer writes SPDR and spins on SPIF in SPSR (libraries/SPI/src/SPI.h: `while (!(SPSR & _BV(SPIF)))`). Both are plain bytes in core/avr, so the first transfer hangs. Measured 2026-12-24: a sketch had not returned from it after 3,000,000 instructions. Needs: a transfer that completes and sets SPIF, SPIF cleared by reading SPSR and then SPDR, the byte sent recorded where a test and the page can read it, and the byte received taken from MISO (pin 12), which since OH-435 a board can hold at a level. Done when a compiled sketch's SPI.transfer(0xA5) returns, the byte 0xA5 is visible to the test, and what it returned follows MISO. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
