---
id: OH-443
title: The simulated Uno has no SPI, so SPI.transfer never returns
status: in-progress
priority: P2
owner: worker/oh-443
created: '2026-12-24'
touches:
- tests/avr/test_spi.py
- tests/avr/arduino/spi.cpp
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
- core/avr/cpu.h
- core/avr/cpu.cc
---

Split out of OH-435. SPI.transfer writes SPDR and spins on SPIF in SPSR (libraries/SPI/src/SPI.h: `while (!(SPSR & _BV(SPIF)))`). Both are plain bytes in core/avr, so the first transfer hangs. Measured 2026-12-24: a sketch had not returned from it after 3,000,000 instructions. Needs: a transfer that completes and sets SPIF, SPIF cleared by reading SPSR and then SPDR, the byte sent recorded where a test and the page can read it, and the byte received taken from MISO (pin 12), which since OH-435 a board can hold at a level. Done when a compiled sketch's SPI.transfer(0xA5) returns, the byte 0xA5 is visible to the test, and what it returned follows MISO. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, a write to SPDR with SPE and MSTR set completes a transfer: SPIF reads set, the byte sent is recorded once and in order, and SPIF clears only after SPSR is read with it set and SPDR is then accessed: tests/avr/test_spi.py passes, and fails on the core as it was.
- [x] The byte received follows the level on MISO: 0xFF held high, 0x00 held low, in either bit order DORD asks for, and what an undriven MISO reads is stated in the code: tests in tests/avr/test_spi.py pass.
- [x] What the model does not do (slave mode, the time a transfer takes, the SPI interrupt if it is left out) is refused or written down in the code, and a disabled SPI sends nothing: a test in tests/avr/test_spi.py passes.
- [x] A compiled Arduino sketch's SPI.transfer(0xA5) returns, the board reports the byte 0xA5 sent, and what the sketch got back follows MISO on pin 12: a test in tests/avr/test_spi.py passes, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins. This ticket claims only its new test files until they are free; its core change is built on OH-435's commit in the meantime and does not land before it.

**Note 2026-12-24:** OH-435 is done. The change is written on top of it and tested in a copy, and waits for its files: OH-445 holds core/avr/cpu.cc, OH-437 webui/boards/atmega328p.py, and OH-442 the rest of core/avr with tests/avr/test_ports.py. It is claimed, rebased and landed here once they are free.

**Note 2026-12-24, later:** An opus critic accepted the change, and the two sentences it asked for are in. It is one commit on the local branch oh-443-spi, on top of OH-435's, and tests/avr passes there. The SPI interrupt is left out and is OH-453. Landing order agreed with OH-440, which goes on from the one OH-436 records: OH-442, OH-436, OH-438, OH-441, OH-440, OH-439, then this one, then OH-446. It takes the next ABI version after OH-439's and claims the core and board files once OH-439 is done; a ticket ahead of it that is blocked is passed over.

**Note 2026-12-24:** OH-439 is on master and this is next. The change is joined to it, taking ABI version 12, and an opus architect approved it against each criterion. Its small findings are fixed: PRR's PRSPI bit is written down as not modelled, and mapping the SPI again clears SPSR. OH-468 had its short turn on core/avr/cpu.h and cpu.cc and is done, so this ticket now claims every file it changes.

**Note 2026-12-24, before landing:** All five milestones are met on commit 40f2dfe1: the whole suite, every checker of tools/checkall.py (three skip for want of a PICSimLab source checkout) and the compiled sketch. An opus architect approved the change against every criterion and then approved this last version, and the cleanup pass after it changed nothing. ralph could not record that approval, as on OH-438, so its closeout record is missing. OH-446's reviewer found that no test holds the C++ range check on `miso_bit` in `map_spi`, because core/avr/abi.py refuses the value first; the check itself is right.
