---
id: OH-303
title: Both disassemblers swallow a host fault reading the image and show it as the
  end of a region
status: in-progress
priority: P2
owner: '@oh-303'
created: '2026-12-03'
touches:
- tests/webui/test_disasm_host_fault.py
- core/cortexm0/disasm.py
---

core/cortexm0/disasm.py (~1331, ~1335) and core/riscv32/disasm.py (~520, ~529) wrap cpu.read_block in except Exception: break, meaning a read off the end of a region. That also catches the OSError ctypes raises for a fault on the host inside the core's read, and the binding's HostFault, so a core that broke while being read shows a short listing and nothing else. OH-230 made BoardSession.state catch (OSError, HostFault) from listing_view and answer listing present:false with the fault, and stop the board as faulted; that path is reachable only once the disassemblers let those two through. Narrow each except to the core's MemoryFault (not AbiError, which is HostFault's parent too). Test: fault <core>_read_block from inside disassemble_range and expect GET /api/board/state to carry a 'listing' faults entry; tests/webui/test_board_state_fault.py (OH-230) has the fault_read helper.

**Claims only its test yet.** Its fix needs `core/cortexm0/disasm.py` (held by OH-285) and `core/riscv32/disasm.py` (held by OH-161 through `core/riscv32/**`; OH-210 when filed); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds them with `tickets set --touch` once their holders are done.

**Note 2026-12-03:** Milestones. M1: test_a_read_off_the_end_of_a_region_still_ends_the_listing passes on both cores against today's disassemblers (MemoryFault still ends the listing). M2: the two host-fault tests in tests/webui/test_disasm_host_fault.py fail under --runxfail against today's disassemblers (DID NOT RAISE OSError; board stays 'running' not 'faulted') and xfail strictly in plain pytest. M3 (blocked on OH-285 and OH-161): with core/cortexm0/disasm.py and core/riscv32/disasm.py claimed, each 'except Exception' around read_block narrowed to 'except MemoryFault' (HostFault subclasses AbiError, so AbiError would still swallow it), UNFIXED removed, all three tests pass. M4: pytest and tools/checkall.py pass with the change.

**Note 2026-12-03:** M1 ticked: 1 passed. M2 ticked: --runxfail gives 2 failed (DID NOT RAISE OSError; status 'running' != 'faulted'); plain run gives 1 passed, 2 xfailed. M3 verified only in a throwaway copy outside the repo: the four narrowed excepts plus 'from core.<core>.abi import MemoryFault' turn all three green (3 passed). Not applied here: the two files are OH-285's and OH-161's. Lending them (editing those tickets' touches) was refused by the session's permission classifier, so it was not retried; the fix waits for those holders to finish or the owner to lend the files. Status set blocked with the test landed; whoever unblocks it claims the two files and does M3. Found on the way: OH-357 (a riscv32 test inherits the last test's doorbell ring; pre-existing, fails without this change too).

**Note 2026-12-03:** Critic (opus) review: the first test set held only two of the four excepts (riscv32's word read and cortexm0's pair read passed half-narrowed). Added test_a_fault_on_the_host_in_a_second_read_is_not_the_end_either; in a throwaway copy, leaving any one of the four as 'except Exception' now fails at least one test, and narrowing all four gives 4 passed. M2 now: --runxfail 3 failed, plain 1 passed 3 xfailed. Docstrings say HostFault is held defensively (no read_block raises it today); body no longer offers AbiError.

**Note 2026-12-03:** Landing came back: the claim check refused docs/tickets/OH-357-*.md changed while holding OH-303 (a ticket file is owned only by its own ticket). Split as the repo's precedent does: a 'file OH-357' commit checked and pushed under OH_TICKET=OH-357, then this ticket's test commit on top.

**Note 2026-12-21:** Reopened by MOI's blocked sweep: it waits on a step MOI can take itself: Commit docs/tickets/OH-357-* as its own 'file OH-357' commit, check and push it with OH_TICKET=OH-357, then commit OH-303's test change on top and push it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Milestones for this run (tools/tickets.py has no milestone command). core/cortexm0/disasm.py is free since OH-285 landed; core/riscv32/disasm.py is still OH-161's through core/riscv32/**, so the fix comes in two halves. [ ] R1: the host-fault tests name one core each, so each half can be held on its own; with today's disassemblers all of them fail under --runxfail. [ ] R2: with core/cortexm0/disasm.py narrowed to MemoryFault, the three Cortex-M tests pass with no xfail, and widening either of its two excepts again fails one of them. [ ] R3: tests/cortexm0, tests/webui and tools/checkall.py show no failure the base does not. [ ] R4: R1 to R3 are on master. [ ] R5: the RISC-V half is in this ticket as a patch that applies to master and turns its three tests green in a clone; it lands once OH-161 gives the file up.
