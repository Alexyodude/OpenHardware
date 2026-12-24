---
id: OH-452
title: The simulated Uno starts without what Optiboot does to MCUSR and the watchdog
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-439, which models the watchdog. A real Uno enters Optiboot after every reset. Optiboot reads MCUSR, clears it, turns the watchdog off, and leaves the reset cause only in r2 (optiboot.c in ArduinoCore-avr 1.8.8, bootloaders/optiboot, lines 287-290 and 653-659). The simulated Uno has no bootloader, so two things differ: a sketch finds WDRF set in MCUSR after a watchdog restart, which on a real Uno it reads as 0; and the watchdog is still running at 16 ms when setup() starts, so a sketch whose setup() is slower than that and does not turn it off restarts for ever here and not on the board. webui/boards/atmega328p.py says so. Decide whether the board should start as Optiboot leaves the part, and if so how a program run bare still gets the chip's own behaviour. OH-439's done condition wants WDRF seen in MCUSR, so its compiled-sketch test has to be settled with it. Files it needs: webui/boards/atmega328p.py, perhaps core/avr/cpu.h and core/avr/cpu.cc, and tests/avr/test_watchdog.py. It starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress). It also asks for a design decision, whether the board starts as Optiboot leaves the part and how a bare program still gets the chip's own behaviour, and its files are held: webui/boards/atmega328p.py and core/avr/{cpu.h,cpu.cc} by OH-438, tests/avr/test_watchdog.py by OH-439.
