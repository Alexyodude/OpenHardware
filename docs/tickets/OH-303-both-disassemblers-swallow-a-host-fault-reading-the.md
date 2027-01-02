---
id: OH-303
title: Both disassemblers swallow a host fault reading the image and show it as the
  end of a region
status: blocked
priority: P2
owner: oh-303
created: '2026-12-03'
touches:
- tests/webui/test_disasm_host_fault.py
---

core/cortexm0/disasm.py (~1331, ~1335) and core/riscv32/disasm.py (~520, ~529) wrap cpu.read_block in except Exception: break, meaning a read off the end of a region. That also catches the OSError ctypes raises for a fault on the host inside the core's read, and the binding's HostFault, so a core that broke while being read shows a short listing and nothing else. OH-230 made BoardSession.state catch (OSError, HostFault) from listing_view and answer listing present:false with the fault, and stop the board as faulted; that path is reachable only once the disassemblers let those two through. Narrow each except to the core's MemoryFault (not AbiError, which is HostFault's parent too). Test: fault <core>_read_block from inside disassemble_range and expect GET /api/board/state to carry a 'listing' faults entry; tests/webui/test_board_state_fault.py (OH-230) has the fault_read helper.

**The Cortex-M half is fixed; the RISC-V half waits for OH-161**, which claims `core/riscv32/disasm.py` through `core/riscv32/**`. That half is written and tested, under "The patch" below. Once OH-161 gives the file up: claim it with `tickets set --touch`, apply the patch, and run `tests/webui/test_disasm_host_fault.py` and `tests/riscv32/test_disasm.py`.

## The patch

It narrows both RISC-V excepts and removes the three strict xfails.

```diff
diff --git a/core/riscv32/disasm.py b/core/riscv32/disasm.py
index acf75b04..d8a4a796 100644
--- a/core/riscv32/disasm.py
+++ b/core/riscv32/disasm.py
@@ -51,6 +51,7 @@ from __future__ import annotations
 
 import dataclasses
 
+from core.riscv32.abi import MemoryFault
 from core.riscv32.machine import REGISTER_NAMES
 
 #: What this module can render. Kept as a set so a test can assert the
@@ -510,14 +511,15 @@ def disassemble_range(cpu, address: int, count: int) -> list[Line]:
 
     Halfword by halfword rather than a block, so a listing that runs off the
     end of a region stops there instead of failing whole -- the pane wants what
-    it can show, not an exception.
+    it can show, not an exception. Only `MemoryFault` says that: a core that
+    faulted on the host while being read is the caller's to report.
     """
     lines: list[Line] = []
     at = address
     for _ in range(count):
         try:
             half = int.from_bytes(cpu.read_block(at, 2), "little")
-        except Exception:  # noqa: BLE001 - any fault means "nothing more to show"
+        except MemoryFault:  # nothing more to show
             break
         if (half & 3) != 3:
             text, _ = decode(half, at)
@@ -526,7 +528,7 @@ def disassemble_range(cpu, address: int, count: int) -> list[Line]:
             continue
         try:
             word = int.from_bytes(cpu.read_block(at, 4), "little")
-        except Exception:  # noqa: BLE001 - a word at the very end of a region
+        except MemoryFault:  # a word at the very end of a region
             break
         text, _ = decode(word, at)
         lines.append(Line(at, 4, word, text))
diff --git a/tests/webui/test_disasm_host_fault.py b/tests/webui/test_disasm_host_fault.py
index 33ff67e5..379bb680 100644
--- a/tests/webui/test_disasm_host_fault.py
+++ b/tests/webui/test_disasm_host_fault.py
@@ -18,11 +18,6 @@ listing with `present: false`, a `listing` entry in `faults`, and the board
 stopped as faulted. `test_a_listing_that_faults_says_so_where_the_listing_is`
 in `test_board_state_fault.py` reaches that path only by replacing
 `disassemble_range` whole; these reach it through the read.
-
-**One test per core**, because the fix came in two halves. The Cortex-M one is
-in; the RISC-V tests are `xfail(strict=True)` while `core/riscv32/disasm.py`
-is OH-161's to edit. Strict, so that half's fix fails here until it removes
-the marker.
 """
 
 from __future__ import annotations
@@ -43,12 +38,6 @@ __all__ = ["live_server"]
 #: A two-byte instruction on each core, and a four-byte one's low half.
 MOVS, C_LI, ADDI_LOW = 0x2001, 0x4505, 0x0513
 
-#: Until `core/riscv32/disasm.py` is this ticket's to edit.
-UNFIXED = pytest.mark.xfail(
-    strict=True,
-    reason="OH-303: the riscv32 disassembler still catches every exception "
-           "from read_block; core/riscv32/disasm.py is OH-161's")
-
 
 class Memory:
     """A core's `read_block` over `size` bytes of one repeated halfword, and
@@ -95,7 +84,6 @@ def test_a_host_fault_in_the_first_read_is_raised_on_cortexm0():
     raises_each_host_fault(m0_disasm, m0_abi, MOVS, 0)
 
 
-@UNFIXED
 def test_a_host_fault_in_the_first_read_is_raised_on_riscv32():
     raises_each_host_fault(rv_disasm, rv_abi, C_LI, 0)
 
@@ -105,7 +93,6 @@ def test_a_host_fault_in_the_second_read_is_raised_on_cortexm0():
     raises_each_host_fault(m0_disasm, m0_abi, MOVS, 2)
 
 
-@UNFIXED
 def test_a_host_fault_in_the_second_read_is_raised_on_riscv32():
     """`addi a0, x0, 1`: its low half is readable, its whole word is not."""
     raises_each_host_fault(rv_disasm, rv_abi, ADDI_LOW, 2)
@@ -141,7 +128,6 @@ def test_a_cortexm0_read_that_faults_is_the_listing_s_fault(
     state_answers_the_listing_s_fault(BOARDS[0], live_server, monkeypatch)
 
 
-@UNFIXED
 def test_a_riscv32_read_that_faults_is_the_listing_s_fault(
         live_server, monkeypatch):
     state_answers_the_listing_s_fault(BOARDS[1], live_server, monkeypatch)
```

## Notes

**Note 2026-12-03:** Milestones. M1: test_a_read_off_the_end_of_a_region_still_ends_the_listing passes on both cores against today's disassemblers (MemoryFault still ends the listing). M2: the two host-fault tests in tests/webui/test_disasm_host_fault.py fail under --runxfail against today's disassemblers (DID NOT RAISE OSError; board stays 'running' not 'faulted') and xfail strictly in plain pytest. M3 (blocked on OH-285 and OH-161): with core/cortexm0/disasm.py and core/riscv32/disasm.py claimed, each 'except Exception' around read_block narrowed to 'except MemoryFault' (HostFault subclasses AbiError, so AbiError would still swallow it), UNFIXED removed, all three tests pass. M4: pytest and tools/checkall.py pass with the change.

**Note 2026-12-03:** M1 ticked: 1 passed. M2 ticked: --runxfail gives 2 failed (DID NOT RAISE OSError; status 'running' != 'faulted'); plain run gives 1 passed, 2 xfailed. M3 verified only in a throwaway copy outside the repo: the four narrowed excepts plus 'from core.<core>.abi import MemoryFault' turn all three green (3 passed). Not applied here: the two files are OH-285's and OH-161's. Lending them (editing those tickets' touches) was refused by the session's permission classifier, so it was not retried; the fix waits for those holders to finish or the owner to lend the files. Status set blocked with the test landed; whoever unblocks it claims the two files and does M3. Found on the way: OH-357 (a riscv32 test inherits the last test's doorbell ring; pre-existing, fails without this change too).

**Note 2026-12-03:** Critic (opus) review: the first test set held only two of the four excepts (riscv32's word read and cortexm0's pair read passed half-narrowed). Added test_a_fault_on_the_host_in_a_second_read_is_not_the_end_either; in a throwaway copy, leaving any one of the four as 'except Exception' now fails at least one test, and narrowing all four gives 4 passed. M2 now: --runxfail 3 failed, plain 1 passed 3 xfailed. Docstrings say HostFault is held defensively (no read_block raises it today); body no longer offers AbiError.

**Note 2026-12-03:** Landing came back: the claim check refused docs/tickets/OH-357-*.md changed while holding OH-303 (a ticket file is owned only by its own ticket). Split as the repo's precedent does: a 'file OH-357' commit checked and pushed under OH_TICKET=OH-357, then this ticket's test commit on top.

**Note 2026-12-21:** Reopened by MOI's blocked sweep: it waits on a step MOI can take itself: Commit docs/tickets/OH-357-* as its own 'file OH-357' commit, check and push it with OH_TICKET=OH-357, then commit OH-303's test change on top and push it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Milestones for this run (tools/tickets.py has no milestone command). core/cortexm0/disasm.py is free since OH-285 landed; core/riscv32/disasm.py is still OH-161's through core/riscv32/**, so the fix comes in two halves. [ ] R1: the host-fault tests name one core each, so each half can be held on its own; with today's disassemblers all of them fail under --runxfail. [ ] R2: with core/cortexm0/disasm.py narrowed to MemoryFault, the three Cortex-M tests pass with no xfail, and widening either of its two excepts again fails one of them. [ ] R3: tests/cortexm0, tests/webui and tools/checkall.py show no failure the base does not. [ ] R4: R1 to R3 are on master. [ ] R5: the RISC-V half is in this ticket as a patch that applies to master and turns its three tests green in a clone; it lands once OH-161 gives the file up.

**Note 2026-12-25:** R1, R2 and R5 ticked. R1 and R2: with core/cortexm0/disasm.py as it was, its three host-fault tests fail; narrowed, they pass with no xfail; the three RISC-V ones fail under --runxfail and are strict xfails naming OH-161. R5: the patch above applies in a clone and gives 7 passed. With both halves in, changing any one of the four excepts to Exception, or to something that misses MemoryFault, fails at least one test (8 mutations). An opus code review approved both halves; its points taken: the RISC-V word read cut off by a region's end is now tested, the helpers are smaller, and a docstring in test_board_state_fault.py that this fix made false is corrected. Its remaining point is in webui/api.py, which is OH-161's: listing_view's docstring still says riscv32 has no disasm module.

**Note 2026-12-25:** R3 ticked. The whole suite in five parts, tests/cortexm0 and tests/webui among them, has no failure (its only xfails are this ticket's three and three that master already had), and so do the rows of tools/checkall.py that can run here; check_layering, check_board_contract and check_part_schemas were SKIPPED for want of a PICSimLab source, which this change does not touch. A second review approved the test edits made after the first; its wording points are in, and the patch above was made again over them and tested (21 passed, 5 skipped with tests/riscv32/test_disasm.py).

**Note 2026-12-25:** R4 ticked: the Cortex-M half is on master as of b09a7102. Blocked on OH-161, which holds core/riscv32/disasm.py through core/riscv32/**. Once OH-161 is done or gives that file up: claim core/riscv32/disasm.py, apply the patch under 'The patch' (it also takes the three xfail markers off tests/webui/test_disasm_host_fault.py), run that file and tests/riscv32/test_disasm.py, land, and set this ticket done. Nothing else is left.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming core/riscv32/disasm.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
