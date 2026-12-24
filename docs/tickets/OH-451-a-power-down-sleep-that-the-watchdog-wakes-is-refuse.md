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
---

Found in OH-439, which models the watchdog. The common low-power sketch sets WDIE, sleeps in SLEEP_MODE_PWR_DOWN and wakes every few seconds on WDT_vect. core/avr/exec.cc still refuses every sleep mode but idle as unimplemented, loudly, so that sketch stops at its first sleep. In power-down the watchdog keeps running and the IO clock does not, so timer 0 and with it millis() must stand still while the part sleeps; an idle sleep advances both. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN and wakes on WDT_vect prints a line per wake, millis() has not counted the time asleep, and a power-down with nothing to wake it is still refused. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and a new test under tests/avr. It builds on OH-439, so it starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress), and core/avr/{cpu.h,cpu.cc,exec.cc} are claimed by OH-438 (in-progress) with OH-441, OH-440, OH-439, OH-443 and OH-446 queued on them after it.

## Milestones

- [ ] In core/avr, a sleep in SLEEP_MODE_PWR_DOWN with the watchdog's interrupt enabled halts until the time-out and then takes the WDT vector, and timer 0's count is what it was when the part went to sleep, where an idle sleep of the same length advances it: tests/avr/test_power_down.py passes, and fails on the core as it was.
- [ ] A power-down that nothing modelled can end is still refused, a running timer 0 with its interrupt enabled included, and so is every other sleep mode but idle: tests in tests/avr/test_power_down.py pass.
- [ ] A compiled Arduino sketch that sleeps in SLEEP_MODE_PWR_DOWN and wakes on WDT_vect prints a line per wake, and its millis() has not counted the time asleep: a test in tests/avr/test_power_down.py passes with avr-g++ present, and fails on the core as it was.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-439's change in it.

**Note 2026-12-24:** Taken. OH-439's watchdog is written and not landed, and core/avr/{cpu.h,cpu.cc,exec.cc} are claimed by the tickets of the landing order OH-436 records. This ticket claims only its new test files until then; its core change is built on the local branch oh-439 in the meantime and does not land before it. It goes after OH-446, last in that order, or as soon as OH-439 is on master and the three core files are free.
