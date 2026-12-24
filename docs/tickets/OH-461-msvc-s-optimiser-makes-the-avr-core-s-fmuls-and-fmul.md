---
id: OH-461
title: MSVC's optimiser makes the AVR core's fmuls and fmulsu unsigned, so two tests
  fail on Windows
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-448, on master at 7239fba built with MSVC 14.44.35207 through tools/build_core.py (/O2 /Ob2). fmuls 0xFF, 0xFF gives R1:R0 = 0xFC02 and the manual says 0x0002; fmulsu 0xFF, 0x02 gives 0x03FC for 0xFFFC. tests/avr/test_conformance.py::test_nothing_the_core_executes_disagrees_with_the_oracle and tests/avr/test_datasheet_edges.py::test_the_fractional_multiplies_follow_the_manual fail for it. The C++ in core/avr/exec.cc is right: the same sources built with /Od, with /O1, and with /O2 /d2SSAOptimizer- all give the right answers, and /O2 with /Ob2 or /Ob1 does not, so the compiler drops the sign of 'left_signed ? static_cast<int8_t>(rd) : rd' and of its twin for Rr. Done when the block is written in a shape this compiler gets right, with a comment saying why, and both tests pass on a fresh Windows build. Prefer that to turning the optimiser down for the whole core.

File it needs: core/avr/exec.cc, which OH-438 holds (in-progress), so this waits until OH-438 is done and claims the file then.
