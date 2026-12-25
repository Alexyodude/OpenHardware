---
id: OH-641
title: MSVC's optimiser makes the AVR core hang at timer 0's first tick, so an Uno
  sketch never returns on Windows
status: open
priority: P1
created: '2026-12-25'
touches:
- core/avr/cpu.cc
---

Found in OH-324, on master from 108f8956 (OH-478) on, built with MSVC 19.44.35221 as tools/build_core.py builds it (Release, /O2 /Ob2). `avr_step` never returns from the instruction of timer 0's first tick, the 64th after TCCR0B is set to 3, and spins with the CPU at full load. So on Windows an Uno sketch that starts timer 0, which every Arduino sketch does, hangs the emulator, and pytest never ends: seen stuck there were tests in tests/avr/test_pin_interrupts.py, test_timer1.py, test_adc_auto_trigger.py, test_arduino_sketch.py and tests/webui/test_pin_view.py.

The source has no endless loop, and the cause is the compiler. The same three files, stepped 256 ticks: correct at /Od, /O1 and /O2 /Ob1, and with /O2 /Ob2 /d2SSAOptimizer-; hung at /O2 /Ob2, from a clean build folder too. The core as OH-469 left it (14592450) is correct at /O2 /Ob2. At /O2 /Ob2, `__declspec(noinline)` on any one of `CompareUnit::turn`, `CompareUnit::match` or `load_compares` cures it; on `tick_compare_timer` or `tick_timer16` it does not. Which transformation goes wrong was not looked into, and neither were other MSVC versions. gcc was not tried here.

OH-461 is an earlier fault of the same optimiser in this core, fixed by giving the source another shape with a comment saying why. OH-466's Windows CI run would have caught this one.

Done when a Windows build by tools/build_core.py steps an Uno through 256 ticks of timer 0 and returns, tests/avr and tests/webui/test_pin_view.py pass on it, and core/avr/cpu.cc says why it has the shape it has.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
