---
id: OH-466
title: No CI run builds the cores with MSVC, so what only that compiler gets wrong
  is found by hand
status: in-progress
priority: P2
owner: worker/oh-466
created: '2026-12-24'
touches:
- .github/workflows/windows-cores.yml
---

Found in OH-461. Every workflow here runs on Ubuntu, so tools/build_core.py's Windows half and the cores as MSVC compiles them are only ever tried on somebody's own machine. MSVC's optimiser made fmuls and fmulsu unsigned in core/avr, and two tests that catch it fail on Windows for it, which came out only when OH-448 was worked there; the same sources pass under gcc. The core code nearest in shape, a conditional choice between a sign-extended and a plain value, is in core/cortexm0/thumb2.cc and core/riscv32/exec.cc, and OH-461 did not check those under MSVC. Needs: a workflow on a windows runner that runs tools/build_core.py and then the core suites (tests/avr, tests/cortexm0, tests/riscv32, tests/rv32 and tests/i8086 to start with), run on a change under core/ or tools/build_core.py. Done when it is green on master, and a run on a branch with the old fractional multiply block put back is red on tests/avr. It also gives OH-461 its last milestone, a pass on a fresh Windows build. Pushing a file under .github/workflows needs a credential with the workflow scope, which the workers' does not have, so the push is the owner's.
