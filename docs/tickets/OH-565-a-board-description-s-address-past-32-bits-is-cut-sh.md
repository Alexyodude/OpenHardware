---
id: OH-565
title: A board description's address past 32 bits is cut short, so a region or a register
  lands where nobody put it
status: blocked
priority: P2
owner: worker/oh-565
created: '2026-12-25'
touches:
- core/arguments.py
---

Found by OH-562, which made the Cortex-M binding refuse an address its `uint32_t` cannot hold wherever memory is read, written or asked about, and holds the same fix for the RISC-V one as a patch. The calls that describe a board still hand ctypes whatever they are given, and it keeps the low 32 bits without a word. On both bindings, `add_region(0x120000000, 0x1000)` makes a region at `0x20000000`, `map_register(0x140000000, 1)` maps `0x40000000`, and `write_word(0x20000000, 0x100000007)` writes 7.

No way was found for a page to reach these: the callers are the constants in `webui/boards/` and the tests. So the likely cost is a mistyped constant that describes a different board and says nothing, not a wrong answer today.

In `core/cortexm0/abi.py` the calls are `add_region`, every `map_*` and the value half of the write calls, though `map_input` already checks its masks. In `core/riscv32/abi.py` they are the same less what that file checks by now: all of `map_doorbell` and `map_fifo`, the masks of `map_input`, the value of `map_register` and `map_sampler`, and the rate of `map_snapshot_counter`. Its `_fits_32` raises naming the number, so it is the model for the rest. `set_regs` is not one of them: it keeps the low 32 bits with a mask of its own, on purpose. `core/avr/abi.py` was not looked at for this. `_in_32_bits`, which OH-562 adds, is the check to use; one place that checks every `c_uint32` argument, an `argtypes` class with a `from_param` for instance, may be less code than one check in each call.

It claims nothing yet: `core/cortexm0/abi.py` is OH-562's while that is open, and `core/riscv32/abi.py` is OH-161's.

Done when a test over both bindings shows each of those calls refusing an address or a value outside 0 to `0xffffffff`, and each board still builds.

**Note 2026-12-25:** Skipped from a batch of small tickets on 2026-12-25: the fix has to go in core/riscv32/abi.py, which OH-161 (in progress) claims, and Done when asks for both bindings. core/cortexm0/abi.py is unclaimed now, so the whole ticket can go once OH-161 gives the RISC-V file back.

**Note 2026-12-25:** OH-324 (in progress) has since claimed core/cortexm0/abi.py, which an earlier note here calls unclaimed. Check both OH-161 and OH-324 before taking this.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] M1 A new test file, tests/webui/test_wide_board_descriptions.py, gives every `add_region`, `map_*` and write call of both bindings each of its 32-bit arguments past 32 bits and below zero, one at a time, and is red on master.
- [x] M2 In a clone with the fix, that file passes on both bindings, and no refused call leaves a region or a register behind.
- [x] M3 In that clone every board in `webui/boards/` still builds: tests/cortexm0, tests/riscv32, tests/webui and tests/rules fail nothing that master does not.
- [x] M4 The patch in this ticket applies to origin/master over OH-562's RISC-V patch, and tests/webui/test_wide_addresses.py passes with both.
- [x] M5 The test file is on origin/master, with a strict xfail on each half whose binding another ticket holds, and so is core/arguments.py, the check both halves call, with a test of its own bounds and its place in the browser site's bundle.
- [ ] M6 The fix is on origin/master in both bindings.

## The patches

`core/arguments.py`, the check, is on master with its own test. What is left is one call of it in each binding, and each patch takes its own xfail marker off. Both were tested on master in a clone, together and each without the other. They do not depend on each other; the RISC-V one goes over the patch in OH-562, because without that one a read past 32 bits would raise a plain `AbiError` where `webui/api.py` catches `MemoryFault`, and `is_mapped` and `in_range` would raise instead of answering no.

For each: claim the binding, `core/arguments.py` and `tests/webui/test_wide_board_descriptions.py` with one `tickets set --touch`, save the block and `git apply` it, then run `tests/webui/test_wide_board_descriptions.py`, `tests/webui/test_wide_addresses.py`, `tests/webui`, and `tests/cortexm0` or `tests/riscv32`. The second of the two to land also takes out `held` and the last paragraph of the test file's docstring, which nothing needs by then.

The Cortex-M half, once OH-324 is done or gives `core/cortexm0/abi.py` up. OH-324's branch adds `map_counter_tasks`: `test_every_describing_call_and_every_argument_of_it_is_listed` then fails until it is in the test's `CORTEXM0` table with good arguments, which is what it is for.

```diff
diff --git a/core/cortexm0/abi.py b/core/cortexm0/abi.py
index 3c4ab1a3..d6f2bc5a 100644
--- a/core/cortexm0/abi.py
+++ b/core/cortexm0/abi.py
@@ -30,9 +30,11 @@ import pathlib
 import sys
 
 try:
+    from core.arguments import refuse_cut_arguments
     from tools.build_core import BuildError, ensure_built, library_path
 except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
+    from core.arguments import refuse_cut_arguments
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match CORTEXM0_ABI_VERSION in abi.h.
@@ -375,6 +377,7 @@ def load(build_if_missing: bool = True) -> ctypes.CDLL:
             ) from exc
         function.argtypes = argtypes
         function.restype = restype
+    refuse_cut_arguments(library, _SIGNATURES, AbiError)
 
     # Declaring argtypes is not enough on its own: a struct that gained a field
     # on one side still loads, and every read after it is off by four bytes.
diff --git a/tests/webui/test_wide_board_descriptions.py b/tests/webui/test_wide_board_descriptions.py
index 2579a258..f6af88d6 100644
--- a/tests/webui/test_wide_board_descriptions.py
+++ b/tests/webui/test_wide_board_descriptions.py
@@ -167,7 +167,6 @@ def test_the_check_refuses_the_first_number_too_wide_at_either_end():
         assert passed == [0, top]
 
 
-@held("cortexm0", "OH-324")
 def test_the_cortexm0_binding_refuses_a_board_described_past_32_bits():
     refuses_every_number_ctypes_would_cut(cortexm0, CORTEXM0)
 
```

The RISC-V half, once OH-161 is done or gives `core/riscv32/abi.py` up, after OH-562's patch.

```diff
diff --git a/core/riscv32/abi.py b/core/riscv32/abi.py
index 43a24068..8bc8407b 100644
--- a/core/riscv32/abi.py
+++ b/core/riscv32/abi.py
@@ -32,9 +32,11 @@ import sys
 from collections.abc import Callable, Mapping
 
 try:
+    from core.arguments import refuse_cut_arguments
     from tools.build_core import BuildError, ensure_built, library_path
 except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
+    from core.arguments import refuse_cut_arguments
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match RISCV32_ABI_VERSION in abi.h.
@@ -438,6 +440,7 @@ def load(build_if_missing: bool = True) -> ctypes.CDLL:
             ) from exc
         function.argtypes = argtypes
         function.restype = restype
+    refuse_cut_arguments(library, _SIGNATURES, AbiError)
 
     # Declaring argtypes is not enough on its own: a struct that gained a field
     # on one side still loads, and every read after it is off by four bytes.
diff --git a/tests/webui/test_wide_board_descriptions.py b/tests/webui/test_wide_board_descriptions.py
index f6af88d6..2208f1ad 100644
--- a/tests/webui/test_wide_board_descriptions.py
+++ b/tests/webui/test_wide_board_descriptions.py
@@ -171,6 +171,5 @@ def test_the_cortexm0_binding_refuses_a_board_described_past_32_bits():
     refuses_every_number_ctypes_would_cut(cortexm0, CORTEXM0)
 
 
-@held("riscv32", "OH-161")
 def test_the_riscv32_binding_refuses_a_board_described_past_32_bits():
     refuses_every_number_ctypes_would_cut(riscv32, RISCV32)
```

**Note 2026-12-25:** What the checks showed. On master each describing call takes every 32-bit argument past 32 bits, except those the ticket lists as checked. With both patches tests/cortexm0, tests/riscv32, tests/webui and tests/rules fail nothing, as on master, and all 27 catalogue boards on these two cores install. A from_param class, which this ticket suggested, does not work: ctypes raises ArgumentError in place of the binding's own error. So the check wraps the library's functions; it costs under 1 us for each memory call from Python, and step has no such argument and is not wrapped. core/avr/abi.py needs nothing: a spy on its library, given every integer of every call past 8, 16 and 32 bits and below zero, saw no number reach ctypes that ctypes would cut.

**Note 2026-12-25:** Waits for OH-324 to give core/cortexm0/abi.py up and for OH-161 to give core/riscv32/abi.py up; either half can go when its file is free, the RISC-V one after the patch in OH-562. core/arguments.py, its test and the site bundle's change are on master. Both patches are above, and on the local branch oh-565-owner, commit e8e4a246, with OH-562's between them. Files to claim: the binding, core/arguments.py and tests/webui/test_wide_board_descriptions.py, which this ticket does not hold while it waits, so that OH-324 can add map_counter_tasks to its table.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-562 to be done, OH-161 to stop claiming core/riscv32/abi.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
