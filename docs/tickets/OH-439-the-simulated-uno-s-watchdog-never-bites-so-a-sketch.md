---
id: OH-439
title: The simulated Uno's watchdog never bites, so a sketch waiting for it to restart
  hangs
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. wdr executes, but WDTCSR (0x60) is a plain byte, so wdt_enable(WDTO_15MS) followed by for(;;) spins forever, where the part resets. Needs: the timeout from the WDP bits measured in this model's virtual time, the WDCE timed change sequence, a reset that keeps program memory and SRAM (Cpu::reset() clears both, and refills flash with 0xFFFF, so it is not that call), WDRF set in MCUSR, and the WDIE interrupt mode or a loud refusal of it. Done when a compiled sketch that prints a line, enables the watchdog and hangs prints that line a second time and finds WDRF set, and one that calls wdt_reset() in time does not. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
