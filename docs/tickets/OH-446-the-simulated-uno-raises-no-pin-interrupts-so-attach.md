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
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/exec.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
---

Found while planning OH-435, which gave the simulated Uno input pins. attachInterrupt(digitalPinToInterrupt(2), handler, FALLING) sets EICRA and EIMSK, and core/avr reads neither, so the handler never runs; pin change interrupts (PCICR, PCMSK0-2, PCIFR) are the same, and SoftwareSerial's receiver needs those. Since OH-435 the core knows the level on each pin, so what is missing is noticing an edge, the flag, and the vector: INT0 and INT1 on pins 2 and 3, and one vector per port for pin changes. A button waking a sleeping sketch comes through here too. Better after the timer 2 ticket split out of OH-435, which makes room for a second interrupt source. Done when a compiled sketch's FALLING handler on pin 2 runs once for one falling edge and not for a rising one. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.

## Milestones

- [x] In core/avr, an edge on INT0 or INT1 sets its EIFR flag as EICRA asks (either edge, falling, rising), the vector is taken once when EIMSK and I allow it, and the low-level setting asks for as long as the pin is low without latching a flag: tests/avr/test_pin_interrupts.py passes, and fails on the core as it was.
- [x] A change on a pin PCMSK0 to PCMSK2 picks sets its port's PCIFR flag and takes its port's vector, a masked pin does neither, and requests waiting together are taken in vector order, pins before timer 0: tests in tests/avr/test_pin_interrupts.py pass.
- [x] An edge the program makes itself on an output pin counts as one from outside does, and a pin interrupt wakes a sleeping program: tests in tests/avr/test_pin_interrupts.py pass.
- [x] A compiled Arduino sketch's FALLING handler on pin 2 runs once for one falling edge and not for a rising one: a test in tests/avr/test_pin_interrupts.py passes with avr-g++ present, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-435's change in it.

**Note 2026-12-24:** Taken. OH-435 holds core/avr and webui/boards/atmega328p.py while it lands the input pins, so this ticket claims only its new test files until then; its core change is built on OH-435's commit in the meantime and does not land before it.

**Note 2026-12-24:** OH-435 is done and the change is written and tested on top of it (branch oh-446, not on master). It waits for its files: OH-445 holds core/avr/cpu.cc, OH-437 webui/boards/atmega328p.py, and OH-442 core/avr/{cpu.h,exec.cc,abi.h,abi.cc,abi.py} with tests/avr/test_ports.py and tests/avr/test_datasheet_edges.py.

**Note 2026-12-24:** An opus critic confirmed the plan: one list of interrupts in vector order, which timer 0's overflow joins, and every flag in it write-one-to-clear. Milestones 1 to 4 ticked: tests/avr/test_pin_interrupts.py passes on the change and every test in it fails on the core without it. For whoever lands second, this or OH-445: EIFR, PCIFR and EIMSK are in reach of `sbi` and `cbi` as TIFR0 is, so its single-bit write has to cover every flag register in the list and not only the timer's. Not shown: that SoftwareSerial receives. Its delays count cycles, and this core charges one per instruction.

**Note 2026-12-24, landing order:** Agreed with OH-440, going on from the order OH-436 records: OH-442, OH-436, OH-438, OH-441, OH-440, OH-439, OH-443, then this one. A ticket ahead that is blocked is passed over. OH-436 brings its own list of interrupts sorted by vector, so this change drops its list and adds INT0, INT1 and PCINT0 to PCINT2 to OH-436's. It takes the ABI version after OH-443's and claims the core and board files once OH-443 is done.

**Note 2026-12-24, as landed:** Rebuilt on the shared interrupt list OH-436 brought, after OH-439's watchdog and OH-443's SPI; INT0, INT1 and PCINT0 to PCINT2 are five more sources in it. An opus architect approved the final shape: its random runs of the pins against a model of its own, and of the SPI with and without this change, found no difference. On the ticks' claim that every test in tests/avr/test_pin_interrupts.py fails on the core without the change: all 19 do, but 18 only because the functions they call do not exist there. The compiled sketch's test is the one that fails on behaviour, and breaking the change a line at a time is what shows the others catch a wrong answer. Cost, measured in a loop of `nop`: about 23% more time per instruction (20.8 ns against 16.9), because the core looks at five more sources each step. A pin interrupt ends an idle sleep only; power-down ended by a pin is OH-465, which builds on OH-451.
