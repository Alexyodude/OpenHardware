---
id: OH-452
title: The simulated Uno starts without what Optiboot does to MCUSR and the watchdog
status: done
priority: P2
owner: worker/oh-452
created: '2026-12-24'
touches:
- tests/avr/test_optiboot_start.py
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/arduino/watchdog.cpp
- tests/avr/test_ports.py
- tests/avr/test_watchdog.py
- webui/boards/atmega328p.py
---

Found in OH-439, which models the watchdog. A real Uno enters Optiboot after every reset. Optiboot reads MCUSR, clears it, turns the watchdog off, and leaves the reset cause only in r2 (optiboot.c in ArduinoCore-avr 1.8.8, bootloaders/optiboot, lines 287-290 and 653-659). The simulated Uno has no bootloader, so two things differ: a sketch finds WDRF set in MCUSR after a watchdog restart, which on a real Uno it reads as 0; and the watchdog is still running at 16 ms when setup() starts, so a sketch whose setup() is slower than that and does not turn it off restarts for ever here and not on the board. webui/boards/atmega328p.py says so. Decide whether the board should start as Optiboot leaves the part, and if so how a program run bare still gets the chip's own behaviour. OH-439's done condition wants WDRF seen in MCUSR, so its compiled-sketch test has to be settled with it. Files it needs: webui/boards/atmega328p.py, perhaps core/avr/cpu.h and core/avr/cpu.cc, and tests/avr/test_watchdog.py. It starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress). It also asks for a design decision, whether the board starts as Optiboot leaves the part and how a bare program still gets the chip's own behaviour, and its files are held: webui/boards/atmega328p.py and core/avr/{cpu.h,cpu.cc} by OH-438, tests/avr/test_watchdog.py by OH-439.

**Note 2026-12-24:** Taken by worker/oh-452. The files the fix needs are held by OH-438 and OH-439, so it is designed, built and tested on top of OH-439's commit and waits here as a patch if they have not landed by then.

## Milestones

- [x] What Optiboot leaves behind is measured, by running the image `boards.txt` names for the Uno, not only read from its source
- [x] An opus critic has confirmed how the board starts and how a bare program keeps the chip's own behaviour
- [x] On the Uno, a watchdog restart starts the sketch with MCUSR 0 and the watchdog stopped, in a test that fails without the fix
- [x] On the bare chip, a watchdog restart still leaves WDRF set and the watchdog running, in a test
- [x] OH-439's compiled-sketch test agrees with the new start, and the AVR suite and the checkers pass
- [x] A separate reviewer has approved the change

**Note 2026-12-24:** Milestone 1, measured by running `optiboot_atmega328.hex` on
OH-439's core from 0x3F00 after a real bite: MCUSR and WDTCSR are 0 when it
reaches the sketch. The first paragraph above is wrong about r2: this Optiboot
writes the reset cause to no register a sketch can read. r24 holds it and is
overwritten before the jump, and r2 is never written.

**Note 2026-12-24:** Milestone 2, the design an opus critic confirmed: `install()`
maps the watchdog with a new flag, `bootloader_clears`, and with it a bite ends
with both registers at 0. Without the flag, which is the default, the core gives
the chip's own behaviour, so a bare program maps the watchdog again after
`install()`. Refused: a stub of our own in flash, which a full-size image
overwrites and which shows code nobody loaded; and saying it in the docs only,
which leaves a slow `setup()` restarting for ever.

**Note 2026-12-24:** Milestones 3 to 5: with the flag turned off in the board, all
four tests of tests/avr/test_optiboot_start.py and the compiled-sketch test fail;
with it on, tests/avr passes. One of the four runs Optiboot itself and compares
every register and all of the data space with the flagged core; it skips where no
Arduino core is installed. The compiled sketch now finds WDRF clear twice on the
Uno, and the same image on a bare chip finds it set the second time, so that run
now carries OH-439's done condition. Every checker passes but the three that skip
without PICSimLab's source, and so do the other suites. Milestone 6: an architect
agent approved the final commit, its four small findings being fixed in it.

**Note 2026-12-24:** Landing came back: OH-441 holds core/avr and
webui/boards/atmega328p.py, and OH-439, whose watchdog this changes, has not
landed. The change waited in this ticket as a patch until 2026-12-25.

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-439 is done, OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** OH-438, OH-439 and OH-441 are done and the files are free, so the patch is applied on current master, with ABI version 17. Nothing else in it changed. tests/avr passes with nothing skipped, the run of Optiboot itself among them; with the flag off in the board, the four tests of tests/avr/test_optiboot_start.py and the compiled-sketch test fail. The whole suite and every checker pass, except the three that skip without PICSimLab's source.

**Note 2026-12-25:** An opus architect agent approved the change as refitted. It compared the flagged core with a bare chip running Optiboot while the timers, SPI, ADC and pin interrupts were set up, awake and in power-down, with and without an EEPROM write under way: only the bytes the board's description lists differ. Its one wording fix, on which values outlive a restart, is made.

**Note 2026-12-25:** Landed: a watchdog restart on the simulated Uno ends with MCUSR 0 and the watchdog stopped, and a bare chip keeps WDRF and WDE set.
