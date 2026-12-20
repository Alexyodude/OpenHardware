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

**Note 2026-12-20:** Re-checked 2026-12-20 under the oh-357 worker; still blocked, nothing claimed or edited. OH-161 is still in-progress and holds tests/riscv32/** and core/riscv32/**, and a loan from it is not something a worker in auto mode can make (refused on three earlier runs), so this waits for OH-161 to close or for the owner to lend tests/riscv32/conftest.py. THE LEAK, more precisely than the title: the stale value is Handle::rang_at in core/riscv32/abi.cc, which lives on the ABI handle rather than in riscv32::Cpu. Cpu::clear_regions already zeroes the core's own rung_, so clear_regions cannot reach it; only riscv32_reset does. Reproduced at 9321571 (the two node ids in that order: 1 failed 1 passed; -k fault: 1 failed 25 passed). THE FIX, verified on a copy of tests/riscv32 in /tmp run against this tree's built core: in _fresh_board, replace cpu.clear_regions() with cpu.reset() (reset clears regions, every mapped register, extensions, registers and rang_at; the fixture sets regions, extensions and registers again straight after). With that one line, the two-id run is 2 passed, -k fault is 26 passed, and the whole tests/riscv32 is 365 passed, 64 skipped (oracle skips). The narrower alternative, zeroing rang_at in riscv32_clear_regions in abi.cc, is also OH-161's and changes the ABI's meaning, so the conftest line is the fix to land.
