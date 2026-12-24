---
id: OH-461
title: MSVC's optimiser makes the AVR core's fmuls and fmulsu unsigned, so two tests
  fail on Windows
status: in-progress
priority: P2
owner: worker/oh-461
created: '2026-12-24'
touches:
- tests/avr/test_fractional_multiply.py
- core/avr/exec.cc
---

Found in OH-448, on master at 7239fba built with MSVC 14.44.35207 through tools/build_core.py (/O2 /Ob2). fmuls 0xFF, 0xFF gives R1:R0 = 0xFC02 and the manual says 0x0002; fmulsu 0xFF, 0x02 gives 0x03FC for 0xFFFC. tests/avr/test_conformance.py::test_nothing_the_core_executes_disagrees_with_the_oracle and tests/avr/test_datasheet_edges.py::test_the_fractional_multiplies_follow_the_manual fail for it. The C++ in core/avr/exec.cc is right: the same sources built with /Od, with /O1, and with /O2 /d2SSAOptimizer- all give the right answers, and /O2 with /Ob2 or /Ob1 does not, so the compiler drops the sign of 'left_signed ? static_cast<int8_t>(rd) : rd' and of its twin for Rr. Done when the block is written in a shape this compiler gets right, with a comment saying why, and both tests pass on a fresh Windows build. Prefer that to turning the optimiser down for the whole core.

## Milestones

- [x] The fault is reproduced outside the core: a small program with the same block, built by MSVC 19.44 at /O2 /Ob2, gives wrong signed products, and at /Od none.
- [x] The new shape gives the right product for all 256 by 256 operands of fmul, fmuls and fmulsu in that program, at /O2 /Ob2, /O2 /Ob1 and /O1, on MSVC 19.43, 19.44, 19.50 and 19.51.
- [x] core/avr/exec.cc has that shape with a comment saying why, and every operand pair of the three instructions stepped through the built core matches the manual: a test in tests/avr passes.
- [x] tests/avr, the rest of the suite and every checker of tools/checkall.py pass on the change on top of origin/master.
- [ ] tests/avr/test_conformance.py and tests/avr/test_datasheet_edges.py pass on a fresh Windows build.

**Note 2026-12-24:** Reproduced away from the core on Compiler Explorer, which runs MSVC's output: a thirty-line program with a renamed copy of the block, swept over every operand pair. MSVC 19.43, 19.44, 19.50 and 19.51 all get it wrong at /O2 /Ob2, so a newer compiler is no way out. Casting both arms to int does not help, and an if in place of the ternary is wrong at /O1 as well. Subtracting twice the sign bit where the operand is signed is right in all of them, at /O2 /Ob2, /O2 /Ob1 and /O1. core/avr/exec.cc is still OH-438's; its timer 1 is committed on its branch and not on master.

**Note 2026-12-24:** How many of the 65,536 `fmuls` and as many `fmulsu` pairs the old shape got wrong there: 65,024 on 19.43, 19.44 and 19.50 at /O2 /Ob2, 81,280 on 19.51 at /O2 /Ob2 and on 19.44 at /O2 /Ob1, none on 19.44 at /O1 or /Od. The new shape: none on any of the four at /O2 /Ob2, /O2 /Ob1 or /O1.

**Note 2026-12-24:** The fix is in core/avr/exec.cc, on top of OH-441's EEPROM. tests/avr/test_fractional_multiply.py steps every operand pair of the three instructions; it passes, and fails with the sign taken out of `left`. The whole suite passes with it, and so does every checker except check_layering, check_board_contract and check_part_schemas, which skip here for want of a PICSimLab source checkout. An architect review approved it.

**Note 2026-12-24:** What is left is the last milestone, and it needs a Windows machine: the workers' host is Linux, where the old shape passed too. On Windows, with this on master: `python tools/build_core.py`, then `python -m pytest tests/avr/test_conformance.py tests/avr/test_datasheet_edges.py tests/avr/test_fractional_multiply.py`. If they pass, tick it and set this ticket done. OH-466 asks for a CI run that would do the same.
