---
id: OH-451
title: A power-down sleep that the watchdog wakes is refused on the simulated Uno
status: in-progress
priority: P2
owner: worker/oh-451
created: '2026-12-24'
touches:
- tests/avr/test_power_down.py
- tests/avr/arduino/power_down.cpp
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/exec.cc
- webui/boards/atmega328p.py
---

Found in OH-439, which models the watchdog. The common low-power sketch sets WDIE, sleeps in SLEEP_MODE_PWR_DOWN and wakes every few seconds on WDT_vect. core/avr/exec.cc still refuses every sleep mode but idle as unimplemented, loudly, so that sketch stops at its first sleep. In power-down the watchdog keeps running and the IO clock does not, so timer 0 and with it millis() must stand still while the part sleeps; an idle sleep advances both. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN and wakes on WDT_vect prints a line per wake, millis() has not counted the time asleep, and a power-down with nothing to wake it is still refused. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and a new test under tests/avr. It builds on OH-439, so it starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress), and core/avr/{cpu.h,cpu.cc,exec.cc} are claimed by OH-438 (in-progress) with OH-441, OH-440, OH-439, OH-443 and OH-446 queued on them after it.

## Milestones

- [x] In core/avr, a sleep in SLEEP_MODE_PWR_DOWN with the watchdog's interrupt enabled halts until the time-out and then takes the WDT vector, and timer 0's count is what it was when the part went to sleep, where an idle sleep of the same length advances it: tests/avr/test_power_down.py passes, and fails on the core as it was.
- [x] A power-down that the watchdog will not end is still refused, a running timer 0 with its interrupt enabled included, and so is every other sleep mode but idle: tests in tests/avr/test_power_down.py pass.
- [x] A compiled Arduino sketch that sleeps in SLEEP_MODE_PWR_DOWN and wakes on WDT_vect prints a line per wake, and its millis() has not counted the time asleep: a test in tests/avr/test_power_down.py passes with avr-g++ present, and fails on the core as it was.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-439's change in it.

**Note 2026-12-24:** Taken. OH-439's watchdog is written and not landed, and core/avr/{cpu.h,cpu.cc,exec.cc} are claimed by the tickets of the landing order OH-436 records. This ticket claims only its new test files until then; its core change is built on the local branch oh-439 in the meantime and does not land before it. It goes after OH-446, last in that order, or as soon as OH-439 is on master and the three core files are free.

**Note 2026-12-24, later:** Written, reviewed and tested on the local branch `oh-451-power-down` (c5647a02), one commit on top of OH-439's f23da159, which has OH-441's EEPROM and ABI version 10; this change moves no ABI version. It is not on master, and the ticks above are for that branch. There the whole suite passes, and so do the checkers, except the three that skip without a PICSimLab source checkout. Nineteen one-line breaks of the change each fail a test, and without the change six of the eight new tests fail, the compiled sketch among them. How it works: `Cpu` counts the steps its IO clock has run, `io_clock_`, which stands still in power-down and starts again at a reset. All three timers count from it; the watchdog and the EEPROM's write still count every step. A power-down is accepted only when the watchdog can end it (WDE, or WDIE with I set), and EEPROM ready does not end one: it is taken after the watchdog's wake. Milestone 2 said "that nothing modelled can end"; a pin is modelled once OH-446 lands, so it now names the watchdog, and a power-down only a pin can end is OH-465, whose worker should build on this branch. An opus critic accepted the plan and an opus architect approved the change; its two findings, both comments, are fixed.

Not modelled: the start-up delay after a power-down. Not checked against the datasheet: that an interrupt already waiting at `sleep` is taken at once, and that an EEPROM write finishes during a power-down, as both do here.

It waits for OH-448, OH-440 and OH-439, in that order as they stand now; it can land as soon as OH-439 is on master and the core files are free, before OH-443 and OH-446 if they are not ready. It then needs core/avr/{cpu.h,cpu.cc,exec.cc}, webui/boards/atmega328p.py and tests/avr/test_timer.py (two comments; OH-448 holds that file now). What the others mean for its rebase:

- OH-440, the ADC: `sleep` starts a conversion there. A power-down must not start one, and both ends of `adc_done_at_` are to be counted on `io_clock_`.
- OH-446, the pins: a pin change and low-level INT0/1 wake a power-down that the watchdog bounds; edge-triggered INT0/1 must not.

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-448 is done, OH-440 is done, OH-439 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-448, OH-440, OH-439 and OH-446 are done, so what it waited for holds. OH-449, taken today, claims core/avr/{cpu.h,cpu.cc}, webui/boards/atmega328p.py and tests/avr/test_timer.py and is landing now; this change is rebased onto its commit meanwhile and claims those files, and core/avr/exec.cc, when they are free.

**Note 2026-12-25, later:** OH-449 is on master and the three core files are claimed. `webui/boards/atmega328p.py`, where only the docstring changes, goes to OH-450 first and is claimed after it. The change is rebased over OH-449 in a clone, where the whole suite passes and an opus architect approved it; it now also holds the ADC still in power-down. The line above that edge-triggered INT0/1 must not wake a power-down is wrong: DS40002061B lets them, 7810D does not, and the core lets them.

**Note 2026-12-25:** Ready to land. The whole suite and tools/checkall.py pass on the change over origin/master, with OH-439's and OH-449's changes in it; three checkers skip here because there is no PICSimLab source on this machine. Two reviewers approved it, each after breaking the change line by line and seeing a test fail for every break. The second read both datasheet editions and corrects this ticket's last word on edges: DS40002061B says in its interrupt chapter that an INT0/INT1 edge is noticed without the IO clock, and its power-down section still names only a level, as 7810D does. The core lets an edge end one, and core/avr/exec.cc says that is a choice. Not modelled: the start-up time after a power-down. Not found in either edition: that an EEPROM write finishes in a power-down, and that a conversion under way is held and not lost, as both do here. A sketch that sleeps without Serial.flush() loses the end of its line on the part and prints it whole here, which gets a ticket of its own.
