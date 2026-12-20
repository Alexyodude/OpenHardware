---
id: OH-357
title: A riscv32 test inherits the last test's doorbell ring, because the session
  core's reset forgets regions and not rang_at
status: open
priority: P2
created: '2026-12-03'
---

Found 2026-12-03 under OH-303. tests/riscv32/test_mmio.py::test_a_push_that_rings_and_then_faults_is_a_fault_and_not_a_ring passes in a full run of the file and fails whenever tests/riscv32/test_mmio.py::test_a_service_that_raises_anything_else_is_a_service_fault runs before it on its own (pytest those two node ids in that order; also pytest tests/riscv32/test_mmio.py -k fault): assert cpu._lib.riscv32_rang_at(cpu._handle) == 0 sees 1610690564 (0x60013004), a ring the earlier test left. The session-scoped cpu is reset between tests by the autouse _fresh_board in tests/riscv32/conftest.py, which clears regions, extensions and registers and does not clear the doorbell the core last rang (nor, so far as it says, mapped registers). test_a_reset_forgets_which_doorbell_rang shows Cpu.reset() does clear it. Done when _fresh_board leaves no ring behind (by reset() or the narrowest call that clears it) and the two-id run above passes; check -k fault on the whole file too. 

**Claims nothing yet.** Its fix needs `tests/riscv32/conftest.py`, which OH-161 holds through `tests/riscv32/**`; two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds it with `tickets set --touch` once OH-161 is done.

**Note 2026-12-20:** Skipped by the batch-oh-357 worker: the only file the fix edits, tests/riscv32/conftest.py, is held by OH-161 (in-progress, tests/riscv32/**), and two open tickets may not claim one file (rules/ticket-claims.md section 2). Take it with 'tickets set --touch tests/riscv32/conftest.py' once OH-161 is done.
