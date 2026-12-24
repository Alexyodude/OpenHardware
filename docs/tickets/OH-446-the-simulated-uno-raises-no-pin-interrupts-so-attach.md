---
id: OH-446
title: The simulated Uno raises no pin interrupts, so attachInterrupt never calls
  its handler
status: in-progress
priority: P2
owner: worker/oh-446
created: '2026-12-24'
touches:
- tests/avr/test_pin_interrupts.py
- tests/avr/arduino/interrupts.cpp
---

Found while planning OH-435, which gave the simulated Uno input pins. attachInterrupt(digitalPinToInterrupt(2), handler, FALLING) sets EICRA and EIMSK, and core/avr reads neither, so the handler never runs; pin change interrupts (PCICR, PCMSK0-2, PCIFR) are the same, and SoftwareSerial's receiver needs those. Since OH-435 the core knows the level on each pin, so what is missing is noticing an edge, the flag, and the vector: INT0 and INT1 on pins 2 and 3, and one vector per port for pin changes. A button waking a sleeping sketch comes through here too. Better after the timer 2 ticket split out of OH-435, which makes room for a second interrupt source. Done when a compiled sketch's FALLING handler on pin 2 runs once for one falling edge and not for a rising one. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [ ] In core/avr, an edge on INT0 or INT1 sets its EIFR flag as EICRA asks (either edge, falling, rising), the vector is taken once when EIMSK and I allow it, and the low-level setting asks for as long as the pin is low without latching a flag: tests/avr/test_pin_interrupts.py passes, and fails on the core as it was.
- [ ] A change on a pin PCMSK0 to PCMSK2 picks sets its port's PCIFR flag and takes its port's vector, a masked pin does neither, and requests waiting together are taken in vector order, pins before timer 0: tests in tests/avr/test_pin_interrupts.py pass.
- [ ] An edge the program makes itself on an output pin counts as one from outside does, and a pin interrupt wakes a sleeping program: tests in tests/avr/test_pin_interrupts.py pass.
- [ ] A compiled Arduino sketch's FALLING handler on pin 2 runs once for one falling edge and not for a rising one: a test in tests/avr/test_pin_interrupts.py passes with avr-g++ present, and fails on the core as it was.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** Taken. OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, so this ticket claims only its new test files until then; its core change is built on OH-435's commit in the meantime and does not land before it.
