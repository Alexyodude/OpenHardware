---
id: OH-452
title: The simulated Uno starts without what Optiboot does to MCUSR and the watchdog
status: in-progress
priority: P2
owner: worker/oh-452
created: '2026-12-24'
touches:
- tests/avr/test_optiboot_start.py
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/arduino/watchdog.cpp
- tests/avr/test_ports.py
- tests/avr/test_watchdog.py
- webui/boards/atmega328p.py
---

Found in OH-439, which models the watchdog. A real Uno enters Optiboot after every reset. Optiboot reads MCUSR, clears it, turns the watchdog off, and leaves the reset cause only in r2 (optiboot.c in ArduinoCore-avr 1.8.8, bootloaders/optiboot, lines 287-290 and 653-659). The simulated Uno has no bootloader, so two things differ: a sketch finds WDRF set in MCUSR after a watchdog restart, which on a real Uno it reads as 0; and the watchdog is still running at 16 ms when setup() starts, so a sketch whose setup() is slower than that and does not turn it off restarts for ever here and not on the board. webui/boards/atmega328p.py says so. Decide whether the board should start as Optiboot leaves the part, and if so how a program run bare still gets the chip's own behaviour. OH-439's done condition wants WDRF seen in MCUSR, so its compiled-sketch test has to be settled with it. Files it needs: webui/boards/atmega328p.py, perhaps core/avr/cpu.h and core/avr/cpu.cc, and tests/avr/test_watchdog.py. It starts after OH-439 lands.

**Note 2026-12-24:** Skipped by the OH-449 batch run: it starts after OH-439 lands, which it has not (in-progress). It also asks for a design decision, whether the board starts as Optiboot leaves the part and how a bare program still gets the chip's own behaviour, and its files are held: webui/boards/atmega328p.py and core/avr/{cpu.h,cpu.cc} by OH-438, tests/avr/test_watchdog.py by OH-439.

**Note 2026-12-24:** Taken by worker/oh-452. The files the fix needs are held by OH-438 and OH-439, so it is designed, built and tested on top of OH-439's commit and waits here as a patch if they have not landed by then.

## Milestones

- [x] What Optiboot leaves behind is measured, by running the image `boards.txt` names for the Uno, not only read from its source
- [x] An opus critic has confirmed how the board starts and how a bare program keeps the chip's own behaviour
- [x] On the Uno, a watchdog restart starts the sketch with MCUSR 0 and the watchdog stopped, in a test that fails without the fix
- [x] On the bare chip, a watchdog restart still leaves WDRF set and the watchdog running, in a test
- [x] OH-439's compiled-sketch test agrees with the new start, and the AVR suite and the checkers pass
- [x] A separate reviewer has approved the change

**Note 2026-12-24:** Milestone 1, measured by running `optiboot_atmega328.hex` on
OH-439's core from 0x3F00 after a real bite: MCUSR and WDTCSR are 0 when it
reaches the sketch. The first paragraph above is wrong about r2: this Optiboot
writes the reset cause to no register a sketch can read. r24 holds it and is
overwritten before the jump, and r2 is never written.

**Note 2026-12-24:** Milestone 2, the design an opus critic confirmed: `install()`
maps the watchdog with a new flag, `bootloader_clears`, and with it a bite ends
with both registers at 0. Without the flag, which is the default, the core gives
the chip's own behaviour, so a bare program maps the watchdog again after
`install()`. Refused: a stub of our own in flash, which a full-size image
overwrites and which shows code nobody loaded; and saying it in the docs only,
which leaves a slow `setup()` restarting for ever.

**Note 2026-12-24:** Milestones 3 to 5: with the flag turned off in the board, all
four tests of tests/avr/test_optiboot_start.py and the compiled-sketch test fail;
with it on, tests/avr passes. One of the four runs Optiboot itself and compares
every register and all of the data space with the flagged core; it skips where no
Arduino core is installed. The compiled sketch now finds WDRF clear twice on the
Uno, and the same image on a bare chip finds it set the second time, so that run
now carries OH-439's done condition. Every checker passes but the three that skip
without PICSimLab's source, and so do the other suites. Milestone 6: an architect
agent approved the final commit, its four small findings being fixed in it.

**Note 2026-12-24:** Landing came back: OH-441 holds core/avr and
webui/boards/atmega328p.py, and OH-439, whose watchdog this changes, has not
landed. The change waits below and on the local branch oh-452-owner.

## To land it

1. When OH-439 is done and no open ticket claims the files the patch names,
   `start` this ticket and claim them all in one `set --touch`.
2. Apply the patch from the repository root with `git apply -3`. It is made
   against OH-439's commit as it was on the local branch oh-439 (9e55fcb4).
3. The ABI version in it, 7, is already used. Take the next free one in
   core/avr/abi.h, core/avr/abi.py and tests/avr/test_ports.py.
4. Run `python tools/build_core.py`, `pytest tests/avr` with avr-g++ and the
   Arduino core present, so that nothing skips, then `python tools/checkall.py`.
5. Push, and set the ticket done.

## The patch

```diff
diff --git a/core/avr/abi.cc b/core/avr/abi.cc
index ded5c51b..22080775 100644
--- a/core/avr/abi.cc
+++ b/core/avr/abi.cc
@@ -127,12 +127,14 @@ uint32_t avr_usart_output(const AvrCpu* cpu, uint8_t* out, uint32_t max) {
 }
 
 int avr_map_watchdog(AvrCpu* cpu, uint16_t control, uint16_t status,
-                     uint32_t vector, uint32_t instructions) {
+                     uint32_t vector, uint32_t instructions,
+                     int bootloader_clears) {
     avr::Watchdog watchdog;
     watchdog.control = control;
     watchdog.status = status;
     watchdog.vector = vector;
     watchdog.instructions = instructions;
+    watchdog.bootloader_clears = bootloader_clears != 0;
     return as_handle(cpu)->cpu.map_watchdog(watchdog) ? 1 : 0;
 }
 
diff --git a/core/avr/abi.h b/core/avr/abi.h
index bf7cf24b..5ae9dc21 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -23,7 +23,7 @@ extern "C" {
 #endif
 
 /// Bumped whenever this header's shape changes.
-#define AVR_ABI_VERSION 6
+#define AVR_ABI_VERSION 7
 
 typedef struct AvrCpu AvrCpu;
 
@@ -77,10 +77,13 @@ AVR_API uint32_t avr_usart_output(const AvrCpu* cpu, uint8_t* out, uint32_t max)
 ///
 /// `control` is WDTCSR and `status` is MCUSR, both DATA addresses; `vector` is
 /// a WORD address. `instructions` is the shortest time-out, the one WDP 0
-/// asks for. Returns 0 and maps nothing if an address or the vector is out of
-/// range, the two addresses are the same, or `instructions` is zero.
+/// asks for. With `bootloader_clears` nonzero, a restart leaves both registers
+/// at zero, as Optiboot does, instead of WDRF and WDE set. Returns 0 and maps
+/// nothing if an address or the vector is out of range, the two addresses are
+/// the same, or `instructions` is zero.
 AVR_API int avr_map_watchdog(AvrCpu* cpu, uint16_t control, uint16_t status,
-                             uint32_t vector, uint32_t instructions);
+                             uint32_t vector, uint32_t instructions,
+                             int bootloader_clears);
 
 /// Make `pin` read the level on each of a port's pins. Call AFTER
 /// `avr_configure`, which drops every port.
diff --git a/core/avr/abi.py b/core/avr/abi.py
index 352fb8e6..7a575e0d 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -34,7 +34,7 @@ except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match AVR_ABI_VERSION in abi.h.
-ABI_VERSION = 6
+ABI_VERSION = 7
 
 #: Must match avr::StepResult.
 OK = 0
@@ -123,7 +123,7 @@ _SIGNATURES = {
     ),
     "avr_map_watchdog": (
         [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint32,
-         ctypes.c_uint32],
+         ctypes.c_uint32, ctypes.c_int],
         ctypes.c_int,
     ),
     "avr_map_port": (
@@ -310,11 +310,13 @@ class Cpu:
         return bytes(buffer)
 
     def map_watchdog(self, *, control: int, status: int, vector: int,
-                     instructions: int) -> None:
+                     instructions: int, bootloader_clears: bool = False) -> None:
         """Give the machine a watchdog. Call after `configure`.
 
         `control` is WDTCSR and `status` is MCUSR, both DATA addresses;
         `vector` is a WORD address. `instructions` is the shortest time-out.
+        `bootloader_clears` makes a restart leave both registers at zero, as
+        Optiboot does; without it WDRF and WDE read set, as on a bare chip.
         """
         # Checked here for `map_port`'s reason: ctypes cuts each to its width.
         inside = (all(0 <= address < min(self.data_bytes, 0x1_0000)
@@ -322,7 +324,8 @@ class Cpu:
                   and 0 <= vector < self.program_words
                   and 0 < instructions <= 0xFFFF_FFFF)
         if not inside or not self._lib.avr_map_watchdog(
-                self._handle, control, status, vector, instructions):
+                self._handle, control, status, vector, instructions,
+                bootloader_clears):
             raise AbiError(
                 f"cannot map a watchdog with control=0x{control:04x}, "
                 f"status=0x{status:04x} in {self.data_bytes} bytes of data, "
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 6d720c0c..ab002ee0 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -332,10 +332,14 @@ void Cpu::clock_watchdog() {
         control |= kWdif;
         return;
     }
-    // The bite. It leaves the watchdog running at its shortest time-out,
-    // because WDRF holds WDE set and every other bit is back at zero.
+    // The bite.
     const uint8_t causes = data_[watchdog_.status];
     restart();
+    if (watchdog_.bootloader_clears) {
+        return;   // `restart` has zeroed both registers
+    }
+    // A bare chip's watchdog runs on at its shortest time-out, because WDRF
+    // holds WDE set and every other bit is back at zero.
     data_[watchdog_.status] = static_cast<uint8_t>(causes | kWdrf);
     data_[watchdog_.control] = kWde;
 }
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index 524a6990..f870bedb 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -239,6 +239,13 @@ struct Port {
 /// With WDIE alone, taking the interrupt leaves WDIE set. That is a reading of
 /// the datasheet, which describes the clearing only for WDE and WDIE together.
 ///
+/// ## A bootloader that hides the restart
+///
+/// Optiboot runs before the program, clears MCUSR and stops the watchdog.
+/// With `bootloader_clears` set, a bite ends with both registers at zero, as
+/// the program after Optiboot finds them. Nothing else a bootloader does is
+/// modelled, and the board description says what that leaves out.
+///
 /// ## What is not modelled
 ///
 /// - The WDTON fuse, which forces the watchdog on. The Uno leaves it unset.
@@ -249,6 +256,7 @@ struct Watchdog {
     uint16_t status = 0;        //< MCUSR, holding WDRF
     uint32_t vector = 0;        //< the interrupt handler, as a WORD address
     uint32_t instructions = 0;  //< the time-out with WDP 0; each step doubles it
+    bool bootloader_clears = false;  //< a bite leaves neither WDRF nor WDE
 };
 
 class Cpu {
diff --git a/tests/avr/arduino/watchdog.cpp b/tests/avr/arduino/watchdog.cpp
index f8204a6f..968afc58 100644
--- a/tests/avr/arduino/watchdog.cpp
+++ b/tests/avr/arduino/watchdog.cpp
@@ -3,7 +3,7 @@
 // SPDX-License-Identifier: MIT
 // Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 //
-// OH-439. Every start prints one line saying whether the watchdog caused it.
+// OH-439. Every start prints one line saying whether it finds WDRF set.
 // Pin 2 is the switch: pulled low, the sketch calls `wdt_reset()` in time and
 // never restarts; left to its pull-up, it hangs.
 //
diff --git a/tests/avr/test_optiboot_start.py b/tests/avr/test_optiboot_start.py
new file mode 100644
index 00000000..e86796f7
--- /dev/null
+++ b/tests/avr/test_optiboot_start.py
@@ -0,0 +1,110 @@
+# OpenHardware — how a sketch starts on an Uno, after Optiboot has run.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# OH-452. Optiboot clears MCUSR and stops the watchdog before it jumps to the
+# sketch, so a sketch the watchdog restarts finds both at zero. The bare chip's
+# answer, WDRF set and the watchdog running, is `test_watchdog.py`'s.
+#
+# The last test runs Optiboot itself. It is GPL, so its image is read from an
+# installed Arduino core and never committed.
+
+import pytest
+
+from core.avr import abi
+from webui import firmware
+from webui.boards import atmega328p as board
+
+from tests.avr.test_arduino_sketch import toolchain
+from tests.avr.test_watchdog import (
+    NOP, RETI, RJMP_SELF, SREG, SREG_I, WDE, WDIE, WDRF, arm, map_dog, step,
+    steps_to_restart,
+)
+
+TIMEOUT = board.WATCHDOG_INSTRUCTIONS
+SPL = 0x5D
+
+
+def install(cpu):
+    """The Uno, with a program of a NOP at word 0 and then `rjmp .-2`."""
+    board.install(cpu)
+    cpu.write_program(0, NOP)
+    cpu.write_program(1, RJMP_SELF)
+    return cpu
+
+
+@pytest.fixture
+def uno(cpu):
+    return install(cpu)
+
+
+def assert_stopped(cpu) -> None:
+    assert cpu.read_data(board.MCUSR) == 0
+    assert cpu.read_data(board.WDTCSR) == 0
+
+
+def test_a_restart_leaves_mcusr_clear_and_the_watchdog_stopped(uno):
+    arm(uno, WDE)
+    assert steps_to_restart(uno, TIMEOUT) == TIMEOUT
+    assert_stopped(uno)
+    uno.step()
+    for _ in range(2 * TIMEOUT + 10):
+        uno.step()
+        assert uno.pc == 1, "restarted again"
+
+
+def test_the_sketch_can_arm_the_watchdog_again(uno):
+    for _ in range(2):
+        arm(uno, WDE)
+        assert uno.read_data(board.WDTCSR) == WDE
+        assert steps_to_restart(uno, TIMEOUT) == TIMEOUT
+        assert_stopped(uno)
+
+
+def test_the_interrupt_still_comes_before_the_restart(uno):
+    uno.write_program(board.WDT_VECTOR, RETI)
+    uno.write_data(SREG, SREG_I)
+    arm(uno, WDE | WDIE)
+    step(uno, TIMEOUT + 1)
+    assert uno.pc == board.WDT_VECTOR
+    assert uno.read_data(board.WDTCSR) == WDE
+    assert steps_to_restart(uno, TIMEOUT) == TIMEOUT - 1
+    assert_stopped(uno)
+
+
+def test_optiboot_itself_leaves_the_same_registers(uno):
+    """Its own image, run over a bare chip's restart, against `install`'s."""
+    _, framework = toolchain()
+    path = framework / "bootloaders" / "optiboot" / "optiboot_atmega328.hex"
+    if not path.is_file():
+        pytest.skip(f"no Optiboot image at {path}")
+
+    arm(uno, WDE)
+    steps_to_restart(uno, TIMEOUT)
+    for n in range(32):
+        uno.set_reg(n, 0xA5)
+
+    with abi.Cpu() as chip:
+        install(chip)
+        map_dog(chip)   # without `bootloader_clears`
+        for segment in firmware.parse_hex(path.read_text()).segments:
+            for at in range(0, len(segment.data), 2):
+                chip.write_program(
+                    (segment.address + at) // 2,
+                    int.from_bytes(segment.data[at:at + 2], "little"))
+        arm(chip, WDE)
+        steps_to_restart(chip, TIMEOUT)
+        assert chip.read_data(board.MCUSR) == WDRF
+        for n in range(32):
+            chip.set_reg(n, 0xA5)
+        chip.pc = 0x3F00   # where high fuse 0xDE sends a reset
+        steps_to_restart(chip, 100)
+
+        differ = {at: chip.read_data(at) for at in range(chip.data_bytes)
+                  if chip.read_data(at) != uno.read_data(at)}
+        # What `atmega328p.py` says is left out. No register holds WDRF.
+        for at in range(0x08FC, 0x0900):   # its stack, under a zeroed SRAM
+            assert differ.pop(at) != 0
+        assert differ == {1: 0, 24: 0, 25: 0x18, 30: 0, 31: 0,
+                          SPL: 0xFD, SREG: 0x02}
diff --git a/tests/avr/test_ports.py b/tests/avr/test_ports.py
index 9ce951e9..e57b8c97 100644
--- a/tests/avr/test_ports.py
+++ b/tests/avr/test_ports.py
@@ -158,5 +158,5 @@ def test_mapping_again_or_resizing_forgets_what_was_wired(port):
 
 
 def test_the_binding_and_the_library_agree_on_the_version(cpu):
-    assert abi.ABI_VERSION == 6
-    assert cpu._lib.avr_abi_version() == 6
+    assert abi.ABI_VERSION == 7
+    assert cpu._lib.avr_abi_version() == 7
diff --git a/tests/avr/test_watchdog.py b/tests/avr/test_watchdog.py
index 80e49138..4db7da17 100644
--- a/tests/avr/test_watchdog.py
+++ b/tests/avr/test_watchdog.py
@@ -348,13 +348,21 @@ def test_configure_drops_the_watchdog(dog):
 
 
 def test_a_compiled_sketch_that_hangs_restarts_and_one_that_feeds_does_not():
-    """The ticket's done condition, through the path the browser takes."""
+    """Through the path the browser takes, and then on a bare chip.
+
+    On the Uno, Optiboot has cleared WDRF before the sketch looks (OH-452). The
+    same image on a chip without a bootloader finds it set.
+    """
     image, _ = compile_sketch(SKETCH, SERIAL_SOURCES)
-    first, again = "start, WDRF clear\r\n", "start, WDRF set\r\n"
-    for fed, expected in ((False, first + again), (True, first)):
+    clear, wdrf = "start, WDRF clear\r\n", "start, WDRF set\r\n"
+    for bare, fed, expected in ((False, False, clear + clear),
+                                (False, True, clear),
+                                (True, False, clear + wdrf)):
         with api.load_firmware(BOARD, image, base=0) as session:
+            if bare:
+                map_dog(session.cpu, instructions=board.WATCHDOG_INSTRUCTIONS)
             if fed:
                 session.cpu.drive_port(board.PIND, driven=0x04, levels=0)
             # A time-out and a half, and the printing before and after it.
             step(session, board.WATCHDOG_INSTRUCTIONS * 3 // 2)
-            assert session.state()["uart"]["text"] == expected, f"fed={fed}"
+            assert session.state()["uart"]["text"] == expected, (bare, fed)
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index ccd53bb7..90dce018 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -82,18 +82,26 @@ else it does not model.
 
 **The watchdog is the last**, added by OH-439. `WDTCSR` was a stored byte, so
 `wdt_enable(WDTO_15MS)` followed by `for (;;)` spun forever where the part
-restarts. It restarts here now, `wdt_reset()` holds it off, and `WDRF` in
-`MCUSR` says afterwards what happened. The program, SRAM and everything
-`Serial` printed are still there. See `core/avr/cpu.h`'s `Watchdog`.
-
-**There is no bootloader here, and on an Uno that shows.** Its optiboot runs
-first after every reset, clears `MCUSR` and turns the watchdog off before the
-sketch starts. Here the sketch starts straight at its own reset vector, as it
-does on a chip programmed without a bootloader: `WDRF` reads set, and the
-watchdog is still running at its shortest time-out. So a sketch that does not
-turn it off, feed it or lengthen it within 16 ms of starting keeps restarting
-here, and on an Uno would not. An Uno's sketch, in turn, never sees `WDRF`,
-unless its bootloader is replaced.
+restarts. It restarts here now, and `wdt_reset()` holds it off. The program,
+SRAM and everything `Serial` printed are still there afterwards. See
+`core/avr/cpu.h`'s `Watchdog`.
+
+**A watchdog restart ends as the Uno's bootloader ends it** (OH-452). Optiboot
+runs before the sketch, clears `MCUSR` and turns the watchdog off, so the
+sketch finds both at zero and cannot tell what restarted it. The image that
+`boards.txt` names for the Uno, in ArduinoCore-avr 1.8.8, passes the cause on
+in no register. `install` asks the core for that with `bootloader_clears`.
+
+Optiboot itself is not here, because it is GPL and this tree is MIT. Running
+it over the same restart (`tests/avr/test_optiboot_start.py`) shows what is
+left out: r1, r24, r25, r30, r31 and SREG hold what its code left in them, SP
+is 0x08FD and not 0x08FF, and four bytes of its stack stay at 0x08FC. So a
+value a program keeps there outlives a restart here and not on an Uno. The
+second it waits for an upload after the reset button is left out as well.
+
+A chip programmed without a bootloader differs: there `WDRF` reads set and
+the watchdog is still running at its shortest time-out. For that part, map the
+watchdog again after `install`, without `bootloader_clears`.
 
 ## What is deliberately absent
 
@@ -588,7 +596,7 @@ class Cpu(typing.Protocol):
                   enable_bit: int, ready_mask: int) -> None: ...
     def usart_output(self) -> bytes: ...
     def map_watchdog(self, *, control: int, status: int, vector: int,
-                     instructions: int) -> None: ...
+                     instructions: int, bootloader_clears: bool) -> None: ...
     def map_port(self, *, pin: int, direction: int, output: int) -> None: ...
     def drive_port(self, pin: int, *, driven: int, levels: int) -> None: ...
     def read_data(self, address: int) -> int: ...
@@ -629,6 +637,7 @@ def install(cpu: Cpu) -> None:
         status=MCUSR,
         vector=WDT_VECTOR,
         instructions=WATCHDOG_INSTRUCTIONS,
+        bootloader_clears=True,
     )
     for pin, direction, output in PORTS.values():
         cpu.map_port(pin=pin, direction=direction, output=output)
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-439 is done, OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
