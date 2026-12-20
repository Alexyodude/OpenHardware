---
id: OH-367
title: clear_registers leaves CONTROL.FPCA and the FP registers set from the previous
  image
status: done
priority: P3
created: '2026-12-20'
touches:
- core/cortexm0/cpu.cc
- core/cortexm0/cpu.h
- tests/cortexm0/test_special_registers.py
- tests/cortexm0/test_vfp.py
- tests/cortexm0/test_clear_registers_fp.py
---

Found 2026-12-20 under OH-288, whose tests share one session core and had to call set_fp([0]*32, 0) around each one because a previous test's FPCA made the next exception stack an extended frame (0xFFFFFFED instead of 0xFFFFFFFD). Cpu::clear_registers resets SystemControl, FPCCR and FPCAR with it, but not fpca_, the S registers or FPSCR, so on a real reset (ARM DDI0403E B1.5.5, TakeReset: CONTROL.FPCA = 0, FPCCR reset values) the model differs from the part and one image's FP context leaks into the next. Done when clear_registers resets what TakeReset resets, a test shows an FPCA set by one run cleared by it, and the set_fp workarounds in tests/cortexm0/test_special_registers.py are dropped. core/cortexm0/cpu.cc and cpu.h are claimed by OH-288 until it lands and so are named here rather than in touches.

**Note 2026-12-20:** Landed: clear_registers now resets fpca_, S0-S31 and FPSCR (TakeReset, DDI0403E B1.5.5); tests/cortexm0/test_clear_registers_fp.py holds it; the set_fp workarounds in test_special_registers.py's m4 fixture are dropped. test_vfp.py's set_fp calls are fixtures setting values, not workarounds, and stay.
