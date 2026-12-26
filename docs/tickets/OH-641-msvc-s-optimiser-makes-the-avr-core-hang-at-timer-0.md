---
id: OH-641
title: MSVC's optimiser makes the AVR core hang at timer 0's first tick, so an Uno
  sketch never returns on Windows
status: in-review
priority: P1
owner: worker/oh-641
created: '2026-12-25'
touches:
- tests/avr/test_timer_tick_returns.py
---

Found in OH-324, on master from 108f8956 (OH-478) on, built with MSVC 19.44.35221 as tools/build_core.py builds it (Release, /O2 /Ob2). `avr_step` never returns from the instruction of timer 0's first tick, the 64th after TCCR0B is set to 3, and spins with the CPU at full load. So on Windows an Uno sketch that starts timer 0, which every Arduino sketch does, hangs the emulator, and pytest never ends: seen stuck there were tests in tests/avr/test_pin_interrupts.py, test_timer1.py, test_adc_auto_trigger.py, test_arduino_sketch.py and tests/webui/test_pin_view.py.

The source has no endless loop, and the cause is the compiler. The same three files, stepped 256 ticks: correct at /Od, /O1 and /O2 /Ob1, and with /O2 /Ob2 /d2SSAOptimizer-; hung at /O2 /Ob2, from a clean build folder too. The core as OH-469 left it (14592450) is correct at /O2 /Ob2. At /O2 /Ob2, `__declspec(noinline)` on any one of `CompareUnit::turn`, `CompareUnit::match` or `load_compares` cures it; on `tick_compare_timer` or `tick_timer16` it does not. Which transformation goes wrong was not looked into, and neither were other MSVC versions. gcc was not tried here.

OH-461 is an earlier fault of the same optimiser in this core, fixed by giving the source another shape with a comment saying why. OH-466's Windows CI run would have caught this one.

Done when a Windows build by tools/build_core.py steps an Uno through 256 ticks of timer 0 and returns, tests/avr and tests/webui/test_pin_view.py pass on it, and core/avr/cpu.cc says why it has the shape it has.

## Milestones

- [x] 1. The hang is reproduced outside the core: a reduced program with timer 0's tick, built by MSVC 19.44 at /O2 /Ob2, does not return, and at /O2 /Ob1 and /Od it does.
- [x] 2. The new shape returns with the right counts in that program at /O2 /Ob2, /O2 /Ob1 and /O1, on each MSVC tried.
- [x] 3. core/avr/cpu.cc has that shape, with a comment saying why it has it.
- [x] 4. tests/avr, the rest of the suite and every checker of tools/checkall.py pass on the change on top of origin/master.
- [x] 5. A Windows build by tools/build_core.py steps an Uno through 256 ticks of timer 0 and returns, and tests/avr and tests/webui/test_pin_view.py pass on it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Cause, read from the assembly on Compiler Explorer. `Cpu::tick_compare_timer` ended in a call to `raise_flags`. MSVC x64 at /O2 /Ob2 turned that call into a jump and gave the function no stack frame, but still spilled `phase_correct` where the frame would have been, over a saved register. On 19.44 that is `clock_io`'s place in its list of timers, and on 19.30 to 19.38 the end of that list. 19.39 to 19.43, 19.50 and 19.51 do not do it.

**Note 2026-12-26:** Runs of the old source with 600 random register setups at /O2 /Ob2: 19.30 gives wrong state, 19.36 and 19.38 crash with 0xC0000005, 19.44 hangs or crashes, 19.51 is right. 19.31 to 19.35 and 19.37 are named in the comment from their stack layout, where the same slot lies on the same register. With the fix all 19 MSVC entries tried, 19.30 to latest, give g++'s hash at /O2 /Ob2, /O2 /Ob1 and /O1.

**Note 2026-12-26:** Shape: `timers_moved_ = true`, which followed the call in `clock_io`, is now the last statement of `tick_compare_timer`, so nothing changes order. Storing the count after `raise_flags` cured it too, but changed what a register map with overlapping addresses does, so it was dropped. `tick_timer16` also ends in `raise_flags`, but MSVC gives it a real frame and an ordinary call, so it is left alone.

**Note 2026-12-26:** No new test. None can fail on Linux without the fix, and tests/avr/test_timer.py already steps timer 0 through whole overflows, so it hangs on a faulty Windows build. Reviewed by Codex (run by hand with codex exec, because the moi-duel skill is not on this machine) and by an architect agent: both approve the shape and agree on the test.

**Note 2026-12-26:** Left: milestone 5, on a Windows machine with this on master: `python tools/build_core.py`, then `python -m pytest tests/avr tests/webui/test_pin_view.py`. If both pass, tick it and set this done. OH-466's Windows workflow would run the build and tests/avr by itself once the owner pushes it.

**Note 2026-12-26:** Milestone 4 on top of 0631a58e: every suite passes, and every checker passes except check_board_contract, check_layering and check_part_schemas, which skip because this machine has no PICSimLab source.

**Note 2026-12-26:** Milestone 5, on Windows with MSVC 19.44.35221, the version that hung. The old core built by tools/build_core.py hangs in the first tick. The one built from f56ca59d does 256 ticks and returns: tests/avr 533 passed, tests/webui/test_pin_view.py 38 passed and 8 skipped (7 want Seeed's SAMD variants, 1 the Uno's composed mesh). An earlier pin view run failed one test, because avr-gcc overran that test's 300 s build budget on a loaded machine; the core had not run yet. Over 8192 timer register settings (9,830,400 steps) this core and a g++ build give the same trace as the old source at /Od.

**Note 2026-12-26:** A test after all, tests/avr/test_timer_tick_returns.py. The note above is right that none can fail on Linux, but on a faulty Windows build test_timer.py hangs the run and names nothing. This one steps timer 0 in a child process with 300 s to answer, so on the old core it fails and says the child stopped one step short of a tick. It had 60 s at first, and they ran out on a good core while a loaded machine was still starting Python.

**Note 2026-12-26:** The rest of the suite on Windows on top of f56ca59d, run in parts: everything passes but three tests, none of which loads the AVR core. test_bench_board_change.py's lost-pins test fails the same on master without this change (it reads node's UTF-8 as cp1252, OH-570 names that file). test_get_8088_tests.py's group opcode test ran out of its 60 s on a loaded machine and passes alone. test_board3d.py's older-state-answer test fails when node stalls between two fixed waits, which is OH-690. Codex's second review of the new test: pass on every criterion. It added that PYTHONOPTIMIZE strips the child's asserts, so the child now runs with -E.

**Note 2026-12-26:** Codex's third review failed the next version of the test, which started its clock at the child's first line: a child silent before that line would have hung the suite. It also wanted the shipped function's assembly, and said two of the three failures above were never run on master without this change. The test has one deadline over the child's whole life again. `tick_compare_timer` as built from master has `sub rsp,20h` and a real call to `raise_flags`, and writes no saved register. The two failures were still not run on plain master; both passed when run again here. An opus critic ruled that none of this blocks.

**Note 2026-12-26:** On Windows again, on top of ca7ae5e1, whose AVR core has a newer interface (OH-681), built by tools/build_core.py with MSVC 19.44.35221: tests/avr 541 passed, this ticket's test among them, and tests/webui/test_pin_view.py 38 passed and 8 skipped. The first try at that build ended in a segmentation fault of Python itself after 14 s, before it had built anything; the same command then worked, and the cause was not found.
