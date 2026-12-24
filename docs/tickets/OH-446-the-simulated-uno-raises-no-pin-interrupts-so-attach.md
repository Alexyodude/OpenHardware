---
id: OH-446
title: The simulated Uno raises no pin interrupts, so attachInterrupt never calls
  its handler
status: open
priority: P2
created: '2026-12-24'
---

Found while planning OH-435, which gave the simulated Uno input pins. attachInterrupt(digitalPinToInterrupt(2), handler, FALLING) sets EICRA and EIMSK, and core/avr reads neither, so the handler never runs; pin change interrupts (PCICR, PCMSK0-2, PCIFR) are the same, and SoftwareSerial's receiver needs those. Since OH-435 the core knows the level on each pin, so what is missing is noticing an edge, the flag, and the vector: INT0 and INT1 on pins 2 and 3, and one vector per port for pin changes. A button waking a sleeping sketch comes through here too. Better after the timer 2 ticket split out of OH-435, which makes room for a second interrupt source. Done when a compiled sketch's FALLING handler on pin 2 runs once for one falling edge and not for a rising one. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
