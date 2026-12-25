---
id: OH-592
title: core/avr/cpu.h says note_executed clears timers_moved_, and clock_io does
status: in-progress
priority: P3
owner: worker/batch-oh-568
created: '2026-12-25'
touches:
- core/avr/cpu.h
- tests/avr/test_cpu_h_comments.py
---

The comment on Cpu::timers_moved_ in core/avr/cpu.h says that note_executed clears the flag and looks for the edges. Cpu::clock_io in core/avr/cpu.cc does both. The comment came with OH-449 (891162f8), and OH-470's reviewer found it. Done when the comment names clock_io. No behaviour changes. The file is core/avr/cpu.h, not claimed here because OH-469 is next in core/avr. Take it once OH-469 is done.
