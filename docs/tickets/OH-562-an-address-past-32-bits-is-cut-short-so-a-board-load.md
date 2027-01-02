---
id: OH-562
title: An address past 32 bits is cut short, so a board loads an image at a base it
  does not have
status: blocked
priority: P2
owner: worker/oh-562
created: '2026-12-25'
touches:
- tests/webui/test_wide_addresses.py
---

Found by OH-548, which gave every core's load path odd, negative and over-wide addresses. `/api/board/load` for an XIAO-RP2040-DIP at base `0x110000100` answers 200: the image goes to `0x10000100`, the board enters there and runs, and its report lists a segment at 4563403008 (`0x110000100`). An XIAO-ESP32-C3-DIP at `0x142000000` loads too, and reports its entry as `0x142000000`, an address no 32-bit core has. So do a SAMD21, an RP2040 and an nRF52840 at `1 << 32`, `1 << 64` and `1 << 70` where the low 32 bits are on their map, and an ESP32-C3, C5 or C6 with a `vector_table` of `0x142000000`. The AVR refuses each base like these, and its machine ignores a `vector_table`. The two boards were posted to a live server; the rest went through `load_firmware`.

The cause is `in_range` in `core/cortexm0/abi.py` and `core/riscv32/abi.py`. Each passes the address to a `c_uint32` argument, and ctypes keeps the low 32 bits without a word, so `refuses` in each core's `machine.py` hears that a wrong address is on the map. `write_block`, `read_block`, `is_mapped` and the word and halfword calls beside them take an address the same way. OH-467 closed the same hole in the AVR, and `core/avr/abi.py` is the model: `write_program_block` there checks `0 <= address < 1 << 32` before the call.

The better fix is probably the check in the bindings, since every caller goes through them, and not only in `refuses`.

`core/cortexm0/abi.py` is unclaimed. `core/riscv32/abi.py` is claimed by OH-161, so this ticket claims nothing yet and the RISC-V half waits for that one.

Done when a test posts an image at `0x110000100` for an RP2040 board and at `0x142000000` for an ESP32-C3 board and gets a 400 naming the address, when the same is true of a vector table past 32 bits, and when a direct test of each binding shows that an address past 32 bits or below zero is never answered for its low 32 bits.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**The Cortex-M half is fixed; the RISC-V half waits for OH-161**, which claims `core/riscv32/**`. Each Cortex-M binding call that reads, writes, drives or asks about an address now refuses one its `uint32_t` cannot hold: the memory calls and `drive_input` raise, naming it, and `in_range`, `is_mapped` and `stream` answer as for an address that is not there. The calls that describe a board, `add_region` and `map_*`, still cut one, which is OH-565. `machine.py` needed no change. The tests are in `tests/webui/test_wide_addresses.py`, the RISC-V ones as strict xfails.

## The patch

The RISC-V half, tested on master in a clone. It also takes the xfail marker off its three tests. Once OH-161 is done or gives `core/riscv32/abi.py` up: claim that file beside this ticket's others with one `tickets set --touch`, save the block below and `git apply` it, run `tests/webui/test_wide_addresses.py`, `tests/riscv32` and `tests/webui`, land, and set this ticket done.

```diff
diff --git a/core/riscv32/abi.py b/core/riscv32/abi.py
index 57fffc18..43a24068 100644
--- a/core/riscv32/abi.py
+++ b/core/riscv32/abi.py
@@ -163,6 +163,13 @@ class Illegal(AbiError):
     """
 
 
+def _in_32_bits(value: int) -> bool:
+    """Whether `value` is one the C side's `uint32_t` can hold. ctypes passes
+    any other as its low 32 bits without saying so, and the core then answers
+    for an address nobody asked about (OH-562)."""
+    return 0 <= value < 1 << 32
+
+
 class MemoryFault(AbiError):
     """An access outside the modelled memory, a fetch from a region that
     exists and is not executable, or a misaligned access."""
@@ -260,7 +267,7 @@ class ServiceFault(AbiError):
 
 def _fits_32(name: str, number: int, address: int) -> None:
     """Refuse a number the C side's `uint32_t` would take truncated."""
-    if not 0 <= number <= 0xFFFFFFFF:
+    if not _in_32_bits(number):
         raise AbiError(
             f"{name} for 0x{address:08x} must fit in 32 bits, got {number!r}: "
             f"ctypes would pass it as {number & 0xFFFFFFFF:#010x} without "
@@ -581,7 +588,8 @@ class Cpu:
 
     def read_word(self, address: int) -> int:
         out = ctypes.c_uint32()
-        if not self._lib.riscv32_read_word(self._handle, address, ctypes.byref(out)):
+        if not _in_32_bits(address) or not self._lib.riscv32_read_word(
+                self._handle, address, ctypes.byref(out)):
             raise self._refused_access(address)
         return out.value
 
@@ -591,31 +599,34 @@ class Cpu:
         to read; use this and not `read_word` to look at a register."""
         out = ctypes.c_uint32()
         reason = ctypes.c_int()
-        if not self._lib.riscv32_peek_word(
+        if not _in_32_bits(address) or not self._lib.riscv32_peek_word(
                 self._handle, address, ctypes.byref(out), ctypes.byref(reason)):
             raise self._refused_access(address, reason.value)
         return out.value
 
     def _refused_access(self, address: int, reason: int | None = None) -> MemoryFault:
-        why = self._fault_why(reason)
+        why = self._fault_why(reason) if _in_32_bits(address) else None
         if why is None:
             return MemoryFault(f"0x{address:08x} is outside the modelled memory")
         return MemoryFault(f"0x{address:08x} is mapped, and refuses the access: {why}")
 
     def write_word(self, address: int, value: int) -> None:
-        if not self._lib.riscv32_write_word(self._handle, address, value):
+        if not _in_32_bits(address) or not self._lib.riscv32_write_word(
+                self._handle, address, value):
             raise self._refused_access(address)
 
     def write_block(self, address: int, data: bytes) -> None:
         buffer = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
-        if not self._lib.riscv32_write_block(self._handle, address, buffer, len(data)):
+        if not _in_32_bits(address) or not self._lib.riscv32_write_block(
+                self._handle, address, buffer, len(data)):
             raise MemoryFault(
                 f"0x{address:08x}..0x{address + len(data):08x} leaves the modelled memory"
             )
 
     def read_block(self, address: int, length: int) -> bytes:
         buffer = (ctypes.c_uint8 * length)()
-        if not self._lib.riscv32_read_block(self._handle, address, buffer, length):
+        if not _in_32_bits(address) or not self._lib.riscv32_read_block(
+                self._handle, address, buffer, length):
             raise MemoryFault(
                 f"0x{address:08x}..0x{address + length:08x} leaves the modelled memory"
             )
@@ -726,6 +737,8 @@ class Cpu:
         needs. This docstring claimed that return was checked here until the
         OH-161 review read the next two lines.
         """
+        if not _in_32_bits(address):
+            return b""
         length = self._lib.riscv32_stream(self._handle, address, None, 0)
         if length == 0:
             return b""
@@ -807,7 +820,8 @@ class Cpu:
             raise AbiError(
                 f"levels {levels:#010x} name pins driven {driven:#010x} does "
                 f"not: {levels & ~driven:#010x} would be levels nothing drives")
-        if not self._lib.riscv32_drive_input(self._handle, address, driven, levels):
+        if not _in_32_bits(address) or not self._lib.riscv32_drive_input(
+                self._handle, address, driven, levels):
             raise AbiError(
                 f"0x{address:08x} is no input register; map_input maps one")
 
@@ -850,8 +864,8 @@ class Cpu:
         count = len(samples)
         keys = (ctypes.c_uint32 * count)(*samples.keys())
         words = (ctypes.c_uint32 * count)(*samples.values())
-        if not self._lib.riscv32_hold_samples(self._handle, control, keys, words,
-                                              count):
+        if not _in_32_bits(control) or not self._lib.riscv32_hold_samples(
+                self._handle, control, keys, words, count):
             raise AbiError(
                 f"0x{control:08x} is no sampler; map_sampler maps one")
 
@@ -911,7 +925,8 @@ class Cpu:
         `map_doorbell` would be dropped by it, and the ring would then say
         no service was registered.
         """
-        if not self._lib.riscv32_is_doorbell(self._handle, address):
+        if not _in_32_bits(address) or not self._lib.riscv32_is_doorbell(
+                self._handle, address):
             raise AbiError(
                 f"0x{address:08x} is no doorbell; map_doorbell maps one, and "
                 f"before on_ring")
@@ -958,6 +973,8 @@ class Cpu:
         there were; a mismatch here is raised with both numbers, not
         returned as a prefix.
         """
+        if not _in_32_bits(address):
+            return b""
         count = self._lib.riscv32_written_count(self._handle, address)
         if count == 0:
             return b""
@@ -975,20 +992,22 @@ class Cpu:
         Replaces what was held and not yet read. Refused, naming the address,
         where it is no FIFO."""
         buffer = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
-        if not self._lib.riscv32_hold_readable(
+        if not _in_32_bits(address) or not self._lib.riscv32_hold_readable(
                 self._handle, address, buffer, len(data)):
             raise AbiError(
                 f"0x{address:08x} is no FIFO; map_fifo maps one")
 
     def is_mapped(self, address: int) -> bool:
         """Whether `address` is a mapped register rather than bulk memory."""
-        return bool(self._lib.riscv32_is_mapped(self._handle, address))
+        return _in_32_bits(address) and bool(
+            self._lib.riscv32_is_mapped(self._handle, address))
 
     def clear_mmio(self) -> None:
         self._lib.riscv32_clear_mmio(self._handle)
 
     def in_range(self, address: int, bytes_: int = 1) -> bool:
-        return bool(self._lib.riscv32_in_range(self._handle, address, bytes_))
+        return _in_32_bits(address) and _in_32_bits(bytes_) and bool(
+            self._lib.riscv32_in_range(self._handle, address, bytes_))
 
     # --- execution --------------------------------------------------------
 
diff --git a/tests/webui/test_wide_addresses.py b/tests/webui/test_wide_addresses.py
index 6b630a90..7dee5ce8 100644
--- a/tests/webui/test_wide_addresses.py
+++ b/tests/webui/test_wide_addresses.py
@@ -11,11 +11,6 @@ so an image posted at 0x110000100 loaded at 0x10000100 and the board ran it.
 Each address here is a real one with bits above the 32nd added, or taken away
 to leave it below zero: the core would answer every one of them as the real
 one, which each test first shows does answer.
-
-**Each test names one core**, because the fix is in two files. The Cortex-M
-half is in; the RISC-V tests are `xfail(strict=True)` while
-`core/riscv32/abi.py` is OH-161's to edit. Strict, so that half's fix fails
-here until it removes the marker.
 """
 
 from __future__ import annotations
@@ -38,12 +33,6 @@ __all__ = ["live_server"]
 
 M0_BOARD, RV_BOARD = BOARDS
 
-#: Until `core/riscv32/abi.py` is this ticket's to edit.
-UNFIXED = pytest.mark.xfail(
-    strict=True,
-    reason="OH-562: the riscv32 binding still lets ctypes cut an address to "
-           "32 bits; core/riscv32/abi.py is OH-161's")
-
 #: A region, and a register, a stream, an input and three devices outside it.
 RAM, REGISTER, STREAM, INPUT, FIFO, SAMPLER, BELL = (
     0x20000000, 0x40000000, 0x40000010, 0x40000020, 0x40000030, 0x40000040,
@@ -118,7 +107,6 @@ def test_the_cortexm0_binding_refuses_an_address_past_32_bits():
             INPUT, cortexm0.AbiError)
 
 
-@UNFIXED
 def test_the_riscv32_binding_refuses_an_address_past_32_bits():
     with machine(riscv32) as cpu:
         refuses_what_ctypes_would_cut(
@@ -174,12 +162,10 @@ def test_an_rp2040_board_refuses_a_vector_table_past_32_bits(live_server):
         live_server, M0_BOARD, vector_table=0x110000100)
 
 
-@UNFIXED
 def test_an_esp32c3_board_refuses_an_image_past_32_bits(live_server):
     assert "0x142000000" in refused_load(live_server, RV_BOARD, base=0x142000000)
 
 
-@UNFIXED
 def test_an_esp32c3_board_refuses_a_vector_table_past_32_bits(live_server):
     """There is no table on this machine: `vector_table` is where to enter."""
     assert "0x142000000" in refused_load(
```

## Milestones

- [x] 1. A test posts an image at `0x110000100` for an XIAO-RP2040-DIP to `/api/board/load` on a live server and gets a 400 naming that address, and fails on the code before
- [x] 2. A direct test of the Cortex-M binding shows each memory call and each question about an address refusing one past 32 bits or below zero, never answering for its low 32 bits, and fails on the code before
- [x] 3. The RISC-V half is written and passes the same tests for an ESP32-C3 at `0x142000000`, its `vector_table` included, on `core/riscv32/abi.py` as it is today; if OH-161 still claims that file, it is kept here as a patch and the tests wait as strict xfails
- [x] 4. tests/cortexm0, tests/riscv32 and tests/webui pass with the change, or fail only where its base does
- [x] 5. A reviewer who did not write the change approves it
- [x] 6. The change is on origin/master

**Note 2026-12-25:** Milestones 1 to 5 ticked. 1 and 2: on the binding as it was, the RP2040 image test and the Cortex-M binding test fail; with the check in, both pass. The RP2040 vector-table test passed before too, because the table is read out of the image. 3: the patch above applies to master and makes all six tests pass in a clone; without it the three RISC-V ones fail, so here they are strict xfails. Each guard taken out in turn, in either binding, fails a test. 4: tests/cortexm0, tests/riscv32, tests/rv32, tests/webui, tests/rules and tools/checkall.py show no failure their base does not. 5: a reviewer who wrote none of it approved the binding, the patch and the tests, after two wording points that are in.

**Note 2026-12-25:** Milestone 6 ticked: the Cortex-M half and its tests are on master as of 0092f103, and tests/webui/test_wide_addresses.py with tests/cortexm0 gives 428 passed, 12 skipped, 3 xfailed there, the three being the RISC-V tests. Blocked on OH-161, which holds core/riscv32/abi.py through core/riscv32/**. Once OH-161 is done or gives that file up: claim core/riscv32/abi.py with `tickets set --touch`, naming tests/webui/test_wide_addresses.py beside it because a new list replaces the old one, apply the patch under "The patch", run tests/webui/test_wide_addresses.py, tests/riscv32 and tests/webui, land, and set this ticket done. Nothing else is left. core/cortexm0/abi.py is given back, so OH-565 can take it.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming core/riscv32/abi.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
