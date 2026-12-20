---
id: OH-373
title: Armv6-M disassembly ignores BL's J1 and J2, so a BL beyond +-4 MB renders as
  .short
status: done
priority: P3
created: '2026-12-20'
touches:
- core/cortexm0/disasm.py
- tests/cortexm0/test_disasm.py
---

core/cortexm0/disasm.py's V6M path (format 19, ~line 1440) decodes BL the Armv4T way: it accepts a second halfword only when hw2[15:11] is 11111 or 11101 and builds the offset from hw1[10:0] and hw2[10:0], never reading J1 (hw2[13]) or J2 (hw2[11]). Armv6-M's BL is T1 of DDI0419 A6.7.13, where I1 = NOT(J1 EOR S) and I2 = NOT(J2 EOR S). So every BL whose target is more than about 4 MB away renders as '.short 0xf0xx', width 2, and the listing desyncs: decode(0xF000, 0, 0xD000) gives ('.short\t0xf000', 2) where arm-none-eabi-objdump -Mforce-thumb prints 'bl 0xc00004'. It also prints 'blx' for op2 = 1x0 (hw2 0xE800), which since OH-369 the V6M core refuses as UNDEFINED; objdump prints blx there too, so whether V6M renders it as blx or .short is for the fix to decide and say. Done when every BL hw2 (0xD000-0xDFFF, 0xF000-0xFFFF) under V6M renders as objdump renders it, width 4, with a test that fails on the current decoder. Found while doing OH-369.
