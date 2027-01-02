---
id: OH-681
title: A board's run crosses into its core once a tick, not once an instruction
status: blocked
priority: P1
owner: worker/oh-681
created: '2026-12-26'
touches:
- tests/webui/test_board_session_run.py
- tests/webui/test_board_session_fault.py
- tests/avr/test_host_fault.py
---

Found by OH-680's timing. Running an Uno from the page, the slowest stage is "step the core", the stretch of `BoardSession.run` in webui/api.py that steps the core 200,000 times a tick. On the built site it was 4.91 s of 6.31 s recorded, median 113 ms a tick and p95 269 ms, of a tick whose median was 116 ms. On the local server it was 3.20 s, median 119 ms and p95 182 ms. The machine was busy with other work, so the times are long; the shares are what to read.

Most of that is not the core. `run` calls `self.cpu.step()` once for each instruction, and each is a Python method and a ctypes call into the library. On the same loaded Uno, 200,000 steps took a median of 76.6 ms that way and 8.6 ms from a loop in C over the same `avr_step`, 15 turns each, in processor time and not wall time. So about nine tenths of the stage is Python going back and forth. That was measured on Linux with CPython; the built site runs the same loop in Pyodide, where the split was not measured.

The likely fix is one more function in each core's ABI: step up to N instructions, stop where `step` would have refused, and say how many retired and why it stopped. What it must keep:

- `run` stops at the first instruction refused, leaves the machine as `step` does, and reports the same status and sentence.
- An instruction that rang a refused doorbell retired, and counts (`error.retired`).
- A host fault is still told as `HostFault`, and how many had retired by then is still known.
- `self.retired` is the clock `inputs` is stamped with, so the count must be exact and the results the same to the bit.
- The cores built to WebAssembly export it too.

The files are webui/api.py, and abi.h, abi.cc and abi.py in core/avr, core/cortexm0 and core/riscv32. Other open tickets claim some of them, so none is claimed here. webui/emulator.py has the same loop for the 8086 (`Session.run`), and was not measured.

Done when a board's run crosses into its core once a tick and not once an instruction; a test runs the same images both ways, to a fault as well, and finds the same registers, memory and count; and a recording made with tools/record_latency.py before and after is written here.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** `tools/tickets.py owner` says OH-161 holds webui/api.py and core/riscv32/**, so neither is touched here. The AVR and Cortex-M cores gain the function first. The RISC-V half and `BoardSession.run` are written and tested on a branch, and wait for OH-161's files.

**Note 2026-12-26:** Recorded before and after with `tools/record_latency.py`, five seconds of the Uno's blink, three runs each way by turns, on a busy machine (load about 50 on 12 cores). "Before" is master at b739cbb4, "after" is that with both halves of this work. Times are medians a tick, in milliseconds; a tick is 200,000 instructions.

| where | run | "step the core" before | after | board tick before | after | ticks before | after |
|---|---|---|---|---|---|---|---|
| local server | 1 | 173 | 30 | 263 | 121 | 16 | 43 |
| local server | 2 | 281 | 51 | 393 | 144 | 14 | 36 |
| local server | 3 | 236 | 48 | 351 | 146 | 14 | 34 |
| built site | 1 | 280 | 13 | 288 | 25 | 15 | 161 |
| built site | 2 | 438 | 32 | 451 | 61 | 12 | 80 |
| built site | 3 | 301 | 25 | 312 | 57 | 15 | 88 |

`BoardSession.run` alone, native, in processor time and so less at the mercy of the load: 356 to 387 ns an instruction before, 24 to 36 ns after, on the Uno, the RP2040 and the ESP32-C3. In the built site 100,000 instructions took a median of 104 to 218 ms before and 9 to 28 ms after on the same three boards, run from the images in tests/ through /api/board/load and /api/board/run (record_latency.py itself could only do the Uno: its sketch does not build for the other two here), and `/api/board/state` afterwards was the same text both ways. On the local server the biggest stage of a tick is now "read the reply", which this did not touch.

**Note 2026-12-26:** Worked as a duel. The moi-duel skill is not installed here, so Codex took its half through `codex exec -s read-only`, once on the design and once on the diff, and an opus critic and an opus architect reviewed beside it. On the design both asked for changes, which are in: the count is written through a volatile pointer after every step, so a host fault leaves it readable, and the RISC-V half and `BoardSession.run` had to pass before the first half landed. On the diff Codex found two comments that were wrong for a doorbell on the last instruction, which are corrected. The architect found that `step` had become 28% slower by sharing its call into the core with `run`, which would have slowed every board down until `BoardSession.run` lands; `step` makes its own call again and costs what it did on master. Two of Codex's points were not taken. A KeyboardInterrupt out of a doorbell's service does lose the run's count, but it did before this too, since `run` added to `self.retired` after its loop. And the test that reads the count from another thread while the core runs could in principle never get a turn; it tries six times, doubling the run each time, and it is what fails when the count is stored only at the end.

Not proved here: a real access violation in an optimized Windows build. The tests raise the `OSError` ctypes would. ruff is not installed on this machine, so it was not run.

## Milestones

- [x] The AVR core runs up to N instructions in one call, and tests/avr/test_run.py finds the same registers, memory, count and refusal as one step at a time, to a fault as well.
- [x] The Cortex-M core does the same, in tests/cortexm0/test_run.py.
- [x] A host fault part-way through a run is told as `HostFault` with the exact count retired, on both cores.
- [ ] The RISC-V core does the same, and a doorbell rung in a run is answered as `step` answers it, a refused one counting as retired.
- [ ] `BoardSession.run` crosses into the core once a tick, shown by a test that counts the calls.
- [x] The WebAssembly cores export the new function, and the built site runs a board through it.
- [x] A recording by tools/record_latency.py before and after is in this ticket.

## What is left: the patch

The AVR and Cortex-M halves are on master, where nothing calls them yet. The patch below adds the RISC-V half and makes `BoardSession.run` use all three, which is what makes a board faster; milestones 4 and 5 pass on it. It waits only for OH-161, which holds webui/api.py and core/riscv32/**. The same change is commits 1cc2c669 and f5398b69, on the local branch `oh-681-owner` in this repository on the owner's machine. The built site of milestone 6 and the "after" recordings are of that branch.

To land it, once OH-161 is done or gives those files up: claim core/riscv32/abi.h, core/riscv32/abi.cc, core/riscv32/abi.py, webui/api.py, tests/riscv32/test_run.py, tests/riscv32/test_mmio.py, tests/avr/test_host_fault.py, tests/webui/test_board_session_run.py and tests/webui/test_board_session_fault.py with one `tickets set --touch`; save the block and `git apply --3way` it; if something else has taken RISC-V ABI 9 meanwhile, take the next number, in abi.h, abi.py and the test that pins it; build the cores with `python tools/build_core.py`; and run tests/riscv32, tests/avr, tests/cortexm0 and tests/webui. The branches waiting to change webui/api.py for OH-437 and OH-471 conflict with master in one place already, and in the same place with this.

Afterwards the times at the head of webui/static/clock.js, "76.2 ms" for 200,000 steps among them, describe the old loop. OH-536 holds that file, so they are not changed here.

```diff
diff --git a/core/riscv32/abi.cc b/core/riscv32/abi.cc
index 549760fb..bf6f7888 100644
--- a/core/riscv32/abi.cc
+++ b/core/riscv32/abi.cc
@@ -284,6 +284,24 @@ int riscv32_step(Riscv32Cpu* cpu) {
     return static_cast<int>(result);
 }
 
+int riscv32_run(Riscv32Cpu* cpu, uint32_t limit, volatile uint32_t* retired) {
+    // The count is kept here and only stored through `retired`, which is
+    // volatile so that the store of every step is really made.
+    uint32_t taken = 0;
+    *retired = taken;
+    while (taken < limit) {
+        const int result = riscv32_step(cpu);
+        if (result != 0 && result != RISCV32_RANG) {
+            return result;
+        }
+        *retired = ++taken;
+        if (result == RISCV32_RANG) {
+            return result;
+        }
+    }
+    return 0;
+}
+
 uint32_t riscv32_step_entry(const Riscv32Cpu* cpu) {
     return cpu == nullptr ? 0u : as_handle(cpu)->step_pc;
 }
diff --git a/core/riscv32/abi.h b/core/riscv32/abi.h
index 05c4b480..cb1e3dd1 100644
--- a/core/riscv32/abi.h
+++ b/core/riscv32/abi.h
@@ -45,7 +45,8 @@ extern "C" {
 //: `RISCV32_RANG`; and, before it shipped, `riscv32_fault_reason`,
 //: `riscv32_peek_word`, `riscv32_is_doorbell` and `riscv32_is_fifo`.
 //: Bumped to 8 at OH-210, which added `riscv32_map_mirror`.
-#define RISCV32_ABI_VERSION 8
+//: Bumped to 9 at OH-681, which added `riscv32_run`.
+#define RISCV32_ABI_VERSION 9
 
 /// x0 through x31, then PC.
 ///
@@ -261,6 +262,21 @@ RISCV32_API int riscv32_step(Riscv32Cpu* cpu);
 /// The `riscv32_step` result for a retired instruction that rang a doorbell.
 #define RISCV32_RANG 4
 
+/// Step up to `limit` times, stopping at the first riscv32_step that does not
+/// return 0, and return what the last one returned, or 0 if `limit` is 0
+/// (OH-681).
+///
+/// `*retired` is how many retired: every step that returned 0, and the one
+/// that returned `RISCV32_RANG`, which stops the run because the caller has a
+/// doorbell to answer before the next step. It is zeroed first and written
+/// after every step rather than once at the end, so if the core faults on the
+/// host and this never returns, it still says how many had finished.
+///
+/// A loop over riscv32_step and nothing more, so a run and as many steps leave
+/// the same machine: what it saves is the caller's crossing into the core.
+RISCV32_API int riscv32_run(Riscv32Cpu* cpu, uint32_t limit,
+                            volatile uint32_t* retired);
+
 /// The PC the most recent riscv32_step began at; zero before the first.
 ///
 /// For when the core faults on the host part-way through an instruction
diff --git a/core/riscv32/abi.py b/core/riscv32/abi.py
index 57fffc18..0f0484d3 100644
--- a/core/riscv32/abi.py
+++ b/core/riscv32/abi.py
@@ -38,7 +38,7 @@ except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match RISCV32_ABI_VERSION in abi.h.
-ABI_VERSION = 8
+ABI_VERSION = 9
 
 #: `riscv32::WriteOp`, by the name a board description uses.
 #:
@@ -174,8 +174,9 @@ class HostFault(AbiError):
     A divide error or an access violation in the C++, which is a bug in the
     core and never in the firmware. On Windows ctypes catches the structured
     exception around the foreign call and raises `OSError`; `Cpu.step` raises
-    this from it, so a run loop that stops on `AbiError` -- `webui/api.py`'s
-    does -- stops here too instead of losing the request. The machine is left
+    this from it and `Cpu.run` returns it, so a caller that stops on
+    `AbiError` -- `webui/api.py` does -- stops here too instead of losing the
+    request. The machine is left
     part-way through an instruction, PC included, and should be loaded again
     rather than stepped (OH-225, after OH-223).
 
@@ -395,6 +396,10 @@ _SIGNATURES = {
     "riscv32_is_mapped": ([ctypes.c_void_p, ctypes.c_uint32], ctypes.c_int),
     "riscv32_clear_mmio": ([ctypes.c_void_p], None),
     "riscv32_step": ([ctypes.c_void_p], ctypes.c_int),
+    "riscv32_run": (
+        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)],
+        ctypes.c_int,
+    ),
     "riscv32_step_entry": ([ctypes.c_void_p], ctypes.c_uint32),
     "riscv32_fault_address": ([ctypes.c_void_p], ctypes.c_uint32),
     "riscv32_fault_was_fetch": ([ctypes.c_void_p], ctypes.c_int),
@@ -1016,8 +1021,48 @@ class Cpu:
             result = self._lib.riscv32_step(self._handle)
         except OSError as fault:
             raise self._host_fault(fault) from fault
-        if result == OK:
-            return
+        if result != OK:
+            self._settle(result)
+
+    def run(self, limit: int) -> tuple[int, AbiError | None]:
+        """Up to `limit` instructions, stopping at the first `step` would have
+        raised for: how many retired, and that error, or None.
+
+        The error is returned rather than raised because the count goes with
+        it: a caller keeping a clock needs both, a host fault's included. An
+        instruction whose doorbell was refused retired, and is counted.
+
+        One call into the core however many instructions, and one more after
+        each doorbell rung with some still to take: its service runs here,
+        before the next instruction. What it raises that is no `AbiError`, a
+        KeyboardInterrupt say, is raised.
+
+        Nothing else may use this Cpu until it returns: ctypes lets other
+        threads run during the call.
+        """
+        if not 0 <= limit < 1 << 32:
+            raise AbiError(f"{limit} steps is not a count one run can take")
+        total = 0
+        while total < limit:
+            taken = ctypes.c_uint32()
+            try:
+                if not self._handle:
+                    raise AbiError("this Cpu has been closed")
+                try:
+                    result = self._lib.riscv32_run(
+                        self._handle, limit - total, ctypes.byref(taken))
+                except OSError as fault:
+                    raise self._host_fault(fault) from fault
+                if result != OK:
+                    self._settle(result)
+            except AbiError as error:
+                return total + taken.value, error
+            total += taken.value
+        return total, None
+
+    def _settle(self, result: int) -> None:
+        """Answer the doorbell a `RANG` says was rung, or raise what any other
+        `result` but OK says."""
         if result == RANG:
             self._answer_ring()
             return
diff --git a/tests/avr/test_host_fault.py b/tests/avr/test_host_fault.py
index 6acae67d..1a9aeb5d 100644
--- a/tests/avr/test_host_fault.py
+++ b/tests/avr/test_host_fault.py
@@ -13,7 +13,9 @@
 #
 # The fault is faked, and only the fault: `avr_step` is wrapped, the real core
 # runs every instruction -- which is what records where the step began -- and
-# at one word the wrapper then raises the `OSError` ctypes would.
+# at one word the wrapper then raises the `OSError` ctypes would. A board's run
+# crosses into the core once and not once a step (OH-681), so the last test
+# wraps `avr_run` the same way.
 
 import pathlib
 
@@ -163,9 +165,15 @@ def test_a_board_run_whose_core_faults_on_the_host_stops_and_answers(
     run does not carry on from where the core left it."""
     api = pytest.importorskip("webui.api")
     with api.load_firmware("Arduino Uno", BLINK.read_bytes(), base=0) as session:
-        calls = []
-        fault_on(abi.load(), monkeypatch,
-                 lambda at: calls.append(at) or len(calls) == 1000, READING)
+        lib = abi.load()
+        run, step = lib.avr_run, lib.avr_step
+
+        def faults(handle, limit, retired):
+            assert run(handle, 999, retired) == abi.OK
+            step(handle)
+            raise OSError(READING)
+
+        monkeypatch.setattr(lib, "avr_run", faults)
         first = session.run(5000)
         assert (first.steps, first.status) == (999, "faulted")
         assert first.detail.startswith("avr: the core faulted"), first.detail
diff --git a/tests/riscv32/test_mmio.py b/tests/riscv32/test_mmio.py
index 389cc638..3ba9576c 100644
--- a/tests/riscv32/test_mmio.py
+++ b/tests/riscv32/test_mmio.py
@@ -1798,16 +1798,16 @@ def test_a_fifo_mapped_over_a_stream_takes_its_writes(fifo):
 
 
 def test_the_binding_refuses_a_library_of_another_abi_version(monkeypatch):
-    """8 is the mirror; 7 was the ring and the FIFO. A binding that expected 7
-    against this library, or 8 against an older one, would call a symbol that
-    is not there or miss one that is."""
-    assert abi.ABI_VERSION == 8
-    assert abi.load().riscv32_abi_version() == 8
+    """9 is the run; 8 was the mirror. A binding that expected 8 against this
+    library, or 9 against an older one, would call a symbol that is not there
+    or miss one that is."""
+    assert abi.ABI_VERSION == 9
+    assert abi.load().riscv32_abi_version() == 9
     monkeypatch.setattr(abi, "_library", None)
-    monkeypatch.setattr(abi, "ABI_VERSION", 7)
+    monkeypatch.setattr(abi, "ABI_VERSION", 8)
     with pytest.raises(abi.AbiError) as caught:
         abi.load(build_if_missing=False)
-    assert "8" in str(caught.value) and "7" in str(caught.value), str(caught.value)
+    assert "9" in str(caught.value) and "8" in str(caught.value), str(caught.value)
 
 
 # --- the fix round after the independent review of 1886d19 ---------------------
diff --git a/tests/riscv32/test_run.py b/tests/riscv32/test_run.py
new file mode 100644
index 00000000..26ef6b00
--- /dev/null
+++ b/tests/riscv32/test_run.py
@@ -0,0 +1,407 @@
+# OpenHardware — many RISC-V steps in one call leave what as many calls leave.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# OH-681, as tests/avr/test_run.py has it for the AVR: `Cpu.run` takes a whole
+# budget in one call into the core, and has to leave the same machine, count
+# and refusal as `Cpu.step` called as often. So every machine below is built
+# twice or more, stepped once and run in chunks, and compared.
+#
+# What this core has that the others do not is a doorbell: an instruction that
+# rings one retired, and Python answers it before the next. A run comes back
+# for that and goes on, so the last section is about where a ring falls.
+
+import ctypes
+import pathlib
+import threading
+
+import pytest
+
+from core.riscv32 import abi
+from webui.boards import esp32c3, esp32c5, esp32c6
+
+from . import encode as e
+from .conftest import PC, RAM, RAM_SIZE, load
+
+HERE = pathlib.Path(__file__).parent
+
+#: Where nothing is mapped, and where the tests put their doorbell.
+NOWHERE, BELL, RING = 0x50000000, 0x60013004, 1 << 5
+#: How many times the test's service ran, and the x5 it saw last.
+RINGS, SEEN = RAM + 0x2000, RAM + 0x2004
+
+COUNT, NOP = e.addi("t0", "t0", 1), e.addi("x0", "x0", 0)
+#: Rings where a4 is BELL and a5 is RING, as `ringing` sets them.
+RINGS_IT = e.sw("a5", "a4", 0)
+#: One this core has not written, and an atomic, which an ESP32-C3 lacks.
+EBREAK, AMOADD_W = 0x00100073, 0x00B5262F
+
+PARTS = (esp32c3, esp32c5, esp32c6)
+
+READING = "exception: access violation reading 0x0000000000000010"
+
+
+# --- the machines -----------------------------------------------------------
+
+
+def blink(board, folder: str):
+    """An Espressif part at the start of its committed blink."""
+
+    def prepare(cpu) -> None:
+        board.install(cpu)
+        cpu.write_block(board.IROM, (HERE / folder / "blink.bin").read_bytes())
+        cpu.set_regs([0] * 32, pc=board.IROM)
+
+    prepare.__name__ = folder
+    return prepare
+
+
+def bare(cpu, *program: int, a4: int = 0, a5: int = 0) -> None:
+    """A machine that is all RAM, about to run `program`."""
+    cpu.set_extensions(abi.ESP32_C3)
+    cpu.add_region(RAM, RAM_SIZE)
+    load(cpu, list(program))
+    regs = [0] * 32
+    regs[14], regs[15] = a4, a5
+    cpu.set_regs(regs, pc=PC)
+
+
+def count_rings(cpu, address: int) -> None:
+    cpu.write_word(RINGS, cpu.read_word(RINGS) + 1)
+    cpu.write_word(SEEN, cpu.get_regs().as_list()[5])
+
+
+def ringing(*program: int, service=count_rings):
+    """`bare`, with a doorbell that `service` answers, if there is one."""
+
+    def prepare(cpu) -> None:
+        bare(cpu, *program, a4=BELL, a5=RING)
+        cpu.map_doorbell(BELL, value=0, ring_mask=RING, write_trigger=RING)
+        if service is not None:
+            cpu.on_ring(BELL, service)
+
+    return prepare
+
+
+#: Rings once every four instructions.
+rings_in_a_loop = ringing(COUNT, RINGS_IT, COUNT, e.jal("x0", -12))
+
+
+def led_is_driven(board):
+    return lambda cpu: cpu.read_word(board.GPIO + board.GPIO_ENABLE) != 0
+
+
+#: Each machine, how many steps, and what shows it did what it is here for.
+MACHINES = (
+    (blink(esp32c3, "c3blink"), 20_000, led_is_driven(esp32c3)),
+    (blink(esp32c5, "c5blink"), 20_000, led_is_driven(esp32c5)),
+    (blink(esp32c6, "c6blink"), 20_000, led_is_driven(esp32c6)),
+    (rings_in_a_loop, 4_000, lambda cpu: cpu.read_word(RINGS) == 1_000),
+)
+
+
+# --- both ways --------------------------------------------------------------
+
+
+def by_steps(cpu, limit: int):
+    """What `Cpu.run` answers, from `Cpu.step`."""
+    for taken in range(limit):
+        try:
+            cpu.step()
+        except abi.AbiError as error:
+            return taken + getattr(error, "retired", False), error
+    return limit, None
+
+
+def by_runs(cpu, limit: int, chunk: int):
+    total = 0
+    while total < limit:
+        size = min(chunk, limit - total)
+        taken, error = cpu.run(size)
+        total += taken
+        if error is not None:
+            return total, error
+        assert taken == size, "a run that stopped early said nothing"
+    return total, None
+
+
+def answer(result) -> tuple:
+    taken, error = result
+    return taken, type(error), str(error)
+
+
+def state(cpu) -> tuple:
+    """The registers, the memory, and what the mapped registers hold. Where
+    there is a system timer, its count says the machine aged as often."""
+    regs = cpu.get_regs()
+    held = [regs.as_list(), regs.pc,
+            cpu._lib.riscv32_step_entry(cpu._handle),
+            cpu._lib.riscv32_fault_address(cpu._handle)]
+    clock = esp32c3.SYSTIMER + esp32c3.SYSTIMER_UNIT0_OP
+    if cpu.is_mapped(clock):
+        cpu.write_word(clock, esp32c3.SYSTIMER_TIMER_UNIT0_UPDATE)
+    # Every part's addresses are asked for, and the unmapped ones skipped.
+    held += [cpu.read_word(at) for at in (
+        clock, esp32c3.SYSTIMER + esp32c3.SYSTIMER_UNIT0_VALUE_LO, BELL,
+        *(part.GPIO + reg for part in PARTS
+          for reg in (part.GPIO_OUT, part.GPIO_ENABLE))) if cpu.is_mapped(at)]
+    held += [cpu.read_block(at, size) for at, size in (
+        (RAM, RAM_SIZE), (esp32c3.DRAM, esp32c3.DRAM_SIZE),
+        (esp32c5.SRAM, esp32c5.SRAM_SIZE), (esp32c6.SRAM, esp32c6.SRAM_SIZE))
+        if cpu.in_range(at, size)]
+    return tuple(held)
+
+
+def machine(prepare):
+    cpu = abi.Cpu()
+    prepare(cpu)
+    return cpu
+
+
+def assert_the_same_both_ways(prepare, limit: int) -> tuple:
+    """Steps and runs of `prepare`'s machine agree; returns their answer."""
+    with machine(prepare) as cpu:
+        expected = answer(by_steps(cpu, limit))
+        left = state(cpu)
+    for chunk in (1, 7, limit):
+        with machine(prepare) as cpu:
+            assert answer(by_runs(cpu, limit, chunk)) == expected, (
+                prepare.__name__, chunk)
+            assert state(cpu) == left, (prepare.__name__, chunk)
+    return expected
+
+
+def test_a_run_leaves_the_machine_as_many_steps_leave_it():
+    for prepare, limit, happened in MACHINES:
+        taken, _, _ = assert_the_same_both_ways(prepare, limit)
+        assert taken == limit
+        with machine(prepare) as ran:
+            ran.run(limit)
+            assert happened(ran), prepare.__name__
+
+
+def test_a_run_stops_at_the_refusal_a_step_would_have_raised():
+    """On the first step, some way in, and on the last one asked for."""
+    for kind, refused in (
+            (abi.Unimplemented, EBREAK),
+            (abi.Illegal, AMOADD_W),
+            (abi.MemoryFault, e.sw("a5", "a4", 0))):
+        for before in (0, 1, 10):
+
+            def refuses(cpu):
+                bare(cpu, *[COUNT] * before, refused, a4=NOWHERE)
+
+            for limit in (before + 1, before + 50):
+                taken, found, _ = assert_the_same_both_ways(refuses, limit)
+                assert (taken, found) == (before, kind)
+            if before:
+                taken, found, _ = assert_the_same_both_ways(refuses, before)
+                assert (taken, found) == (before, type(None))
+
+
+def test_a_run_after_a_refusal_goes_on_as_steps_do():
+    def refuses(cpu):
+        bare(cpu, COUNT, e.sw("a5", "a4", 0), a4=NOWHERE)
+
+    with machine(refuses) as stepped, machine(refuses) as ran:
+        for _ in range(3):
+            assert answer(ran.run(5)) == answer(by_steps(stepped, 5))
+            assert state(ran) == state(stepped)
+
+
+def test_a_run_takes_a_count_from_none_to_what_32_bits_hold():
+    with machine(rings_in_a_loop) as cpu:
+        before = state(cpu)
+        assert cpu.run(0) == (0, None)
+        for limit in (-1, 1 << 32):
+            with pytest.raises(abi.AbiError, match="not a count"):
+                cpu.run(limit)
+        assert state(cpu) == before
+
+
+def test_the_core_zeroes_the_count_itself(cpu):
+    taken = ctypes.c_uint32(7)
+    assert cpu._lib.riscv32_run(
+        cpu._handle, 0, ctypes.byref(taken)) == abi.OK
+    assert taken.value == 0
+
+
+def test_a_closed_cpu_refuses_a_run_as_it_refuses_a_step():
+    cpu = abi.Cpu()
+    cpu.close()
+    with pytest.raises(abi.AbiError) as stepped:
+        cpu.step()
+    assert answer(cpu.run(5)) == (0, abi.AbiError, str(stepped.value))
+    assert cpu.run(0) == (0, None)
+
+
+# --- a fault on the host ----------------------------------------------------
+
+
+def faults_in_the_call(cpu, monkeypatch, nth: int, before: int) -> None:
+    """The `nth` call to `riscv32_run` from now takes `before` steps and
+    faults on the next. Faked as tests/webui/test_board_session_fault.py fakes
+    it: the real core runs every step, the fake raises what ctypes would."""
+    run, step, calls = cpu._lib.riscv32_run, cpu._lib.riscv32_step, []
+
+    def faults(handle, limit, retired):
+        calls.append(limit)
+        if len(calls) < nth:
+            return run(handle, limit, retired)
+        assert run(handle, before, retired) == abi.OK
+        step(handle)
+        raise OSError(READING)
+
+    monkeypatch.setattr(cpu._lib, "riscv32_run", faults)
+
+
+def test_a_host_fault_in_a_run_is_told_with_how_many_steps_came_before(
+        monkeypatch):
+    """The last test of this section is what says the count is there to be
+    read."""
+    with machine(lambda cpu: bare(cpu, COUNT, e.jal("x0", -4))) as cpu:
+        faults_in_the_call(cpu, monkeypatch, 1, 999)
+        taken, error = cpu.run(5000)
+        assert taken == 999
+        assert isinstance(error, abi.HostFault)
+        assert isinstance(error.__cause__, OSError)
+        assert error.at == PC + 4, "the 1,000th step is the 500th `jal`"
+
+
+def test_a_host_fault_after_a_ring_counts_the_steps_of_both_calls(monkeypatch):
+    """The loop rings on its second instruction and its sixth, so the second
+    call has three to take before the third call."""
+    with machine(rings_in_a_loop) as cpu:
+        faults_in_the_call(cpu, monkeypatch, 2, 3)
+        taken, error = cpu.run(5000)
+        assert (taken, type(error)) == (2 + 3, abi.HostFault)
+
+
+def test_the_count_is_written_as_the_run_goes():
+    """A fault on the host leaves the run without returning, so a count stored
+    at the end would never be. Read from here while another thread runs."""
+    with machine(lambda cpu: bare(cpu, e.jal("x0", 0))) as cpu:
+        limit = 4_000_000
+        for _ in range(6):
+            taken = ctypes.c_uint32()
+            runner = threading.Thread(target=cpu._lib.riscv32_run, args=(
+                cpu._handle, limit, ctypes.byref(taken)))
+            runner.start()
+            seen = 0
+            while runner.is_alive() and not 0 < seen < limit:
+                seen = taken.value
+            runner.join()
+            assert taken.value == limit
+            if 0 < seen < limit:
+                return
+            limit *= 2   # over before this thread had a turn
+    raise AssertionError("the count was only ever none or all of them")
+
+
+# --- a doorbell in a run ----------------------------------------------------
+
+
+def test_a_ring_is_answered_wherever_in_the_run_it_falls():
+    """First, in the middle, last, and twice running. The service runs before
+    the next instruction, or `SEEN` would hold a later x5, and it runs for a
+    ring on the last instruction asked for too."""
+    for program, rings, seen in (
+            ([RINGS_IT, COUNT, COUNT], 1, 0),
+            ([COUNT, RINGS_IT, COUNT], 1, 1),
+            ([COUNT, COUNT, RINGS_IT], 1, 2),
+            ([COUNT, RINGS_IT, RINGS_IT, COUNT], 2, 1)):
+        prepare = ringing(*program)
+        taken, found, _ = assert_the_same_both_ways(prepare, len(program))
+        assert (taken, found) == (len(program), type(None))
+        with machine(prepare) as cpu:
+            assert cpu.run(len(program)) == (len(program), None)
+            assert (cpu.read_word(RINGS), cpu.read_word(SEEN)) == (rings, seen)
+
+
+def test_a_run_crosses_once_and_once_more_for_each_ring(monkeypatch):
+    """And asks each time for what is left, never for a run of nothing."""
+    for program, asked in (
+            ([COUNT] * 4, [4]),
+            ([COUNT, RINGS_IT, COUNT, COUNT], [4, 2]),
+            ([COUNT, COUNT, COUNT, RINGS_IT], [4]),
+            ([RINGS_IT, COUNT, RINGS_IT, COUNT], [4, 3, 1])):
+        with machine(ringing(*program)) as cpu:
+            run, limits = cpu._lib.riscv32_run, []
+
+            def counted(handle, limit, retired):
+                limits.append(limit)
+                return run(handle, limit, retired)
+
+            with monkeypatch.context() as patch:
+                patch.setattr(cpu._lib, "riscv32_run", counted)
+                patch.setattr(cpu._lib, "riscv32_step", None)
+                assert cpu.run(4) == (4, None)
+            assert limits == asked
+
+
+def refuses_it(cpu, address: int) -> None:
+    raise abi.DeviceRefusal("the device is not that kind")
+
+
+def breaks(cpu, address: int) -> None:
+    raise KeyError("nobody wrote this")
+
+
+def test_a_refused_ring_ends_the_run_and_counts_as_retired():
+    for service, kind in ((None, abi.Refused), (refuses_it, abi.Refused),
+                          (breaks, abi.ServiceFault)):
+        for before in (0, 1, 10):
+            prepare = ringing(*[COUNT] * before, RINGS_IT, COUNT, COUNT,
+                              service=service)
+            for limit in (before + 1, before + 3):
+                taken, found, _ = assert_the_same_both_ways(prepare, limit)
+                assert (taken, found) == (before + 1, kind)
+
+
+def test_a_fault_after_a_ring_counts_both_parts():
+    prepare = ringing(COUNT, RINGS_IT, COUNT, COUNT, EBREAK)
+    taken, found, _ = assert_the_same_both_ways(prepare, 50)
+    assert (taken, found) == (4, abi.Unimplemented)
+
+
+def test_a_service_that_closes_the_cpu_ends_the_run():
+    def close(cpu, address: int) -> None:
+        cpu.close()
+
+    prepare = ringing(COUNT, RINGS_IT, COUNT, service=close)
+    with machine(prepare) as stepped, machine(prepare) as ran:
+        expected = answer(by_steps(stepped, 3))
+        assert expected[:2] == (2, abi.AbiError)
+        assert answer(ran.run(3)) == expected
+
+
+def test_an_interrupt_in_a_service_is_not_kept_as_the_answer():
+    def interrupted(cpu, address: int) -> None:
+        raise KeyboardInterrupt
+
+    with machine(ringing(RINGS_IT, service=interrupted)) as cpu:
+        with pytest.raises(KeyboardInterrupt):
+            cpu.run(1)
+
+
+def test_a_ring_that_no_instruction_finished_does_not_end_a_run():
+    """One left by a write from outside, and one by a push that rang and then
+    faulted: tests/riscv32/test_mmio.py has both for a step."""
+
+    def poked(cpu) -> None:
+        ringing(NOP, NOP, NOP, service=None)(cpu)
+        cpu.write_word(BELL, RING)
+
+    assert assert_the_same_both_ways(poked, 3)[:2] == (3, type(None))
+
+    def pushes(cpu) -> None:
+        bare(cpu, NOP, 0xB852)   # cm.push {ra, s0}, -16
+        cpu.set_extensions(abi.ESP32_C5)
+        cpu.map_doorbell(RAM + 0x204, value=0, ring_mask=RING)
+        cpu.map_fifo(RAM + 0x200, enable=BELL, enable_mask=1)
+        regs = [0] * 32
+        regs[2], regs[8] = RAM + 0x208, RING
+        cpu.set_regs(regs, pc=PC)
+
+    assert assert_the_same_both_ways(pushes, 5)[:2] == (1, abi.MemoryFault)
diff --git a/tests/webui/test_board_session_fault.py b/tests/webui/test_board_session_fault.py
index 9ac0fa35..bd944508 100644
--- a/tests/webui/test_board_session_fault.py
+++ b/tests/webui/test_board_session_fault.py
@@ -9,11 +9,11 @@ catches on the host, and this is the same for the two other board cores, and
 for the board session above all three.
 
 **The fault is faked, and only the fault**, as OH-223's tests fake it: for the
-length of a test the core's step is wrapped, the real core runs every step --
-which is what records where the step began -- and on one step the wrapper then
-raises the `OSError` ctypes would. Everything above the foreign call is the
-real code: `Cpu.step`, `BoardSession`, the route table, and a server on a
-loopback socket.
+length of a test the core's step and its run are wrapped, the real core runs
+every step -- which is what records where the step began -- and on one step the
+wrapper then raises the `OSError` ctypes would. Everything above the foreign
+call is the real code: `Cpu.step` and `Cpu.run`, `BoardSession`, the route
+table, and a server on a loopback socket.
 
 On Linux the same fault is a signal, which ctypes does not catch, and the
 process ends; OH-223's note records why nothing is done about that here.
@@ -384,12 +384,34 @@ def library(core):
         pytest.skip(f"{core.__name__} unavailable: {exc}")
 
 
-def fault_on_call(core, step: str, monkeypatch, nth: int,
+def fault_on_call(core, step_name: str, monkeypatch, nth: int,
                   text: str = READING) -> None:
-    """Make the core's `nth` step from now fault on the host, wherever it is."""
-    calls = []
-    fault_on(library(core), step, lambda handle: None, monkeypatch,
-             lambda at: calls.append(at) or len(calls) == nth, text)
+    """Make the core's `nth` step from now fault on the host, wherever it is
+    and whether a step or a run takes it."""
+    lib = library(core)
+    run_name = f"{name_of(step_name)}_run"
+    real_step, real_run = getattr(lib, step_name), getattr(lib, run_name)
+    left = nth
+
+    def step(handle):
+        nonlocal left
+        left -= 1
+        status = real_step(handle)
+        if left == 0:
+            raise OSError(text)
+        return status
+
+    def run(handle, limit, retired):
+        nonlocal left
+        before = min(limit, left - 1) if left > 0 else limit
+        status = real_run(handle, before, retired)
+        left -= retired._obj.value
+        if status == core.OK and before < limit:
+            step(handle)
+        return status
+
+    monkeypatch.setattr(lib, step_name, step)
+    monkeypatch.setattr(lib, run_name, run)
 
 
 def name_of(step: str) -> str:
diff --git a/tests/webui/test_board_session_run.py b/tests/webui/test_board_session_run.py
new file mode 100644
index 00000000..2d3b3e2b
--- /dev/null
+++ b/tests/webui/test_board_session_run.py
@@ -0,0 +1,99 @@
+# OpenHardware - a board's run crosses into its core once, not once a step.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+"""`BoardSession.run` hands its core the whole budget (OH-681).
+
+It called `Cpu.step` once an instruction, and the crossing cost many times
+what the instruction did. That a run leaves the machine as the steps leave it
+is each core's to show, in `tests/{avr,cortexm0,riscv32}/test_run.py`; here it
+is how often the session crosses, and that its clock is the same.
+"""
+
+from __future__ import annotations
+
+import pathlib
+
+import pytest
+
+from core.avr import abi as avr
+from core.cortexm0 import abi as cortexm0
+from core.riscv32 import abi as riscv32
+from webui import api
+from webui.boards import esp32c3
+
+TESTS = pathlib.Path(__file__).resolve().parents[1]
+
+#: One board on each core: its blink, where that loads, the core's binding.
+BOARDS = (
+    ("Arduino Uno", "avr/blink/blink.bin", 0, avr),
+    ("XIAO-RP2040-DIP", "cortexm0/blink/blink.bin", 0x10000100, cortexm0),
+    ("XIAO-ESP32-C3-DIP", "riscv32/c3blink/blink.bin", esp32c3.IROM, riscv32),
+)
+
+
+def loaded(board: str, image: str, base: int) -> api.BoardSession:
+    return api.load_firmware(board, (TESTS / image).read_bytes(), base=base)
+
+
+@pytest.fixture
+def crossings(monkeypatch) -> list[tuple]:
+    """Every call into a core's step or run from now, with a run's limit."""
+    made: list[tuple] = []
+
+    def counted(name, real):
+        def call(handle, *rest):
+            made.append((name, *rest[:1]))
+            return real(handle, *rest)
+        return call
+
+    for *_, core in BOARDS:
+        try:
+            lib = core.load()
+        except core.AbiError as exc:
+            pytest.skip(f"{core.__name__} unavailable: {exc}")
+        prefix = core.__name__.split(".")[1]
+        for what in ("step", "run"):
+            name = f"{prefix}_{what}"
+            monkeypatch.setattr(lib, name, counted(what, getattr(lib, name)))
+    return made
+
+
+def test_a_run_crosses_into_the_core_once(crossings):
+    """Whatever the budget. None of the three images rings a doorbell, which
+    a run on the RISC-V core comes back for."""
+    for board, image, base, _ in BOARDS:
+        with loaded(board, image, base) as session:
+            crossings.clear()
+            for budget in (1, 20_000):
+                assert session.run(budget).steps == budget, board
+            assert crossings == [("run", 1), ("run", 20_000)], board
+
+
+def test_a_run_that_takes_nothing_does_not_cross(crossings):
+    """A budget the session refuses, and a session that has stopped."""
+    for board, image, base, core in BOARDS:
+        with loaded(board, image, base) as session:
+            crossings.clear()
+            for budget in (0, -1, api.MAX_RUN_STEPS + 1):
+                with pytest.raises(api.BoardRunError):
+                    session.run(budget)
+            session._stop(core.AbiError("stopped here"))
+            assert session.run(5) == api.RunResult(
+                0, "stopped", "stopped here"), board
+            assert crossings == [], board
+
+
+def test_a_run_and_as_many_steps_leave_the_same_session():
+    for board, image, base, core in BOARDS:
+        try:
+            core.load()
+        except core.AbiError as exc:
+            pytest.skip(f"{core.__name__} unavailable: {exc}")
+        with loaded(board, image, base) as ran, \
+                loaded(board, image, base) as stepped:
+            ran.run(3_000)
+            ran.run(7)
+            stepped.step(3_007)
+            assert ran.retired == stepped.retired == 3_007, board
+            assert ran.state() == stepped.state(), board
diff --git a/webui/api.py b/webui/api.py
index 892d1a3d..945b1386 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -541,7 +541,7 @@ REASONS = {
 
 
 class Core(typing.Protocol):
-    """What **this module** needs of a core, which is now two things.
+    """What **this module** needs of a core, which is now three things.
 
     It used to be twelve, and that list read like a description of "a core"
     when it was nothing of the sort: it was the shape two flat-address 32-bit
@@ -553,10 +553,15 @@ class Core(typing.Protocol):
     Everything that was architecture-shaped moved to `core/<core>/machine.py`,
     resolved per core the way `listing_view` resolves `core.<core>.disasm`.
     What is left here is what a *session* needs regardless of machine: run one
-    instruction, and give the native allocation back.
+    instruction, run up to so many in one call, and give the native allocation
+    back.
+
+    `run` answers how many retired, and the `AbiError` that stopped it short
+    or None, where `step` raises that error.
     """
 
     def step(self) -> None: ...
+    def run(self, limit: int) -> tuple[int, Exception | None]: ...
     def close(self) -> None: ...
 
 
@@ -1817,19 +1822,12 @@ class BoardSession:
         if self.status != "running":
             return RunResult(0, self.status, self.detail)
 
-        taken = 0
+        # One call for the whole budget: a crossing into the core costs many
+        # times what an instruction does (OH-681).
         with timing.span("step the core"):
-            for _ in range(budget):
-                try:
-                    self.cpu.step()
-                except self.runtime.abi.AbiError as error:
-                    self._stop(error)
-                    # As in `step`: the instruction that rang the refused
-                    # doorbell retired, so the run took it.
-                    if getattr(error, "retired", False):
-                        taken += 1
-                    break
-                taken += 1
+            taken, error = self.cpu.run(budget)
+        if error is not None:
+            self._stop(error)
         self.retired += taken
         return RunResult(taken, self.status, self.detail)
 
```

**Note 2026-12-26:** Blocked on OH-161, which holds webui/api.py and core/riscv32/**. The AVR and Cortex-M halves are on master as of 6ccaee85, and their files are given back. Once OH-161 is done or gives those files up, land the patch under 'What is left: the patch' as that section says, tick milestones 4 and 5, and set this ticket done. The same change is commit 1cc2c669 on the local branch oh-681-owner. Nothing else is left.

**Note 2026-12-26:** The patch was one test short, and is replaced above. tests/avr, tests/cortexm0, tests/riscv32 and tests/webui run whole over 1cc2c669 twice failed the same one test, tests/avr/test_host_fault.py's board run: it faked a host fault on `avr_step`, which a board no longer calls, so its fault never came. It now fakes it on `avr_run`, in f5398b69, and fails when `BoardSession.run` drops the core's error. Only that test changed; the code is as it was reviewed. On that same first run five tests of tests/webui/test_compiler_page.py errored on a machine with a load of 45; all 43 in that file passed when run again alone. The branch to land is now 1cc2c669 and f5398b69.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/api.py, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/api.py, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
