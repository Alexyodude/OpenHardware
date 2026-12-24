---
id: OH-451
title: A power-down sleep that the watchdog wakes is refused on the simulated Uno
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-439, which models the watchdog. The common low-power sketch sets WDIE, sleeps in SLEEP_MODE_PWR_DOWN and wakes every few seconds on WDT_vect. core/avr/exec.cc still refuses every sleep mode but idle as unimplemented, loudly, so that sketch stops at its first sleep. In power-down the watchdog keeps running and the IO clock does not, so timer 0 and with it millis() must stand still while the part sleeps; an idle sleep advances both. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN and wakes on WDT_vect prints a line per wake, millis() has not counted the time asleep, and a power-down with nothing to wake it is still refused. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and a new test under tests/avr. It builds on OH-439, so it starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress), and core/avr/{cpu.h,cpu.cc,exec.cc} are claimed by OH-438 (in-progress) with OH-441, OH-440, OH-439, OH-443 and OH-446 queued on them after it.
