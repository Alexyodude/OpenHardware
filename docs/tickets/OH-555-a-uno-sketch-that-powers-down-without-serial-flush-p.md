---
id: OH-555
title: A Uno sketch that powers down without Serial.flush prints its whole line
status: done
priority: P2
owner: worker/batch-oh-554
created: '2026-12-25'
touches:
- webui/boards/atmega328p.py
- tests/avr/test_power_down.py
---

Found in OH-451, which lets the simulated Uno take a power-down sleep. On the part the USART runs from the IO clock, which power-down stops, so a sketch that prints and sleeps without Serial.flush() loses the end of its line or garbles it. Here core/avr's transmitter finishes a byte before the next instruction, as the Usart comment in core/avr/cpu.h states, so the line comes out whole and the missing flush goes unseen. Checked: tests/avr/arduino/power_down.cpp with its Serial.flush() taken out still prints 'woke at 0' whole at each of three wakes. What the part prints was not measured; it is reasoned from the datasheet's sleep mode table.

A real fix gives a byte the time its baud rate takes, counted on the IO clock (io_clock_ in Cpu), with UDRE0 and TXC0 following it and the USART_UDRE interrupt raised, which Arduino's ring buffer needs. That changes when every serial sketch prints. The thinner choice is to say in webui/boards/atmega328p.py that a power-down does not cut serial output off. Done when a compiled sketch without the flush no longer prints its whole line before it sleeps and the same sketch with it does, or when the board's text names the difference.

Files it needs, not claimed here because OH-465 needs them first: core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py, with a new test under tests/avr.

**Note 2026-12-25:** Skipped by the OH-554 batch (worker/batch-oh-554): both fixes named here need files that OH-469, in progress, claims: core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py (tools/tickets.py owner, 2026-12-25). The thinner text-only choice needs atmega328p.py too. Nothing was changed; take it once OH-469 is done. The full baud-time fix changes when every serial sketch prints, which is bigger than a P3.

**Note 2026-12-25:** Closed in 857757af by the text-only choice, taken up once OH-469 was done, which supersedes the skip note above: webui/boards/atmega328p.py names the difference, and tests/avr/test_power_down.py pins it.
