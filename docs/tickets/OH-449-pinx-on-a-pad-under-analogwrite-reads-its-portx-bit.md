---
id: OH-449
title: PINx on a pad under analogWrite reads its PORTx bit, not the compare output
status: in-progress
priority: P2
owner: worker/oh-449
created: '2026-12-24'
touches:
- tests/avr/test_compare_output.py
- tests/avr/arduino/pwm_read.cpp
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/test_adc.py
- tests/avr/test_arduino_sketch.py
- tests/avr/test_datasheet_edges.py
- tests/avr/test_eeprom.py
- tests/avr/test_pin_interrupts.py
- tests/avr/test_ports.py
- tests/avr/test_spi_interrupt.py
- tests/avr/test_timer.py
- tests/avr/test_timer1.py
- tests/avr/test_timer2.py
- tests/avr/test_twi.py
- tests/avr/test_watchdog.py
- webui/boards/atmega328p.py
---

Split out of OH-437, whose ticket asked for it. On the simulated Uno a pad that timer 0 drives (pins 5 and 6 with their COM bits set in TCCR0A and DDR set) reads its PORTx bit through PINx since OH-435, so digitalRead(6) after analogWrite(6, 128) answers 0 however often it is asked, unless PORTD bit 6 was set before; on the part it follows the waveform. It needs a compare unit in core/avr: timer 0 there counts one sawtooth at a fixed rate whatever WGM and CS say, so TCNT0 against OCR0x is not enough and phase-correct PWM cannot be had from it. OH-436 adds a compare match and a prescaler for timer 2, so take this after it. pin_duties in webui/boards/atmega328p.py already reads the mode, the clock and the COM bits, and says which pads have a waveform. Done when, on a board running fast PWM at OCR0A = 128, PIND bit 6 read across one period is high for 129 of 256 timer counts, phase-correct PWM gives 128 of 255, and a pad with COM 0 still reads its port. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc}, which OH-436 and OH-445 are working in, and webui/boards/atmega328p.py.

**Note 2026-12-24:** Skipped by the OH-449 batch run. Two reasons. The files it needs, core/avr/{cpu.h,cpu.cc,exec.cc} and webui/boards/atmega328p.py, are claimed by OH-438 (in-progress), and OH-441, OH-440, OH-439, OH-443 and OH-446 claim them after it in the order their notes record. And it is more than a P3: timer 0 in core/avr still never reads TCCR0A or TCCR0B (see the note above struct Timer in cpu.h), so before there is a compare output to read, timer 0 has to take its mode and prescaler from those registers, which also changes what millis() rests on.

## Milestones

- [x] Timer 0 follows TCCR0A and TCCR0B: with the clock select at 0 TCNT0 holds, and it counts one per 8 instructions at /8.
- [x] In fast PWM at OCR0A = 128, PIND bit 6 is high for 129 of the 256 counts, and low for 129 with COM0A = 3.
- [x] In phase-correct PWM at OCR0A = 128, PIND bit 6 is high for 128 of 255, and the two ends, 0 and 255, are constant.
- [x] With COM 0, or with the DDR bit clear, the pad still reads its port or its pull-up.
- [x] `millis()`, `delay()` and the compiled sketches of tests/avr still pass at the rates they pass at now.

**Note 2026-12-24, the change is written:** It waits for its files: OH-448 claims core/avr/abi.h, abi.py, cpu.cc, cpu.h, tests/avr/test_timer.py and test_timer1.py, and OH-440 claims core/avr/abi.cc, webui/boards/atmega328p.py and tests/avr/test_ports.py. It is one commit on the local branch `oh-449-owner`, on top of OH-441 and OH-461, and the same commit is the patch at the end of this ticket. Nothing of it is on master, so the milestones are ticked from that branch: the whole suite, in five parts, and every checker that runs here pass (check_layering, check_board_contract and check_part_schemas skip for want of a PICSimLab source checkout). On the core as OH-438 left it eight of the first ten tests of tests/avr/test_compare_output.py fail; the others, and each rule of the level, fail under a mutation of the new code. An opus critic accepted the plan, and an opus architect refused it once over two wordings and approved it with those fixed. What changed after that is line wrapping, one local variable and one more refused address in a test.

What it does: timer 0 is the same `CompareTimer` as timer 2, so it takes its mode and clock from TCCR0A and TCCR0B, and `Timer`, `map_timer` and `timer_count` are gone. A compare unit names the pad it drives (`pad_a`, `pad_b`), and a PINx read works the level out from the count, for pins 6, 5, 11 and 3, in the PWM modes with COM 2 or 3 and the DDR bit set.

One thing this ticket says above is wrong. Arduino's `digitalRead(6)` after `analogWrite(6, 128)` answers the port bit on the part too, because `digitalRead` turns the pad's PWM off first. What sees the waveform is a direct read of PIND, or `pulseIn`, and the compiled sketch in the tests reads PIND.

For the tickets that land before or after this one:

- Timer 0 now stands still until TCCR0B selects a clock, as on the part. A test that drives the core without Arduino's `init()` and waits for TOV0 or for TCNT0 to move loops for ever unless it writes TCCR0B first. test_eeprom.py's `enable()` needed that line, and a queued ticket's test may.
- The ABI version is 10 on the branch. It takes the next one free when it lands.
- TCNT0 can be written, so the half of OH-457 that gives a refused TCNT0 store its reason has nothing left to refuse. Its TWI half stands.
- The `map_timer` half of OH-448 goes the same way: the range checks it wants have to be on `map_compare_timer`, which this change has.
- OH-450 changes the same board file, in `pin_duties`.

Landing order: after OH-440, OH-439, OH-443 and OH-446, as they agreed among themselves, and after OH-448 and OH-457 where those are done first. A ticket ahead that is blocked is passed over. To land it: claim the files in the patch, rebase `oh-449-owner` (or `git apply --3way` the patch), map any new user of timer 0 through `map_compare_timer`, set the ABI version, run `python3 tools/build_core.py`, then the tests.

Filed from this: OH-469 (pins 9 and 10 read timer 1's output) and OH-470 (toggled and non-PWM outputs, which need a latched bit).

**Landing came back 2026-12-24:** the claim check judges every commit ahead of origin/master under one ticket, so this ticket's commit could not go up together with the two that file OH-469 and OH-470. Each was then checked under its own id and pushed by itself.

## The patch

Commit 3c4dfb9d of `oh-449-owner`, on c47c6d31.

```diff
diff --git a/core/avr/abi.cc b/core/avr/abi.cc
index 160cf62b..e57fa477 100644
--- a/core/avr/abi.cc
+++ b/core/avr/abi.cc
@@ -91,23 +91,13 @@ uint32_t avr_pc(const AvrCpu* cpu) { return as_handle(cpu)->cpu.pc(); }
 void avr_set_pc(AvrCpu* cpu, uint32_t value) { as_handle(cpu)->cpu.set_pc(value); }
 uint64_t avr_executed(const AvrCpu* cpu) { return as_handle(cpu)->cpu.executed(); }
 
-int avr_map_timer(AvrCpu* cpu, uint16_t counter, uint16_t flag, uint16_t enable,
-                  uint8_t bit, uint32_t vector, uint32_t instructions_per_tick) {
-    avr::Timer timer;
-    timer.counter = counter;
-    timer.flag = flag;
-    timer.enable = enable;
-    timer.bit = bit;
-    timer.vector = vector;
-    timer.instructions_per_tick = instructions_per_tick;
-    return as_handle(cpu)->cpu.map_timer(timer) ? 1 : 0;
-}
-
 int avr_map_compare_timer(AvrCpu* cpu, uint16_t counter, uint16_t control_a,
                           uint16_t control_b, uint16_t compare_a,
                           uint16_t compare_b, uint16_t flag, uint16_t enable,
                           uint32_t compare_a_vector, uint32_t compare_b_vector,
-                          uint32_t overflow_vector, const uint16_t prescalers[8]) {
+                          uint32_t overflow_vector, const uint16_t prescalers[8],
+                          uint16_t pad_a_pin, uint8_t pad_a_mask,
+                          uint16_t pad_b_pin, uint8_t pad_b_mask) {
     avr::CompareTimer timer;
     timer.counter = counter;
     timer.control_a = control_a;
@@ -122,6 +112,8 @@ int avr_map_compare_timer(AvrCpu* cpu, uint16_t counter, uint16_t control_a,
     for (int i = 0; i < 8; ++i) {
         timer.prescalers[i] = prescalers[i];
     }
+    timer.pad_a = {pad_a_pin, pad_a_mask};
+    timer.pad_b = {pad_b_pin, pad_b_mask};
     return as_handle(cpu)->cpu.map_compare_timer(timer) ? 1 : 0;
 }
 
@@ -200,11 +192,6 @@ int avr_interrupt_inhibited(const AvrCpu* cpu) {
     return as_handle(cpu)->cpu.interrupt_inhibited() ? 1 : 0;
 }
 
-uint8_t avr_timer_count(const AvrCpu* cpu) {
-    const avr::Cpu& core = as_handle(cpu)->cpu;
-    return core.has_timer() ? core.timer_count() : 0;
-}
-
 int avr_step(AvrCpu* cpu) {
     Handle* handle = as_handle(cpu);
     avr::Cpu& core = handle->cpu;
diff --git a/core/avr/abi.h b/core/avr/abi.h
index e18c301e..64baf0c5 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -23,7 +23,7 @@ extern "C" {
 #endif
 
 /// Bumped whenever this header's shape changes.
-#define AVR_ABI_VERSION 9
+#define AVR_ABI_VERSION 10
 
 typedef struct AvrCpu AvrCpu;
 
@@ -39,20 +39,6 @@ AVR_API void avr_configure(AvrCpu* cpu, uint32_t program_words, uint32_t data_by
 AVR_API uint32_t avr_program_words(const AvrCpu* cpu);
 AVR_API uint32_t avr_data_bytes(const AvrCpu* cpu);
 
-/// Give the machine timer 0. Call AFTER `avr_configure`, which resets.
-///
-/// Flat parameters rather than a struct pointer, so the Python binding is
-/// ctypes scalars and nothing has to agree about a layout across the boundary
-/// -- the same reason every other call here takes its arguments this way.
-///
-/// `counter`, `flag` and `enable` are DATA addresses; `vector` is a WORD
-/// address. Those two spaces overlap on this machine, which is why each is
-/// named. Returns 0 and maps nothing if any of them is out of range, if `bit`
-/// is not 0-7, or if `instructions_per_tick` is zero.
-AVR_API int avr_map_timer(AvrCpu* cpu, uint16_t counter, uint16_t flag,
-                          uint16_t enable, uint8_t bit, uint32_t vector,
-                          uint32_t instructions_per_tick);
-
 /// Give the machine a 16-bit timer. Call AFTER `avr_configure`, which resets.
 ///
 /// `registers` is the DATA address of TCCRnA, and the rest of the block --
@@ -65,21 +51,27 @@ AVR_API int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
                             uint32_t compare_b_vector,
                             uint32_t overflow_vector);
 
-/// What `counter` reads. 0 with no timer mapped.
-AVR_API uint8_t avr_timer_count(const AvrCpu* cpu);
-
-/// Give the machine timer 2. Call AFTER `avr_configure`, which drops it.
+/// Give the machine an 8-bit timer. Call AFTER `avr_configure`, which drops
+/// it. One whose counter is already mapped is replaced.
+///
+/// Flat parameters rather than a struct pointer, so the Python binding is
+/// ctypes scalars and nothing has to agree about a layout across the boundary
+/// -- the same reason every other call here takes its arguments this way.
 ///
-/// `counter` to `enable` are DATA addresses, in the order TCNT2, TCCR2A,
-/// TCCR2B, OCR2A, OCR2B, TIFR2 and TIMSK2. The three vectors are WORD
-/// addresses. `prescalers` is instructions per tick for each value of the
-/// clock select bits: 0 where they stop the counter, otherwise a power of two.
+/// `counter` to `enable` are DATA addresses, in the order TCNTn, TCCRnA,
+/// TCCRnB, OCRnA, OCRnB, TIFRn and TIMSKn. The three vectors are WORD
+/// addresses. Those two spaces overlap on this machine, which is why each is
+/// named. `prescalers` is instructions per tick for each value of the clock
+/// select bits: 0 where they stop the counter, otherwise a power of two.
+/// `pad_a_pin` and `pad_a_mask` say where OCnA is read: a PINx and the pad's
+/// bit in it, with a mask of 0 for a pad not wired up. OCnB's are the same.
 /// Returns 0 and maps nothing if any of them is out of range.
 AVR_API int avr_map_compare_timer(
     AvrCpu* cpu, uint16_t counter, uint16_t control_a, uint16_t control_b,
     uint16_t compare_a, uint16_t compare_b, uint16_t flag, uint16_t enable,
     uint32_t compare_a_vector, uint32_t compare_b_vector,
-    uint32_t overflow_vector, const uint16_t prescalers[8]);
+    uint32_t overflow_vector, const uint16_t prescalers[8], uint16_t pad_a_pin,
+    uint8_t pad_a_mask, uint16_t pad_b_pin, uint8_t pad_b_mask);
 
 /// Give the machine a USART. Call AFTER `avr_configure`, which resets.
 ///
diff --git a/core/avr/abi.py b/core/avr/abi.py
index e564b8c2..e6b9504f 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -35,7 +35,7 @@ except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match AVR_ABI_VERSION in abi.h.
-ABI_VERSION = 9
+ABI_VERSION = 10
 
 #: Must match avr::StepResult.
 OK = 0
@@ -107,20 +107,15 @@ _SIGNATURES = {
     "avr_free": ([ctypes.c_void_p], None),
     "avr_reset": ([ctypes.c_void_p], None),
     "avr_configure": ([ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], None),
-    "avr_map_timer": (
-        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
-         ctypes.c_uint8, ctypes.c_uint32, ctypes.c_uint32],
-        ctypes.c_int,
-    ),
     "avr_map_timer16": (
         [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
          ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
         ctypes.c_int,
     ),
-    "avr_timer_count": ([ctypes.c_void_p], ctypes.c_uint8),
     "avr_map_compare_timer": (
         [ctypes.c_void_p] + [ctypes.c_uint16] * 7 + [ctypes.c_uint32] * 3
-        + [ctypes.POINTER(ctypes.c_uint16)],
+        + [ctypes.POINTER(ctypes.c_uint16)]
+        + [ctypes.c_uint16, ctypes.c_uint8] * 2,
         ctypes.c_int,
     ),
     "avr_map_usart": (
@@ -256,36 +251,6 @@ class Cpu:
         """
         self._lib.avr_configure(self._handle, program_words, data_bytes)
 
-    def map_timer(
-        self,
-        *,
-        counter: int,
-        flag: int,
-        enable: int,
-        bit: int,
-        vector: int,
-        instructions_per_tick: int,
-    ) -> None:
-        """Give the machine timer 0. Call after `configure`, which resets.
-
-        Keyword-only, because six integers in a row is six chances to swap two
-        of them and every one would be a plausible address. `counter`, `flag`
-        and `enable` are DATA addresses and `vector` is a WORD address -- the
-        two spaces overlap on this machine, so neither name is a default.
-        """
-        ok = self._lib.avr_map_timer(
-            self._handle, counter, flag, enable, bit, vector,
-            instructions_per_tick,
-        )
-        if not ok:
-            raise AbiError(
-                f"cannot map a timer with counter=0x{counter:04x}, "
-                f"flag=0x{flag:04x}, enable=0x{enable:04x} in "
-                f"{self.data_bytes} bytes of data, bit={bit}, "
-                f"vector=0x{vector:04x} in {self.program_words} words of "
-                f"program, instructions_per_tick={instructions_per_tick}"
-            )
-
     def map_compare_timer(
         self,
         *,
@@ -300,33 +265,45 @@ class Cpu:
         compare_b_vector: int,
         overflow_vector: int,
         prescalers: Sequence[int],
+        pad_a: tuple[int, int] = (0, 0),
+        pad_b: tuple[int, int] = (0, 0),
     ) -> None:
-        """Give the machine timer 2. Call after `configure`, which drops it.
+        """Give the machine an 8-bit timer. Call after `configure`, which
+        drops it; one whose counter is already mapped is replaced.
 
-        `counter` to `enable` are DATA addresses and the vectors are WORD
-        addresses. `prescalers` is instructions per tick for each of the eight
-        values of the clock select bits, 0 where they stop the counter.
-        Keyword-only for the reason `map_timer` is.
+        Keyword-only, because ten integers in a row is ten chances to swap two
+        of them and every one would be a plausible address. `counter` to
+        `enable` are DATA addresses and the vectors are WORD addresses -- the
+        two spaces overlap on this machine, so neither name is a default.
+
+        `prescalers` is instructions per tick for each of the eight values of
+        the clock select bits, 0 where they stop the counter. `pad_a` and
+        `pad_b` are where OCnA and OCnB are read, each a PINx address and the
+        pad's bit mask in it; a mask of 0 is a pad that is not wired up.
         """
         addresses = (counter, control_a, control_b, compare_a, compare_b,
                      flag, enable)
+        pads = (*pad_a, *pad_b)
         vectors = (compare_a_vector, compare_b_vector, overflow_vector)
         # Checked here as well as in C, for the reason `map_port` gives.
-        inside = (all(0 <= address < self.data_bytes for address in addresses)
+        inside = (all(0 <= address < self.data_bytes
+                      for address in (*addresses, pad_a[0], pad_b[0]))
+                  and all(0 <= mask <= 0xFF for mask in (pad_a[1], pad_b[1]))
                   and all(0 <= word < self.program_words for word in vectors)
                   and len(prescalers) == 8
                   and all(0 <= count <= 0xFFFF for count in prescalers))
         if not inside or not self._lib.avr_map_compare_timer(
                 self._handle, *addresses, *vectors,
-                (ctypes.c_uint16 * 8)(*prescalers)):
+                (ctypes.c_uint16 * 8)(*prescalers), *pads):
             raise AbiError(
-                f"cannot map timer 2 with registers "
+                f"cannot map an 8-bit timer with registers "
                 f"{[f'0x{address:04x}' for address in addresses]} in "
                 f"{self.data_bytes} bytes of data, vectors "
                 f"{[f'0x{word:04x}' for word in vectors]} in "
                 f"{self.program_words} words of program, and prescalers "
                 f"{list(prescalers)}, which must be eight, each 0 or a power "
-                f"of two"
+                f"of two, and pads read at 0x{pad_a[0]:04x} mask "
+                f"0x{pad_a[1]:02x} and 0x{pad_b[0]:04x} mask 0x{pad_b[1]:02x}"
             )
 
     def map_timer16(
@@ -344,7 +321,7 @@ class Cpu:
 
         `registers` is the DATA address of TCCRnA, which the rest of the block
         follows. `flag` and `enable` are DATA addresses too, and the vectors
-        are WORD addresses. Keyword-only for the reason `map_timer` is.
+        are WORD addresses. Keyword-only for the reason `map_compare_timer` is.
         """
         # Checked here as well as in C, because ctypes keeps the low 16 bits
         # of an address and C would be asked about a different one.
@@ -373,8 +350,7 @@ class Cpu:
     ) -> None:
         """Give the machine a USART. Call after `configure`, which resets.
 
-        Keyword-only for the reason `map_timer` is: three data addresses in a
-        row are three chances to swap two, and every one would be plausible.
+        Keyword-only for the reason `map_compare_timer` is.
         """
         ok = self._lib.avr_map_usart(
             self._handle, data, status, control, enable_bit, ready_mask
@@ -414,7 +390,7 @@ class Cpu:
         """Give the machine a TWI on an empty bus. Call after `configure`.
 
         TWSR, TWAR, TWDR and TWCR as DATA addresses, and `vector` as a WORD
-        address. Keyword-only for the reason `map_timer` is.
+        address. Keyword-only for the reason `map_compare_timer` is.
         """
         # Checked here as well as in C, for the reason `map_port` gives.
         inside = all(0 <= register < self.data_bytes
@@ -434,7 +410,7 @@ class Cpu:
         """Make PINx read the level on each pin. Call after `configure`.
 
         All three are DATA addresses: PINx, DDRx and PORTx. Keyword-only for
-        the reason `map_timer` is.
+        the reason `map_compare_timer` is.
         """
         # Checked here as well as in C, because ctypes keeps the low 16 bits
         # of an address and C would be asked about a different one.
@@ -483,7 +459,7 @@ class Cpu:
         The registers are DATA addresses and `vector` is a WORD address.
         `write_steps` is how many instructions an erase and write takes, and
         `split_steps` how many either takes alone. The cells survive `reset`.
-        Keyword-only for the reason `map_timer` is.
+        Keyword-only for the reason `map_compare_timer` is.
         """
         # Checked here as well as in C for the reason `map_port` gives.
         inside = (
@@ -507,16 +483,6 @@ class Cpu:
                 f"up to 65536"
             )
 
-    @property
-    def timer_count(self) -> int:
-        """What the counter register reads. 0 with no timer mapped.
-
-        A property beside `sreg` and `sp` rather than a `read_data` of the
-        counter's address, so a test can ask what the timer says without
-        having to know where the board put it.
-        """
-        return int(self._lib.avr_timer_count(self._handle))
-
     @property
     def interrupt_inhibited(self) -> bool:
         """True while `sei` or `reti` is protecting the next instruction.
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index c1a504e0..f4f58bf5 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -72,9 +72,10 @@ Cpu::Cpu() { reset(); }
 void Cpu::reset() {
     pc_ = 0;
     executed_ = 0;
-    timer_ticks_ = 0;
-    counting_down_ = false;
-    count_written_ = false;
+    for (MappedCompareTimer& mapped : compare_timers_) {
+        mapped.counting_down = false;
+        mapped.count_written = false;
+    }
     timer16_state_ = {};
     inhibit_ = false;
     sleeping_ = false;
@@ -110,12 +111,12 @@ void Cpu::configure(uint32_t program_words, uint32_t data_bytes) {
     // flash with 0xFF, arriving here as a word rather than a byte.
     program_.assign(program_words, 0xFFFF);
     data_.assign(data_bytes, 0);
-    // The ports, timers 1 and 2, the TWI and the EEPROM were checked against
-    // the old size, and `data_` is indexed through them without checking again
-    // -- by `reset`, below, too.
+    // The ports, the timers, the TWI and the EEPROM were checked against the
+    // old size, and `data_` is indexed through them without checking again --
+    // by `reset`, below, too.
     ports_.clear();
     has_timer16_ = false;
-    has_compare_timer_ = false;
+    compare_timers_.clear();
     has_twi_ = false;
     cells_.clear();
     list_interrupts();
@@ -141,13 +142,6 @@ bool Cpu::write_program(uint32_t address, uint16_t value) {
 }
 
 bool Cpu::read_data(uint16_t address, uint8_t& out) const {
-    // The counter is computed, never stored. One compare on the read path,
-    // which is the cost of a register that answers something other than what
-    // was last written to it.
-    if (has_timer_ && address == timer_.counter) {
-        out = timer_count();
-        return true;
-    }
     if (has_usart_) {
         // The status register reads back what was written, plus the bits that
         // are always true of a transmitter that has already finished. Storing
@@ -171,7 +165,8 @@ bool Cpu::read_data(uint16_t address, uint8_t& out) const {
             // What an input sees: the driven level, or its pull-up.
             const uint8_t input = static_cast<uint8_t>(
                 (port.levels & port.driven) | (output & ~port.driven));
-            out = static_cast<uint8_t>((output & direction) | (input & ~direction));
+            const uint8_t driven = with_compare_outputs(port.pin, output);
+            out = static_cast<uint8_t>((driven & direction) | (input & ~direction));
             return true;
         }
     }
@@ -217,31 +212,17 @@ bool Cpu::load_data(uint16_t address, uint8_t& out) {
 }
 
 bool Cpu::write_data(uint16_t address, uint8_t value) {
-    // **A write to the counter is refused, and the silicon allows it.**
-    //
-    // Deliberate. This model has nowhere to put the value: the count is
-    // derived from `executed()`, so accepting a write would mean either
-    // ignoring it or carrying an origin nothing has asked for. Ignoring it is
-    // the load-and-report-success failure this repository ranks worst -- a
-    // program that reset TCNT0 to zero would read back an unrelated number and
-    // conclude its own arithmetic was wrong.
-    //
-    // Nothing in `framework-arduino-avr` writes TCNT0; `analogWrite` touches
-    // OCR0A and OCR0B. The day something does, this
-    // faults and names the address, which is the loud answer.
-    if (has_timer_ && address == timer_.counter) {
-        note_fault(address, false);
-        return false;
-    }
-    // Timer 2's count is stored, so it takes the write. The datasheet hides a
-    // compare match on the timer clock that follows one.
-    if (has_compare_timer_ && address == compare_timer_.counter) {
-        count_written_ = true;
-    }
-    // FOC2A and FOC2B are strobes that read as zero, and the two bits below
-    // them are reserved. Only the mode and the clock select are kept.
-    if (has_compare_timer_ && address == compare_timer_.control_b) {
-        value &= 0x0F;
+    for (MappedCompareTimer& mapped : compare_timers_) {
+        // The datasheet hides a compare match on the timer clock that follows
+        // a write to the count.
+        if (address == mapped.map.counter) {
+            mapped.count_written = true;
+        }
+        // FOCnA and FOCnB are strobes that read as zero, and the two bits below
+        // them are reserved. Only the mode and the clock select are kept.
+        if (address == mapped.map.control_b) {
+            value &= 0x0F;
+        }
     }
     if (in_timer16(address)) {
         write_timer16(static_cast<uint16_t>(address - timer16_.registers), value);
@@ -324,61 +305,27 @@ bool Cpu::write_data(uint16_t address, uint8_t value) {
     return true;
 }
 
-// --- timer 0 -----------------------------------------------------------------
-
-bool Cpu::map_timer(const Timer& timer) {
-    // `note_executed` and `pending_interrupt` index `data_` without bounds
-    // checks -- they run on every step and a check there would be paid a
-    // hundred million times to catch a mistake that can only be made once.
-    // So it is caught once, here, and refused rather than trusted.
-    const uint32_t size = static_cast<uint32_t>(data_.size());
-    if (timer.counter >= size || timer.flag >= size || timer.enable >= size ||
-        timer.bit > 7 || timer.instructions_per_tick == 0 ||
-        timer.vector >= program_.size()) {
-        return false;
-    }
-    timer_ = timer;
-    has_timer_ = true;
-    timer_ticks_ = 0;
-    list_interrupts();
-    return true;
-}
-
-uint8_t Cpu::timer_count() const {
-    return static_cast<uint8_t>(executed_ / timer_.instructions_per_tick);
-}
+// --- the clock ---------------------------------------------------------------
 
 void Cpu::note_executed() {
     ++executed_;
-    if (has_compare_timer_) {
+    for (MappedCompareTimer& mapped : compare_timers_) {
         // The prescaler runs freely, so a tick falls where `executed_` is a
         // multiple of it and not that long after the clock was selected.
-        const uint16_t prescaler = compare_timer_prescaler();
+        const uint16_t prescaler = compare_timer_prescaler(mapped.map);
         if (prescaler != 0 && (executed_ & (prescaler - 1u)) == 0) {
-            tick_compare_timer();
+            tick_compare_timer(mapped);
         }
     }
     if (has_timer16_) {
         tick_timer16();
     }
-    if (!has_timer_) {
-        return;
-    }
-    // The overflow flag is set **whether or not the interrupt is enabled**,
-    // because that is what makes `micros()` correct: it reads the flag
-    // directly to notice an overflow that has happened but not yet been
-    // serviced, and adds one to the count itself.
-    const uint64_t now = executed_ / timer_.instructions_per_tick;
-    if ((now >> 8) != (timer_ticks_ >> 8)) {
-        data_[timer_.flag] |= static_cast<uint8_t>(1u << timer_.bit);
-    }
-    timer_ticks_ = now;
 }
 
 // --- timer 1 -----------------------------------------------------------------
 
 bool Cpu::map_timer16(const Timer16& timer) {
-    // Checked once here, for the reason `map_timer` gives.
+    // Checked once here, for the reason `map_compare_timer` gives.
     const uint32_t size = static_cast<uint32_t>(data_.size());
     if (timer.registers + kTimer16Bytes > size || timer.flag >= size ||
         timer.enable >= size) {
@@ -541,13 +488,17 @@ void Cpu::tick_timer16() {
     data_[timer16_.flag] |= raised;
 }
 
-// --- timer 2 -----------------------------------------------------------------
+// --- timers 0 and 2 ----------------------------------------------------------
 
 bool Cpu::map_compare_timer(const CompareTimer& timer) {
-    // Checked once here, for the reason `map_timer` gives.
+    // `note_executed` and `pending_interrupt` index `data_` without bounds
+    // checks -- they run on every step and a check there would be paid a
+    // hundred million times to catch a mistake that can only be made once.
+    // So it is caught once, here, and refused rather than trusted.
     for (uint16_t address :
          {timer.counter, timer.control_a, timer.control_b, timer.compare_a,
-          timer.compare_b, timer.flag, timer.enable}) {
+          timer.compare_b, timer.flag, timer.enable, timer.pad_a.pin,
+          timer.pad_b.pin}) {
         if (address >= data_.size()) {
             return false;
         }
@@ -564,42 +515,83 @@ bool Cpu::map_compare_timer(const CompareTimer& timer) {
             return false;
         }
     }
-    compare_timer_ = timer;
-    has_compare_timer_ = true;
-    counting_down_ = false;
-    count_written_ = false;
+    compare_timers_.erase(
+        std::remove_if(compare_timers_.begin(), compare_timers_.end(),
+                       [&timer](const MappedCompareTimer& mapped) {
+                           return mapped.map.counter == timer.counter;
+                       }),
+        compare_timers_.end());
+    compare_timers_.push_back({timer});
     list_interrupts();
     return true;
 }
 
-uint16_t Cpu::compare_timer_prescaler() const {
-    return compare_timer_.prescalers[data_[compare_timer_.control_b] & 0x07];
+uint16_t Cpu::compare_timer_prescaler(const CompareTimer& timer) const {
+    return timer.prescalers[data_[timer.control_b] & 0x07];
 }
 
-void Cpu::tick_compare_timer() {
-    const CompareTimer& timer = compare_timer_;
+uint8_t Cpu::compare_timer_mode(const CompareTimer& timer) const {
+    return static_cast<uint8_t>((data_[timer.control_a] & 0x03) |
+                                ((data_[timer.control_b] >> 1) & 0x04));
+}
+
+uint8_t Cpu::with_compare_outputs(uint16_t pin, uint8_t output) const {
+    for (const MappedCompareTimer& mapped : compare_timers_) {
+        const CompareTimer& timer = mapped.map;
+        const uint8_t control = data_[timer.control_a];
+        const uint8_t mode = compare_timer_mode(timer);
+        // The PWM modes are the odd ones, and the first of each pair of them
+        // is phase correct.
+        if ((mode & 1) == 0) {
+            continue;
+        }
+        const uint8_t count = data_[timer.counter];
+        // Which side of a match the count is on. A match sets or clears the pad
+        // on the tick that leaves the value, so counting up the matching value
+        // is still before it. Counting down the same rule puts it after, and
+        // the bottom, where the count turns, belongs to the way down.
+        const bool rising = (mode & 2) || (!mapped.counting_down && count != 0);
+        const auto drive = [&](const ComparePad& pad, uint8_t connection,
+                               uint8_t compare) {
+            // Two is non-inverting and three is the same waveform inverted.
+            if (pad.pin != pin || connection < 2) {
+                return;
+            }
+            const bool before_match = rising ? count <= compare : count < compare;
+            const bool high = before_match == (connection == 2);
+            output = static_cast<uint8_t>(high ? output | pad.mask : output & ~pad.mask);
+        };
+        drive(timer.pad_a, control >> 6, data_[timer.compare_a]);
+        drive(timer.pad_b, (control >> 4) & 0x03, data_[timer.compare_b]);
+    }
+    return output;
+}
+
+void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
+    const CompareTimer& timer = mapped.map;
     const uint16_t max = 0xFF;
     const uint16_t compare_a = data_[timer.compare_a];
     uint16_t count = data_[timer.counter];
     uint8_t raised = 0;
 
     // Before the count moves: see `CompareTimer` for why a flag belongs to the
-    // tick that leaves the value. All three go up whether or not the interrupt
-    // is enabled, as timer 0's does.
-    const bool matched_a = !count_written_ && count == compare_a;
+    // tick that leaves the value. All three go up **whether or not the
+    // interrupt is enabled**, because that is what makes `micros()` correct: it
+    // reads the flag directly to notice an overflow that has happened but not
+    // yet been serviced, and adds one to the count itself.
+    const bool matched_a = !mapped.count_written && count == compare_a;
     if (matched_a) {
         raised |= 1u << kCompareABit;
     }
-    if (!count_written_ && count == data_[timer.compare_b]) {
+    if (!mapped.count_written && count == data_[timer.compare_b]) {
         raised |= 1u << kCompareBBit;
     }
-    count_written_ = false;
+    mapped.count_written = false;
 
-    // WGM22:20 as the datasheet's table numbers the modes. OCR2A is TOP in
+    // WGMn2:0 as the datasheet's table numbers the modes. OCRnA is TOP in
     // clear-on-compare (2) and in the second of each PWM pair (5 and 7). Modes
     // 4 and 6 are reserved, and count as normal mode does.
-    const uint8_t mode = static_cast<uint8_t>(
-        (data_[timer.control_a] & 0x03) | ((data_[timer.control_b] >> 1) & 0x04));
+    const uint8_t mode = compare_timer_mode(timer);
     const bool compare_a_is_top = mode == 2 || mode == 5 || mode == 7;
 
     if (mode == 1 || mode == 5) {
@@ -608,21 +600,21 @@ void Cpu::tick_compare_timer() {
         // at 0 goes up and one left above TOP comes down.
         const uint16_t top = compare_a_is_top ? compare_a : max;
         if (count >= top) {
-            counting_down_ = true;
+            mapped.counting_down = true;
         }
         if (count == 0) {
-            counting_down_ = false;
+            mapped.counting_down = false;
             raised |= 1u << kOverflowBit;
         }
-        if (counting_down_) {
+        if (mapped.counting_down) {
             --count;
         } else if (count < top) {
             ++count;
         }
     } else {
-        counting_down_ = false;
-        // It is the match that clears the count at OCR2A, so a count past it,
-        // or one written there, runs on to 0xFF and wraps. Clearing at OCR2A is
+        mapped.counting_down = false;
+        // It is the match that clears the count at OCRnA, so a count past it,
+        // or one written there, runs on to 0xFF and wraps. Clearing at OCRnA is
         // an overflow in fast PWM and not in clear-on-compare.
         const bool wraps = count == max || (compare_a_is_top && matched_a);
         const bool fast_pwm = mode == 3 || mode == 7;
@@ -645,9 +637,6 @@ void Cpu::list_interrupts() {
         const uint8_t mask = static_cast<uint8_t>(1u << bit);
         interrupts_.push_back({flag, mask, enable, mask, vector, true});
     };
-    if (has_timer_) {
-        add_timer_event(timer_.flag, timer_.enable, timer_.bit, timer_.vector);
-    }
     if (has_timer16_) {
         const Timer16& timer = timer16_;
         add_timer_event(timer.flag, timer.enable, kCaptureBit, timer.capture_vector);
@@ -655,8 +644,8 @@ void Cpu::list_interrupts() {
         add_timer_event(timer.flag, timer.enable, kCompareBBit, timer.compare_b_vector);
         add_timer_event(timer.flag, timer.enable, kOverflowBit, timer.overflow_vector);
     }
-    if (has_compare_timer_) {
-        const CompareTimer& timer = compare_timer_;
+    for (const MappedCompareTimer& mapped : compare_timers_) {
+        const CompareTimer& timer = mapped.map;
         add_timer_event(timer.flag, timer.enable, kCompareABit, timer.compare_a_vector);
         add_timer_event(timer.flag, timer.enable, kCompareBBit, timer.compare_b_vector);
         add_timer_event(timer.flag, timer.enable, kOverflowBit, timer.overflow_vector);
@@ -692,8 +681,10 @@ const Interrupt* Cpu::pending_interrupt() const {
 }
 
 bool Cpu::can_be_raised(const Interrupt& source) const {
-    if (has_compare_timer_ && source.flag == compare_timer_.flag) {
-        return compare_timer_prescaler() != 0;
+    for (const MappedCompareTimer& mapped : compare_timers_) {
+        if (source.flag == mapped.map.flag) {
+            return compare_timer_prescaler(mapped.map) != 0;
+        }
     }
     if (has_timer16_ && source.flag == timer16_.flag) {
         // Nothing drives the capture pin, so the capture flag only ever goes
@@ -733,9 +724,9 @@ void Cpu::acknowledge_interrupt(const Interrupt& source) {
 // --- the transmitter ---------------------------------------------------------
 
 bool Cpu::map_usart(const Usart& usart) {
-    // Checked once here rather than on every access, the same trade `map_timer`
-    // makes: `write_data` indexes `data_[usart_.control]` without a bounds
-    // check and is on the path of every store a program makes.
+    // Checked once here rather than on every access, the same trade
+    // `map_compare_timer` makes: `write_data` indexes `data_[usart_.control]`
+    // without a bounds check and is on the path of every store a program makes.
     const uint32_t size = static_cast<uint32_t>(data_.size());
     if (usart.data >= size || usart.status >= size || usart.control >= size ||
         usart.enable_bit > 7) {
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index bcb2c48d..eff76589 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -123,85 +123,78 @@ struct Interrupt {
     bool vector_clears = true;
 };
 
-/// Timer 0: an 8-bit counter in the data space, and its overflow interrupt.
+/// A pad a timer drives when its compare output is connected: OCnA or OCnB.
+struct ComparePad {
+    uint16_t pin = 0;    //< the PINx that reads the pad, as a DATA address
+    uint8_t mask = 0;    //< the pad's bit in it; zero is a pad not wired up
+};
+
+/// An 8-bit timer that a program configures. Timers 0 and 2 are both one.
 ///
-/// It is one struct rather than three calls — a counter, a flag, an
-/// interrupt — because those three are one mechanism. **The flag byte is what
-/// couples them**: the counter sets it on wrap and the interrupt reads it, so
+/// It is one struct rather than a call each for the counter, the flags, the
+/// interrupts and the pads, because those are one mechanism. **The flag byte
+/// is what couples them**: the counter sets it and the interrupt reads it, so
 /// a `map_counter` that did not own the flag could not raise anything and a
 /// `map_interrupt` that did not own the counter could never be raised.
 ///
-/// `webui/boards/rp2040.py` records the same shape from the other side. Its
-/// ALARM registers are deliberately unmapped, because "modelling ALARM0-3
-/// needs an IRQ to deliver, and this core has no exceptions". This core has
-/// them, and `Interrupt` above is this timer's.
-///
-/// ## What it does not model
-///
-/// A prescaler that can be changed, the compare-match interrupts and the PWM
-/// output modes. `TCCR0A` and `TCCR0B` are ordinary
-/// bytes: Arduino's `init()` writes them and the core never reads them, so the
-/// *number* below is what the prescaler means here and the register is not
-/// consulted. That is an approximation and it is stated rather than implied —
-/// a sketch that set a different prescaler would be believed and ignored.
-struct Timer {
-    uint16_t counter = 0;             //< TCNT0, as a DATA address
-    uint16_t flag = 0;                //< TIFR0, holding the overflow flag
-    uint16_t enable = 0;              //< TIMSK0, holding the interrupt enable
-    uint8_t bit = 0;                  //< TOV0 in `flag`; TOIE0 in `enable`
-    uint32_t vector = 0;              //< the handler, as a WORD address
-    uint32_t instructions_per_tick = 1;
-};
-
-/// Timer 2: an 8-bit counter that a program configures, which is what `tone`
-/// needs of it.
-///
-/// Unlike `Timer`, everything it does is read out of its registers as they
-/// stand: the clock select bits pick a prescaler or stop it, the waveform mode
-/// says where it turns, and the count is a byte the program may write.
+/// Everything it does is read out of its registers as they stand: the clock
+/// select bits pick a prescaler or stop it, the waveform mode says where it
+/// turns, and the count is a byte the program may write. Nothing here knows
+/// what Arduino's `init()` puts in them.
 ///
 /// ## A flag is set on the tick that LEAVES the value
 ///
-/// A counter in clear-on-compare mode with OCR2A at 249 holds each value from
+/// A counter in clear-on-compare mode with OCRnA at 249 holds each value from
 /// 0 to 249 for one tick, so its period is 250. The compare flag goes up on
 /// the tick that takes it from 249 back to 0, not the one that brought it to
 /// 249, and the overflow flag works the same way. Raising it on arrival gives
 /// the same period and makes the first interval after a start one tick short.
 ///
+/// ## The pads, and which waveforms they carry
+///
+/// In a PWM mode a pad whose compare output is non-inverting or inverting
+/// reads the level the count and OCRnx make, where its DDRx bit is set. The
+/// level is worked out when the pad is read and never stored, so it cannot
+/// drift from the count. The silicon changes the pad at a match and at the end
+/// of the period and holds it between them. So a program that writes OCRnx,
+/// TCNTn or the mode in the middle of a period, or that never starts the clock,
+/// sees here at once a level the part would reach later or not at all.
+///
 /// ## What it does not model
 ///
-/// - The OC2A and OC2B pins. A sketch that hands one to the timer sees no
-///   waveform on it.
-/// - The OCR2A and OCR2B double buffers. In the PWM modes the silicon holds a
+/// - The other compare outputs: a toggle in any mode, and a set or clear on
+///   match in the modes that are not PWM. Those hold a level from one match to
+///   the next, and a pad given one reads its PORTx.
+/// - The OCRnA and OCRnB double buffers. In the PWM modes the silicon holds a
 ///   new value until the counter reaches TOP or BOTTOM; here it takes effect
 ///   at once.
-/// - ASSR's external clock, GTCCR's prescaler reset, and PRR switching the
-///   timer off. Those registers store what is written, and this timer reads
-///   none of them.
+/// - A clock on the T0 pin, ASSR's external clock, GTCCR's prescaler reset,
+///   and PRR switching the timer off. Those registers store what is written,
+///   and this timer reads none of them.
 struct CompareTimer {
-    uint16_t counter = 0;          //< TCNT2; all seven are DATA addresses
-    uint16_t control_a = 0;        //< TCCR2A: WGM21:20 in bits 1:0
-    uint16_t control_b = 0;        //< TCCR2B: WGM22 in bit 3, CS22:20 in 2:0
-    uint16_t compare_a = 0;        //< OCR2A
-    uint16_t compare_b = 0;        //< OCR2B
-    uint16_t flag = 0;             //< TIFR2
-    uint16_t enable = 0;           //< TIMSK2
+    uint16_t counter = 0;          //< TCNTn; all seven are DATA addresses
+    uint16_t control_a = 0;        //< TCCRnA: WGMn1:0 in 1:0, COMn in 7:4
+    uint16_t control_b = 0;        //< TCCRnB: WGMn2 in bit 3, CSn2:0 in 2:0
+    uint16_t compare_a = 0;        //< OCRnA
+    uint16_t compare_b = 0;        //< OCRnB
+    uint16_t flag = 0;             //< TIFRn
+    uint16_t enable = 0;           //< TIMSKn
     uint32_t compare_a_vector = 0; //< all three are WORD addresses
     uint32_t compare_b_vector = 0;
     uint32_t overflow_vector = 0;
     /// Instructions per tick for each value of the clock select bits: zero
     /// where they stop the counter, otherwise a power of two.
     uint16_t prescalers[8] = {};
+    ComparePad pad_a;              //< OCnA
+    ComparePad pad_b;              //< OCnB
 };
 
 /// A 16-bit timer: the count, the two compare units, and the byte they share.
 ///
-/// ## Why this is not `Timer` with a wider counter
+/// ## Why this is not `CompareTimer` with a wider counter
 ///
-/// Timer 0's count is `executed()` divided down and is never stored, which
-/// holds while nothing writes it and it always wraps at 256. A program writes
-/// this one, chooses where it wraps, and in half its modes makes it count back
-/// down, so here the count is state and each clock moves it.
+/// It has registers the 8-bit timers have not: an input capture that can also
+/// be the top, and the shared byte below. Its compares are double buffered.
 ///
 /// ## The shared byte
 ///
@@ -246,7 +239,7 @@ struct Timer16 {
 };
 
 /// Where a timer's events sit in its flag and enable registers. The first
-/// three are the same for timers 1 and 2, and only timer 1 has the fourth.
+/// three are the same for every timer, and only timer 1 has the fourth.
 constexpr uint8_t kOverflowBit = 0;   //< TOVn, TOIEn
 constexpr uint8_t kCompareABit = 1;   //< OCFnA, OCIEnA
 constexpr uint8_t kCompareBBit = 2;   //< OCFnB, OCIEnB
@@ -254,8 +247,8 @@ constexpr uint8_t kCaptureBit = 5;    //< ICF1, ICIE1
 
 /// A transmitter: somewhere for a program's bytes to go.
 ///
-/// One struct and one call, for the reason `Timer` gives above -- the data
-/// register, the status register and the enable are one peripheral, and a
+/// One struct and one call, for the reason `CompareTimer` gives above -- the
+/// data register, the status register and the enable are one peripheral, and a
 /// mapping that owned only one of them could not answer for the others.
 ///
 /// ## The whole model is "transmission finishes before the next instruction"
@@ -294,9 +287,10 @@ struct Usart {
 /// ## The level on the pin, not a byte of storage
 ///
 /// PINx is not a latch a program writes. It is what the pad is at: the port's
-/// own PORTx bit where DDRx makes it an output, and whatever is wired to the
-/// pin where it does not. An input with nothing wired to it reads high if its
-/// pull-up is on, which on this part is PORTx set while DDRx is clear.
+/// own PORTx bit, or the timer's level on a pad a timer drives, where DDRx
+/// makes it an output, and whatever is wired to the pin where it does not. An
+/// input with nothing wired to it reads high if its pull-up is on, which on this
+/// part is PORTx set while DDRx is clear.
 ///
 /// **An input with neither reads low, and the silicon does not promise that.**
 /// A floating pin reads noise. Zero is this repository's answer because
@@ -308,8 +302,9 @@ struct Usart {
 ///
 /// ## What is not modelled
 ///
-/// - A pad that a timer or the USART has taken over still reads its PORTx and
-///   DDRx here. TXD reads as the port left it, not as the byte going out.
+/// - A pad that timer 1 or the USART has taken over still reads its PORTx and
+///   DDRx here. TXD reads as the port left it, not as the byte going out. The
+///   8-bit timers' pads read their waveform: see `CompareTimer`.
 /// - MCUCR's PUD bit, which turns every pull-up off at once.
 /// - The synchronizer, which makes a pin read one clock after it changed.
 /// - DIDR0 and DIDR1, which make the PINx bits of the analog pads they name
@@ -473,24 +468,13 @@ public:
 
     // --- the timers, and the interrupts they raise ------------------------
 
-    /// Give this machine timer 0. Call after `configure`, which resets.
-    ///
-    /// Returns false and maps nothing if any address is outside the sized
-    /// space, the bit is not a bit, the tick is zero, or the vector is outside
-    /// program memory. Checked here because the step path indexes `data_`
-    /// without bounds checks and cannot afford to.
-    bool map_timer(const Timer& timer);
-
-    bool has_timer() const { return has_timer_; }
-
-    /// What `TCNT0` reads: retired instructions divided by the tick, low eight
-    /// bits. Computed rather than stored, so it cannot drift from `executed()`.
-    uint8_t timer_count() const;
-
-    /// Give this machine timer 2. Call after `configure`, which drops it.
+    /// Give this machine an 8-bit timer. Call after `configure`, which drops
+    /// them. Mapping one whose counter is already mapped replaces it.
     ///
     /// Returns false and maps nothing if any address or vector is outside its
-    /// space, or a prescaler is neither zero nor a power of two.
+    /// space, or a prescaler is neither zero nor a power of two. Checked here
+    /// because the step path indexes `data_` without bounds checks and cannot
+    /// afford to.
     bool map_compare_timer(const CompareTimer& timer);
 
     /// Give this machine timer 1. Call after `configure`, which drops it.
@@ -535,8 +519,8 @@ public:
     /// Give this machine a USART. Call after `configure`, which resets.
     ///
     /// Returns false and maps nothing if any address is outside the sized
-    /// space or the enable bit is not a bit -- same contract as `map_timer`
-    /// and for the same reason.
+    /// space or the enable bit is not a bit -- same contract as
+    /// `map_compare_timer` and for the same reason.
     bool map_usart(const Usart& usart);
 
     bool has_usart() const { return has_usart_; }
@@ -617,20 +601,16 @@ private:
     uint32_t pc_ = 0;
     uint64_t executed_ = 0;
 
-    Timer timer_;
-    bool has_timer_ = false;
-    /// The counter's last value, so a wrap can be seen. `executed_` rises by
-    /// one per step and the tick divides it, so at most one wrap can happen
-    /// between two observations — which is why comparing the high bits is
-    /// enough and no modular arithmetic is needed.
-    uint64_t timer_ticks_ = 0;
-
-    CompareTimer compare_timer_;
-    bool has_compare_timer_ = false;
-    /// Counting down, in the two phase correct modes.
-    bool counting_down_ = false;
-    /// The program has just written the count, which hides the next compare.
-    bool count_written_ = false;
+    /// A `CompareTimer`, and what it holds that `data_` does not.
+    struct MappedCompareTimer {
+        CompareTimer map;
+        /// Counting down, in the two phase correct modes.
+        bool counting_down = false;
+        /// The program has just written the count, which hides the next
+        /// compare.
+        bool count_written = false;
+    };
+    std::vector<MappedCompareTimer> compare_timers_;
 
     Timer16 timer16_;
     bool has_timer16_ = false;
@@ -658,10 +638,15 @@ private:
 
     /// Rebuild `interrupts_` from the peripherals that are mapped.
     void list_interrupts();
-    /// Instructions per tick of timer 2 as its clock select bits stand; zero
-    /// when they stop it.
-    uint16_t compare_timer_prescaler() const;
-    void tick_compare_timer();
+    /// Instructions per tick as the timer's clock select bits stand; zero when
+    /// they stop it.
+    uint16_t compare_timer_prescaler(const CompareTimer& timer) const;
+    /// WGMn2:0, as the datasheet's table numbers the modes.
+    uint8_t compare_timer_mode(const CompareTimer& timer) const;
+    void tick_compare_timer(MappedCompareTimer& mapped);
+    /// `output`, a port's PORTx, with the bits of the pads the 8-bit timers
+    /// are driving replaced by the levels they drive.
+    uint8_t with_compare_outputs(uint16_t pin, uint8_t output) const;
 
     bool in_timer16(uint16_t address) const;
     /// Instructions per count of timer 1; zero when its clock is stopped.
diff --git a/tests/avr/arduino/pwm_read.cpp b/tests/avr/arduino/pwm_read.cpp
new file mode 100644
index 00000000..6e7f2445
--- /dev/null
+++ b/tests/avr/arduino/pwm_read.cpp
@@ -0,0 +1,31 @@
+// OpenHardware — a sketch that watches its own `analogWrite`.
+//
+// SPDX-License-Identifier: MIT
+// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+//
+// One look at the pad for each count of timer 0, over one whole period. It
+// reads PIND and does not call `digitalRead`, because Arduino's turns the PWM
+// off before it reads. The answer goes in the two spare registers GPIOR1 and
+// GPIOR2, low byte first.
+
+#include <Arduino.h>
+
+void setup() {
+    pinMode(13, OUTPUT);
+    analogWrite(6, 128);
+
+    uint16_t high = 0;
+    uint8_t count = 0;
+    do {
+        while (TCNT0 != count) {}
+        if (PIND & _BV(PIND6)) {
+            ++high;
+        }
+    } while (++count != 0);
+
+    GPIOR1 = high & 0xFF;
+    GPIOR2 = high >> 8;
+    digitalWrite(13, HIGH);
+}
+
+void loop() {}
diff --git a/tests/avr/test_arduino_sketch.py b/tests/avr/test_arduino_sketch.py
index 90724009..87295167 100644
--- a/tests/avr/test_arduino_sketch.py
+++ b/tests/avr/test_arduino_sketch.py
@@ -774,8 +774,9 @@ def test_a_pwm_pad_reports_unknown_rather_than_the_level_port_holds(pwm_sketch):
     `low` about a pin carrying a square wave, which is the confident-wrong
     class this repository ranks below a loud one.
 
-    **`unknown` and not a duty cycle.** `core/avr` models no PWM; the four
-    states already have the word for what this model cannot say.
+    **`unknown` and not a level.** `PINx` has the level of this instant, but
+    one sample of a square wave would show a steady `high` or `low` the pad
+    does not have.
 
     `7` is asserted beside it so that this stays a *per-pad* fact: the honest
     answer is still available on the same port and the same byte, so a
@@ -786,8 +787,8 @@ def test_a_pwm_pad_reports_unknown_rather_than_the_level_port_holds(pwm_sketch):
     state = levels(image)
     assert state["7"] == "high", "PD7 is driven by PORTD and answers"
     assert state["3"] == "unknown", (
-        "PD3 is driven by timer 2's compare output and this model does not "
-        "count it, so the level PORTD holds is not what the pin is doing"
+        "PD3 is driven by timer 2's compare output, a square wave, so neither "
+        "the bit PORTD holds nor one sample of the pad says what it is doing"
     )
 
 
diff --git a/tests/avr/test_compare_output.py b/tests/avr/test_compare_output.py
new file mode 100644
index 00000000..f7be7b01
--- /dev/null
+++ b/tests/avr/test_compare_output.py
@@ -0,0 +1,283 @@
+# OpenHardware — timers 0 and 2 driving their pads (OH-449).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# `analogWrite` hands a pad to a timer, and `PINx` then reads the waveform the
+# timer makes there. The numbers are the datasheet's: a fast PWM pad is high for
+# OCRnx + 1 counts of 256, and a phase-correct one for 2 * OCRnx of 510.
+#
+# Every test of a waveform runs with the pad's PORTx bit clear and set, because
+# `PINx` used to read that bit and either value alone could be right by luck.
+
+import importlib.util
+import pathlib
+import typing
+
+import pytest
+
+from core.avr import abi
+from webui import api
+from webui.boards import atmega328p as board
+
+TESTS = pathlib.Path(__file__).resolve().parent
+
+SREG = 0x5F
+I_FLAG = 1 << 7
+SMCR = 0x53
+SLEEP_ENABLE = 1 << 0        # SM2:0 zero beside it, which is idle mode
+GPIOR1, GPIOR2 = 0x4A, 0x4B   # `iom328p.h`, for the compiled sketch
+
+RETI = 0x9518
+SLEEP = 0x9588
+HERE = 0xCFFF                # rjmp to itself: one instruction, for ever
+
+#: Where the program under test starts, clear of the vectors.
+MAIN = 0x100
+
+#: The bits of TIFR0 and TIMSK0: the overflow and the two compare matches.
+OVERFLOW, COMPARE_A, COMPARE_B = 1 << 0, 1 << 1, 1 << 2
+
+#: The waveform modes, as (WGMn1:0 in TCCRnA, WGMn2 in TCCRnB).
+NORMAL = (0, 0)
+PHASE_CORRECT = (1, 0)
+CTC = (2, 0)
+FAST = (3, 0)
+PHASE_CORRECT_TO_OCRA = (1, 1 << 3)
+FAST_TO_OCRA = (3, 1 << 3)
+
+#: COMnx1:0 for a pad cleared on the match counting up, and for its inverse.
+CLEAR, SET = 0b10, 0b11
+
+#: Clock select 1, which is one count for each instruction in both timers.
+EVERY_INSTRUCTION = 1
+
+
+class Pad(typing.NamedTuple):
+    """A pad and the registers of the timer that drives it."""
+    label: str
+    control_a: int
+    control_b: int
+    counter: int
+    compare_a: int
+    compare: int
+    com_shift: int
+
+
+TIMER0 = (board.TCCR0A, board.TCCR0B, board.TCNT0, board.OCR0A)
+TIMER2 = (board.TCCR2A, board.TCCR2B, board.TCNT2, board.OCR2A)
+PADS = (
+    Pad("6", *TIMER0, board.OCR0A, 6),
+    Pad("5", *TIMER0, board.OCR0B, 4),
+    Pad("11", *TIMER2, board.OCR2A, 6),
+    Pad("3", *TIMER2, board.OCR2B, 4),
+)
+
+
+@pytest.fixture
+def uno(cpu):
+    board.install(cpu)
+    return cpu
+
+
+def run(cpu, steps: int) -> None:
+    for _ in range(steps):
+        cpu.step()
+
+
+def read_pad(cpu, label: str) -> int:
+    port, bit = board.HEADER[label]
+    return cpu.read_data(board.PORTS[port][0]) >> bit & 1
+
+
+def start(cpu, pad: Pad, mode=FAST, com=CLEAR, compare=128, *, top=None,
+          port=0, output=True, clock=EVERY_INSTRUCTION) -> None:
+    """Reset, then a loop at `MAIN` and `pad` given to its timer, which starts
+    at zero with this call. `port` is the pad's PORTx bit."""
+    cpu.reset()
+    cpu.write_program(MAIN, HERE)
+    cpu.pc = MAIN
+    letter, bit = board.HEADER[pad.label]
+    _, direction, latch = board.PORTS[letter]
+    cpu.write_data(direction, output << bit)
+    cpu.write_data(latch, port << bit)
+    if top is not None:
+        cpu.write_data(pad.compare_a, top)
+    cpu.write_data(pad.compare, compare)
+    cpu.write_data(pad.control_a, com << pad.com_shift | mode[0])
+    cpu.write_data(pad.control_b, mode[1] | clock)
+
+
+def levels(cpu, pad: Pad, steps: int) -> list[int]:
+    """The pad's level now, and after each of the next `steps - 1`."""
+    seen = []
+    for _ in range(steps):
+        seen.append(read_pad(cpu, pad.label))
+        cpu.step()
+    return seen
+
+
+def expect(cpu, pad: Pad, waveform: list[int], **setup) -> None:
+    """`waveform` for two whole periods, whatever PORTx says, and its inverse
+    from the other compare output."""
+    for port in (0, 1):
+        for com in (CLEAR, SET):
+            start(cpu, pad, com=com, port=port, **setup)
+            wanted = [level ^ (com == SET) for level in waveform]
+            assert levels(cpu, pad, 2 * len(waveform)) == 2 * wanted, (
+                pad.label, com, port, setup)
+
+
+# --- timer 0's clock ---------------------------------------------------------
+
+
+def test_timer_0_counts_at_the_clock_the_program_selects(uno):
+    """Selects 6 and 7 are the T0 pin, which nothing here drives."""
+    for select, prescaler in enumerate((0, 1, 8, 64, 256, 1024, 0, 0)):
+        start(uno, PADS[0], NORMAL, com=0, clock=select)
+        run(uno, 3 * 1024)
+        wanted = 3 * 1024 // prescaler & 0xFF if prescaler else 0
+        assert uno.read_data(board.TCNT0) == wanted, f"clock select {select}"
+        run(uno, (prescaler or 1024) - 1)
+        assert uno.read_data(board.TCNT0) == wanted, "a tick came early"
+
+
+def test_a_stopped_timer_0_holds_the_count_written_to_it(uno):
+    start(uno, PADS[0], NORMAL, com=0, clock=0)
+    uno.write_data(board.TCNT0, 77)
+    run(uno, 1024)
+    assert uno.read_data(board.TCNT0) == 77
+
+
+def test_a_stopped_timer_0_ends_no_idle_sleep_and_a_running_one_does(uno):
+    for clock in (0, EVERY_INSTRUCTION):
+        start(uno, PADS[0], NORMAL, com=0, clock=clock)
+        uno.write_program(MAIN, SLEEP)
+        uno.write_data(board.TIMSK0, 1 << board.TOV0)
+        uno.write_data(SMCR, SLEEP_ENABLE)
+        uno.write_data(SREG, I_FLAG)
+        if clock:
+            uno.step()
+            assert uno.pc == MAIN + 1
+        else:
+            with pytest.raises(abi.Unimplemented, match="0x9588"):
+                uno.step()
+
+
+def test_timer_0_takes_its_two_compare_vectors(uno):
+    """`TIMER0_COMPA_vect _VECTOR(14)` and `TIMER0_COMPB_vect _VECTOR(15)`, two
+    words each, on the tick that leaves the value, and the count starting again
+    at OCR0A."""
+    for enable, vector in ((COMPARE_A, 28), (COMPARE_B, 30)):
+        start(uno, PADS[0], CTC, com=0, compare=9)
+        uno.write_data(board.OCR0B, 9)
+        uno.write_program(vector, RETI)
+        uno.write_data(board.TIMSK0, enable)
+        uno.write_data(SREG, I_FLAG)
+        run(uno, 10)
+        assert uno.pc == MAIN
+        assert uno.read_data(board.TCNT0) == 0
+        assert uno.read_data(board.TIFR0) == COMPARE_A | COMPARE_B
+        run(uno, 1)
+        assert uno.pc == vector
+        assert uno.read_data(board.TIFR0) == (COMPARE_A | COMPARE_B) ^ enable
+
+
+# --- the waveforms -----------------------------------------------------------
+
+
+def test_fast_pwm_is_high_for_the_match_and_everything_under_it(uno):
+    """`analogWrite(6, 128)` leaves the first case, 129 counts of 256."""
+    for pad in PADS:
+        for compare in (128, 0, 1, 254, 255):
+            high = compare + 1
+            expect(uno, pad, [1] * high + [0] * (256 - high), mode=FAST,
+                   compare=compare)
+
+
+def test_phase_correct_pwm_is_high_round_the_bottom_and_steady_at_the_ends(uno):
+    """Up to 255 and back in 510 counts. The pad falls on the match going up
+    and rises on the one coming down, and 0 and 255 have neither."""
+    for pad in PADS:
+        for compare in (128, 0, 1, 254, 255):
+            # Counts 0 to `compare`, then all of the way up and down above it.
+            # The rest of the way down is one count shorter: 0 was the first.
+            above = 2 * (255 - compare)
+            waveform = ([1] * (compare + 1) + [0] * above
+                        + [1] * (compare - 1) if compare else [0] * 510)
+            assert len(waveform) == 510 and sum(waveform) == 2 * compare
+            expect(uno, pad, waveform, mode=PHASE_CORRECT, compare=compare)
+
+
+def test_the_b_pads_follow_a_period_that_ends_at_the_a_register(uno):
+    """Modes 7 and 5, whose TOP is OCRnA."""
+    for pad in PADS:
+        if pad.compare == pad.compare_a:
+            continue
+        expect(uno, pad, [1] * 51 + [0] * 50, mode=FAST_TO_OCRA, compare=50,
+               top=100)
+        expect(uno, pad, [1] * 51 + [0] * 100 + [1] * 49,
+               mode=PHASE_CORRECT_TO_OCRA, compare=50, top=100)
+        expect(uno, pad, [1] * 200, mode=PHASE_CORRECT_TO_OCRA, compare=100,
+               top=100)
+
+
+def test_the_timer_drives_its_own_pad_and_no_other(uno):
+    """Each pad alone, with every other pad of the header an output held high
+    by its port."""
+    for pad in PADS:
+        start(uno, pad, com=SET)                 # low for the first 129 counts
+        for _, direction, latch in board.PORTS.values():
+            uno.write_data(direction, 0xFF)
+            uno.write_data(latch, 0xFF)
+        low = [label for label in board.HEADER if not read_pad(uno, label)]
+        assert low == [pad.label]
+
+
+# --- when the pad is the port's ----------------------------------------------
+
+
+def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
+    """COM 0 is a pad left to the port. The others are the compare outputs
+    `core/avr/cpu.h` lists as not modelled. Fails if `with_compare_outputs`
+    takes COM 1 for a PWM output, or drops its test of the mode."""
+    for pad in PADS:
+        for mode, com in ((FAST, 0), (PHASE_CORRECT, 0), (FAST_TO_OCRA, 1),
+                          (NORMAL, CLEAR), (NORMAL, SET), (CTC, CLEAR)):
+            for port in (0, 1):
+                start(uno, pad, mode, com, port=port, top=200)
+                assert levels(uno, pad, 520) == [port] * 520, (pad, mode, com)
+
+
+def test_a_pad_that_is_an_input_reads_the_wire_and_not_the_timer(uno):
+    """DDRx gates the compare output, as it does the port's: with it clear the
+    pad reads what drives it, or its pull-up. Fails if the read of `PINx`
+    leaves the direction out of the compare output."""
+    for pad in PADS:
+        for com in (CLEAR, SET):
+            for port in (0, 1):
+                start(uno, pad, com=com, port=port, output=False)
+                assert levels(uno, pad, 256) == [port] * 256, "the pull-up"
+                for wire in (0, 1):
+                    board.drive_gpio(uno, {board.HEADER[pad.label]: wire})
+                    assert levels(uno, pad, 256) == [wire] * 256, "the wire"
+                board.drive_gpio(uno, {})
+
+
+# --- a compiled sketch -------------------------------------------------------
+
+
+def test_a_compiled_sketch_sees_its_own_analogwrite_go_up_and_down():
+    """`pwm_read.cpp` looks at PIND once for each count of a period, so this is
+    the pad as a program has it: 129 looks of 256 find it high."""
+    spec = importlib.util.spec_from_file_location(
+        "arduino_sketch_build", TESTS / "test_arduino_sketch.py")
+    build = importlib.util.module_from_spec(spec)
+    spec.loader.exec_module(build)
+    image, _ = build.compile_sketch(TESTS / "arduino" / "pwm_read.cpp",
+                                    ("wiring_analog.c",))
+    with api.load_firmware("Arduino Uno", image, base=0) as session:
+        cpu = session.cpu
+        run(cpu, 50_000)
+        assert board.pin_states(cpu)["13"] == "high", "the sketch never finished"
+        assert cpu.read_data(GPIOR1) | cpu.read_data(GPIOR2) << 8 == 129
diff --git a/tests/avr/test_datasheet_edges.py b/tests/avr/test_datasheet_edges.py
index 732a3129..28dd1e8b 100644
--- a/tests/avr/test_datasheet_edges.py
+++ b/tests/avr/test_datasheet_edges.py
@@ -297,8 +297,9 @@ def test_wdr_break_and_a_disabled_sleep_only_move_the_pc(cpu):
 def asleep_soon(cpu, smcr: int = SE, timsk: int = 1 << board.TOV0,
                 sreg: int = 0x80) -> None:
     """A board whose word 0 is `sleep`, word 1 `inc r16`, and whose timer 0
-    handler is a bare `reti`."""
+    counts at clock / 64 and has a bare `reti` for a handler."""
     board.install(cpu)
+    cpu.write_data(board.TCCR0B, 0b011)
     cpu.write_program(0, SLEEP)
     cpu.write_program(1, INC_R16)
     cpu.write_program(board.TIMER0_OVF_VECTOR, RETI)
diff --git a/tests/avr/test_eeprom.py b/tests/avr/test_eeprom.py
index 65b344a2..e28f389a 100644
--- a/tests/avr/test_eeprom.py
+++ b/tests/avr/test_eeprom.py
@@ -247,6 +247,7 @@ def enable(cpu, *, eeprom: bool, timer: bool) -> None:
     """Interrupts on, and an overflow waiting whether it is enabled or not."""
     cpu.write_data(board.EECR, EERIE if eeprom else 0)
     cpu.write_data(board.TIMSK0, 1 << board.TOV0 if timer else 0)
+    cpu.write_data(board.TCCR0B, 1)  # one count an instruction
     while not cpu.read_data(board.TIFR0) & 1 << board.TOV0:
         run(cpu, NOP)
     cpu.write_data(SREG, 0x80)
diff --git a/tests/avr/test_ports.py b/tests/avr/test_ports.py
index d732b614..cb401397 100644
--- a/tests/avr/test_ports.py
+++ b/tests/avr/test_ports.py
@@ -158,5 +158,5 @@ def test_mapping_again_or_resizing_forgets_what_was_wired(port):
 
 
 def test_the_binding_and_the_library_agree_on_the_version(cpu):
-    assert abi.ABI_VERSION == 9
-    assert cpu._lib.avr_abi_version() == 9
+    assert abi.ABI_VERSION == 10
+    assert cpu._lib.avr_abi_version() == 10
diff --git a/tests/avr/test_timer.py b/tests/avr/test_timer.py
index fbf8d82e..4be79abf 100644
--- a/tests/avr/test_timer.py
+++ b/tests/avr/test_timer.py
@@ -33,7 +33,6 @@
 
 import pytest
 
-from core.avr import abi
 from webui.boards import atmega328p as board
 
 #: One overflow: 256 counter ticks at 64 retired instructions each.
@@ -50,6 +49,9 @@ RETI = 0x9518
 SBI = 0x9A00
 CBI = 0x9800
 
+#: CS02:CS00 for clock / 64, `board.INSTRUCTIONS_PER_TICK`.
+CLOCK_64 = 0b011
+
 TOV0 = 1 << board.TOV0
 TOIE0 = 1 << board.TOIE0
 I_FLAG = 1 << 7
@@ -63,13 +65,15 @@ SPIN_WORDS = board.TIMER0_OVF_VECTOR
 
 @pytest.fixture
 def uno(cpu):
-    """The `cpu` fixture with the board installed, which is what maps a timer.
+    """The `cpu` fixture with the board installed, which is what maps a timer,
+    and clock / 64 selected, which is what Arduino's `init()` does.
 
     `conftest.py`'s fixture calls `configure` alone: the core ships without a
     timer and only a board description gives it one, which is the boundary
     `webui/boards/atmega328p.py` exists to hold.
     """
     board.install(cpu)
+    cpu.write_data(board.TCCR0B, CLOCK_64)
     return cpu
 
 
@@ -103,7 +107,7 @@ def arm(cpu) -> None:
 
 
 def test_the_counter_advances_with_retired_instructions(uno):
-    """TCNT0 is not a stored byte. It is `executed() / 64`, low eight bits."""
+    """One count for every 64 of them, at the clock Arduino chooses."""
     spin(uno)
     for _ in range(board.INSTRUCTIONS_PER_TICK * 3):
         uno.step()
@@ -128,15 +132,6 @@ def test_the_counter_is_eight_bits_and_wraps(uno):
     assert uno.read_data(board.TCNT0) == 2
 
 
-def test_the_property_and_the_register_agree(uno):
-    """`cpu.timer_count` and a data read of TCNT0 are the same number reached
-    two ways, and a test that used only one would not notice the other."""
-    spin(uno)
-    for _ in range(board.INSTRUCTIONS_PER_TICK * 5):
-        uno.step()
-    assert uno.timer_count == uno.read_data(board.TCNT0) == 5
-
-
 def test_the_overflow_flag_is_clear_before_the_wrap(uno):
     """So `test_the_overflow_flag_is_set_with_the_interrupt_disabled` cannot
     pass on a flag that is simply always set."""
@@ -172,37 +167,14 @@ def test_writing_zero_to_the_flag_leaves_it_alone(uno):
     assert uno.read_data(board.TIFR0) & TOV0
 
 
-def test_writing_the_counter_is_refused_rather_than_dropped(uno):
-    """The silicon allows a write to TCNT0 and this model cannot honour one,
-    because the count is derived from `executed()`.
-
-    Refusing is the loud answer. Accepting and ignoring would let a program
-    reset the counter, read back an unrelated number, and conclude its own
-    arithmetic was wrong -- the load-and-report-success failure this repository
-    ranks worst. See `core/avr/cpu.cc`.
-    """
-    with pytest.raises(abi.MemoryFault) as caught:
-        uno.write_data(board.TCNT0, 0)
-    assert "0x0046" in str(caught.value)
-
-
-def test_a_timer_outside_the_data_space_is_refused_with_its_numbers(uno):
-    """The step path indexes data memory without bounds checks, so the check
-    happens once at mapping time -- and the message says which value was
-    wrong, not merely that one was."""
-    with pytest.raises(abi.AbiError) as caught:
-        uno.map_timer(counter=board.TCNT0, flag=0xFFFF, enable=board.TIMSK0,
-                      bit=0, vector=board.TIMER0_OVF_VECTOR,
-                      instructions_per_tick=64)
-    assert "0xffff" in str(caught.value)
-
-
-def test_a_zero_tick_is_refused_rather_than_dividing_by_it(uno):
-    """`timer_count` divides by this. Nothing else needs saying."""
-    with pytest.raises(abi.AbiError):
-        uno.map_timer(counter=board.TCNT0, flag=board.TIFR0,
-                      enable=board.TIMSK0, bit=0,
-                      vector=board.TIMER0_OVF_VECTOR, instructions_per_tick=0)
+def test_the_counter_goes_on_from_what_is_written_to_it(uno):
+    """A sketch that resets TCNT0 to time something counts from there."""
+    spin(uno)
+    uno.write_data(board.TCNT0, 200)
+    assert uno.read_data(board.TCNT0) == 200
+    for _ in range(board.INSTRUCTIONS_PER_TICK * 3):
+        uno.step()
+    assert uno.read_data(board.TCNT0) == 203
 
 
 def test_sbi_and_cbi_clear_only_the_flag_they_name(uno):
diff --git a/tests/avr/test_timer1.py b/tests/avr/test_timer1.py
index c2265cdd..9b096b9a 100644
--- a/tests/avr/test_timer1.py
+++ b/tests/avr/test_timer1.py
@@ -481,6 +481,7 @@ def test_the_vectors_are_taken_lowest_first_and_before_timer_0(uno):
     for vector in vectors:
         uno.write_program(vector, RETI)
     # Timer 0 overflows first and stays pending behind a clear I.
+    uno.write_data(board.TCCR0B, 0b011)          # clock / 64
     run(uno, 256 * board.INSTRUCTIONS_PER_TICK)
     start(uno, 0, count=0xFFFD, OCR1A=0xFFFE, OCR1B=0xFFFF)
     run(uno, 3)
diff --git a/tests/avr/test_timer2.py b/tests/avr/test_timer2.py
index da69ab7a..15d86072 100644
--- a/tests/avr/test_timer2.py
+++ b/tests/avr/test_timer2.py
@@ -272,6 +272,7 @@ def test_each_event_takes_its_own_vector_and_clears_only_its_own_flag(uno):
 def both_pending(cpu) -> None:
     """Timer 0's overflow and timer 2's compare, both pending and enabled."""
     start(cpu, CTC, clock=EVERY_64, ocr2a=9)
+    cpu.write_data(board.TCCR0B, 0b011)          # timer 0 at clock / 64
     cpu.write_program(board.TIMER2_COMPA_VECTOR, RETI)
     cpu.write_program(board.TIMER0_OVF_VECTOR, RETI)
     run(cpu, 256 * board.INSTRUCTIONS_PER_TICK)
@@ -379,13 +380,26 @@ def test_a_mapping_that_does_not_fit_is_refused_and_the_old_one_stays(uno):
     bad += [dict(prescalers=value) for value in (
         (0, 1, 8, 32, 64, 128, 256), (0, 1, 8, 32, 64, 128, 256, 1000),
         (0, 1, 8, 32, 64, 128, 256, 0x10000), (0, 1, 8, 32, 64, 128, 256, -1))]
+    bad += [{pad: value} for pad in ("pad_a", "pad_b")
+            for value in ((uno.data_bytes, 1), (board.PINB + 0x10000, 1),
+                          (board.PINB, 0x100))]
     for changed in bad:
-        with pytest.raises(abi.AbiError, match="timer 2"):
+        with pytest.raises(abi.AbiError, match="8-bit timer"):
             uno.map_compare_timer(**mapping(**changed))
     start(uno)
     assert counts(uno, 2) == [1, 2]
 
 
+def test_the_core_refuses_a_pad_outside_the_data_space_by_itself(uno,
+                                                                 monkeypatch):
+    """`abi.py` checks first, so the core is asked with that check made blind."""
+    outside = uno.data_bytes
+    monkeypatch.setattr(abi.Cpu, "data_bytes", 0x10000)
+    for pad in ("pad_a", "pad_b"):
+        with pytest.raises(abi.AbiError, match="8-bit timer"):
+            uno.map_compare_timer(**mapping(**{pad: (outside, 1)}))
+
+
 def test_mapping_again_moves_the_vector(uno):
     uno.map_compare_timer(**mapping(compare_a_vector=40))
     start(uno, CTC, ocr2a=9)
diff --git a/tests/avr/test_twi.py b/tests/avr/test_twi.py
index 63a6e1bd..5434e4a2 100644
--- a/tests/avr/test_twi.py
+++ b/tests/avr/test_twi.py
@@ -22,6 +22,7 @@ TWIE, TWEN, TWWC, TWSTO, TWSTA, TWEA, TWINT = (
 
 #: Timer 0 of the same part, which shares the interrupt logic.
 TIFR0, TIMSK0, TCNT0 = 0x35, 0x6E, 0x46
+TCCR0A, TCCR0B, OCR0A, OCR0B = 0x44, 0x45, 0x47, 0x48
 TIMER_VECTOR = 32
 
 SREG, SMCR = 0x5F, 0x53
@@ -59,8 +60,12 @@ def address(cpu, byte: int) -> tuple[bool, int]:
 def overflow_timer_0(cpu, vector: int) -> None:
     """Map timer 0 with its interrupt on, and run it until it overflows. In
     step with the counter: one instruction to a tick."""
-    cpu.map_timer(counter=TCNT0, flag=TIFR0, enable=TIMSK0, bit=0,
-                  instructions_per_tick=1, vector=vector)
+    cpu.map_compare_timer(
+        counter=TCNT0, control_a=TCCR0A, control_b=TCCR0B, compare_a=OCR0A,
+        compare_b=OCR0B, flag=TIFR0, enable=TIMSK0, compare_a_vector=28,
+        compare_b_vector=30, overflow_vector=vector,
+        prescalers=(0, 1, 8, 64, 256, 1024, 0, 0))
+    cpu.write_data(TCCR0B, 1)
     cpu.write_data(TIMSK0, 1)
     cpu.pc = 0
     for _ in range(256):
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index acff9049..ab432e82 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -55,31 +55,35 @@ pins added nine constants and no mapping at all, because `DDRC`, `PORTC`,
 is quoted beside them. A board on either Arm part would have needed the
 registers built first.
 
-**A few peripherals are the exception.** `TCNT0` cannot be a stored byte -- it
-has to answer something different each time it is read, or `delay()` never
-returns. OH-59 measured that: with the instruction set
+**A few peripherals are the exception.** `TCNT0` has to count, or `delay()`
+never returns. OH-59 measured that: with the instruction set
 complete, a stock Arduino Blink reached `loop()`, drove PB5 high, and then
-spun in `micros()` forever. So `core/avr` grew a counter and the one interrupt
-it raises, and this file is where the addresses for them are written down.
+spun in `micros()` forever. So `core/avr` grew timer 0, and this file is where
+the addresses for it are written down. Since OH-449 it follows its own
+registers: the prescaler, the mode and the count are what the program wrote.
 
 **USART0 is another**, added by OH-63 for the same reason: a
 `Serial.println` sketch wrote into a data register that stored the byte and
-told nobody. See `core/avr/cpu.h`'s `Timer` and `Usart` for what each models
-and what neither does.
+told nobody. See `core/avr/cpu.h`'s `CompareTimer` and `Usart` for what each
+models and what neither does.
 
 **Timer 2 is the third**, added by OH-436 for `tone()`, which toggles its pin
-from this timer's compare interrupt and was silent without it. Unlike timer 0
-it follows its own registers: the prescaler, the mode and the count are what
-the program wrote. Its two output pins are not driven. A new `OCR2A` or
-`OCR2B` takes effect at once, where the part's PWM modes hold it back until the
-count turns. `ASSR`'s external clock, `GTCCR`'s prescaler reset and `PRR`'s
-switch for the timer store what is written and do nothing.
+from this timer's compare interrupt and was silent without it. It and timer 0
+are one mechanism in the core. A new `OCRnA` or `OCRnB` takes effect at once,
+where the part's PWM modes hold it back until the count turns. `ASSR`'s
+external clock, `GTCCR`'s prescaler reset and `PRR`'s switches for the timers
+store what is written and do nothing.
+
+**Timers 0 and 2 drive their four pads** (OH-449). A program that reads `PINx`
+on a pad `analogWrite` has taken sees it go high and low, as it does on the
+part. `core/avr/cpu.h`'s `CompareTimer` lists the compare outputs that are not
+driven.
 
 **Timer 1 is the fourth**, added by OH-438 for the libraries that own it:
 `Servo` moves its pins from this timer's compare interrupt, and `TimerOne`
 calls the sketch back from its overflow. It follows its own registers as timer
 2 does, and the 16-bit ones go through the byte the datasheet calls TEMP, so a
-count read in two halves is one count. Its two output pins are not driven, and
+count read in two halves is one count. Its two output pads are not driven, and
 nothing is wired to its capture pin or its clock pin. `core/avr/cpu.h`'s
 `Timer16` lists what else it leaves out.
 
@@ -90,11 +94,11 @@ used to be stored zeroes, so `digitalRead` answered low about every pin
 whatever was on it. `map_port` in `core/avr` answers for them now, and
 `drive_gpio` below says what is wired to the header.
 
-**A pad the USART, a timer or the TWI holds is still read from its port.** The
+**A pad the USART, timer 1 or the TWI holds is still read from its port.** The
 pads in `USART_PINS`, `TIMER_PINS` and `TWI_PINS` are `unknown` to `pin_states`
-once a peripheral has them, and a program reading `PINx` there gets the port's
-answer instead, because the core has no level for them. `core/avr/cpu.h`'s
-`Port` lists what else it does not model.
+once a peripheral has them, and a program reading `PINx` on one of those gets
+the port's answer instead, because the core has no level for them.
+`core/avr/cpu.h`'s `Port` lists what else it does not model.
 
 **The TWI is the sixth**, added by OH-442. `Wire` waits for its interrupt
 without a timeout, so with none the first `endTransmission()` never returned.
@@ -116,10 +120,9 @@ offers neither for a board.
 
 ## What is deliberately absent
 
-Timer 0's compare-match interrupts, the PWM waveform (`pin_duties` reads timer
-0's duty from its registers, and nothing here toggles a pin), USART reception,
-the ADC (OH-440), SPI (OH-443), pin interrupts (OH-446) and the watchdog
-(OH-439). Same growth rule the other two boards keep: a
+Timer 1's PWM waveform, a clock from the T0 or T1 pin, USART reception, the ADC
+(OH-440), SPI (OH-443), pin interrupts (OH-446) and the watchdog (OH-439). Same
+growth rule the other two boards keep: a
 peripheral is added when a real image needs it and not before -- timer 0 is
 here because a real image spun forever without it, and USART0's transmitter is
 here because a real image printed into a register nothing read.
@@ -140,11 +143,8 @@ here could end it. Timer 1's capture interrupt counts only in the modes ICR1 is
 the top of, because nothing drives the capture pin.
 
 Here the rule bites differently, because a missing peripheral on this core
-does not fault -- it reads zero. `TCCR0A` and `TCCR0B` are the live example:
-Arduino's `init()` writes a prescaler into them and this model never reads it
-back to count by, taking `INSTRUCTIONS_PER_TICK` as given. A sketch that chose
-a different prescaler would be believed and ignored. `pin_duties` does read
-both, for the waveform they ask for and not for its speed.
+does not fault -- it reads zero, or whatever the program stored there. A
+program that waits on such a register waits for ever.
 """
 
 from __future__ import annotations
@@ -264,6 +264,14 @@ WGM0_LOW_MASK = 0b11
 WGM02 = 3
 CS0_MASK = 0b111
 
+#: Clock cycles per tick of TCNT0 for each value of `CS02:CS00`, 0 where the
+#: timer is stopped. From the datasheet's clock select table for timer 0. Six
+#: and seven clock it from the T0 pin, which nothing here drives.
+#:
+#: Used as retired instructions, on the approximation `INSTRUCTIONS_PER_TICK`
+#: below states.
+TIMER0_PRESCALERS = (0, 1, 8, 64, 256, 1024, 0, 0)
+
 #: Two more ways to stop timer 0. `PRR _SFR_MEM8(0x64)` with `PRTIM0 5`
 #: (`iom328p.h:370,375`) shuts it down. `GTCCR _SFR_IO8(0x23)` with `TSM 7` and
 #: `PSRSYNC 0` (216-219) holds its prescaler in reset.
@@ -334,9 +342,6 @@ OCR2B = 0xB4
 #: timer is stopped. From the datasheet's clock select table for timer 2, and
 #: `Tone.cpp` picks from the same list. **Not timer 0's list**, which has no 32
 #: or 128 and takes an external clock at 6 and 7.
-#:
-#: Used as retired instructions, on the approximation `INSTRUCTIONS_PER_TICK`
-#: below states.
 TIMER2_PRESCALERS = (0, 1, 8, 32, 64, 128, 256, 1024)
 
 #: The two `COMnx1:COMnx0` bits of one compare output, as a mask.
@@ -353,7 +358,7 @@ COM_B_MASK = (1 << 4) | (1 << 5)
 COM_A_MASK = (1 << 6) | (1 << 7)
 
 #: `#define TOV0 0` at `iom328p.h:142` and `#define TOIE0 0` at 439. The same
-#: number in both registers, which is what lets the core carry one `bit`.
+#: number in both registers, as every event of the three timers is.
 TOV0 = TOIE0 = 0
 
 #: `#define TIMER0_OVF_vect _VECTOR(16)` at `iom328p.h:848`.
@@ -366,6 +371,11 @@ TIMER0_OVF_VECTOR_NUMBER = 16
 VECTOR_WORDS = 2
 TIMER0_OVF_VECTOR = TIMER0_OVF_VECTOR_NUMBER * VECTOR_WORDS
 
+#: `TIMER0_COMPA_vect _VECTOR(14)` and `TIMER0_COMPB_vect _VECTOR(15)` at
+#: `iom328p.h:842,845`.
+TIMER0_COMPA_VECTOR = 14 * VECTOR_WORDS
+TIMER0_COMPB_VECTOR = 15 * VECTOR_WORDS
+
 #: `TIMER2_COMPA_vect _VECTOR(7)`, `TIMER2_COMPB_vect _VECTOR(8)` and
 #: `TIMER2_OVF_vect _VECTOR(9)` at `iom328p.h:821,824,827`. All three are below
 #: timer 0's, so when both timers are pending timer 2 is served first.
@@ -381,7 +391,7 @@ TIMER1_COMPA_VECTOR = 11 * VECTOR_WORDS
 TIMER1_COMPB_VECTOR = 12 * VECTOR_WORDS
 TIMER1_OVF_VECTOR = 13 * VECTOR_WORDS
 
-#: How many retired instructions make one tick of TCNT0.
+#: How many retired instructions make one tick of TCNT0 in an Arduino sketch.
 #:
 #: **A stated approximation, and not a measurement** -- the same one
 #: `webui/boards/rp2040.py` makes for its TIMER, and it is worth reading that
@@ -395,9 +405,8 @@ TIMER1_OVF_VECTOR = 13 * VECTOR_WORDS
 #: **this model does not claim cycle accuracy**. What it does guarantee is what
 #: a busy-wait needs: time that is monotonic, deterministic, and an integer.
 #:
-#: The prescaler is this number and not a reading of TCCR0B. A sketch that set
-#: a different one would be believed and ignored -- recorded in `core/avr/cpu.h`
-#: beside the `Timer` struct, where the next reader of the mechanism will see it.
+#: This is the prescaler `init()` chooses and not a rule about the timer: a
+#: sketch that sets another gets the one it set, from `TIMER0_PRESCALERS`.
 INSTRUCTIONS_PER_TICK = 64
 
 #: USART0, as **data** addresses. From `iom328p.h:737,747,757,771,781,787`:
@@ -692,17 +701,18 @@ USART_PINS: dict[str, int] = {"0": RXEN0, "1": TXEN0}
 #: that pad. The six pins an Uno's silkscreen marks with a tilde.
 #:
 #: **The same argument `USART_PINS` makes, for a second peripheral.** A timer
-#: that has taken a pad drives it from a compare output this model does not
-#: have, so `PORTx` says nothing about the level -- and reading `PORTx`
-#: anyway answers `low` about a pin carrying a square wave. Measured
-#: 2026-08-26: `analogWrite(3, 128)` leaves `DDRD` 0b00001000, `PORTD`
-#: 0b00000000 and `TCCR2A` 0b00100001, `COM2B1` set.
-#:
-#: **`unknown` is the answer about the LEVEL.** `core/avr` models no compare
-#: output, and this repository's four states already have the word for "this
-#: model cannot say"; reporting `low` is the confident wrong answer this ranks
-#: below a loud one. OH-71. How long the pad is high is another question, and
-#: `pin_duties` answers it for the two pads of timer 0.
+#: that has taken a pad drives it from its compare output, so `PORTx` says
+#: nothing about the level -- and reading `PORTx` anyway answers `low` about a
+#: pin carrying a square wave. Measured 2026-08-26: `analogWrite(3, 128)` leaves
+#: `DDRD` 0b00001000, `PORTD` 0b00000000 and `TCCR2A` 0b00100001, `COM2B1` set.
+#:
+#: **`unknown` is the answer about the LEVEL.** `core/avr` drives four of these
+#: pads, so `PINx` has the level at this instant; timer 1's two it does not. But
+#: a view that samples a square wave now and then would show a steady `high` or
+#: `low` that the pad does not have, and reporting `low` is the confident wrong
+#: answer this ranks below a loud one. OH-71. How long
+#: the pad is high is another question, and `pin_duties` answers it for the two
+#: pads of timer 0.
 #:
 #: **Which pad belongs to which output is the vendor's own table**, not a
 #: recollection: `digital_pin_to_timer_PGM` in
@@ -740,13 +750,12 @@ class Cpu(typing.Protocol):
     """
 
     def configure(self, program_words: int, data_bytes: int) -> None: ...
-    def map_timer(self, *, counter: int, flag: int, enable: int, bit: int,
-                  vector: int, instructions_per_tick: int) -> None: ...
     def map_compare_timer(
         self, *, counter: int, control_a: int, control_b: int, compare_a: int,
         compare_b: int, flag: int, enable: int, compare_a_vector: int,
         compare_b_vector: int, overflow_vector: int,
-        prescalers: typing.Sequence[int]) -> None: ...
+        prescalers: typing.Sequence[int], pad_a: tuple[int, int],
+        pad_b: tuple[int, int]) -> None: ...
     def map_timer16(
         self, *, registers: int, flag: int, enable: int, capture_vector: int,
         compare_a_vector: int, compare_b_vector: int,
@@ -764,6 +773,12 @@ class Cpu(typing.Protocol):
     def read_data(self, address: int) -> int: ...
 
 
+def _pad(label: str) -> tuple[int, int]:
+    """Where `PINx` reads a header pad: the register, and the pad's bit mask."""
+    port, bit = HEADER[label]
+    return PORTS[port][0], 1 << bit
+
+
 def install(cpu: Cpu) -> None:
     """Size both address spaces, and map the timers, USART0, TWI, ports and EEPROM.
 
@@ -775,16 +790,23 @@ def install(cpu: Cpu) -> None:
 
     **Everything is mapped after `configure` and not before.** The core checks
     each address against the size `configure` gave it, and `configure` drops
-    timers 1 and 2, the ports, the TWI and the EEPROM.
+    the timers, the ports, the TWI and the EEPROM.
     """
     cpu.configure(program_words=PROGRAM_WORDS, data_bytes=DATA_BYTES)
-    cpu.map_timer(
+    cpu.map_compare_timer(
         counter=TCNT0,
+        control_a=TCCR0A,
+        control_b=TCCR0B,
+        compare_a=OCR0A,
+        compare_b=OCR0B,
         flag=TIFR0,
         enable=TIMSK0,
-        bit=TOV0,
-        vector=TIMER0_OVF_VECTOR,
-        instructions_per_tick=INSTRUCTIONS_PER_TICK,
+        compare_a_vector=TIMER0_COMPA_VECTOR,
+        compare_b_vector=TIMER0_COMPB_VECTOR,
+        overflow_vector=TIMER0_OVF_VECTOR,
+        prescalers=TIMER0_PRESCALERS,
+        pad_a=_pad("6"),
+        pad_b=_pad("5"),
     )
     cpu.map_compare_timer(
         counter=TCNT2,
@@ -798,6 +820,8 @@ def install(cpu: Cpu) -> None:
         compare_b_vector=TIMER2_COMPB_VECTOR,
         overflow_vector=TIMER2_OVF_VECTOR,
         prescalers=TIMER2_PRESCALERS,
+        pad_a=_pad("11"),
+        pad_b=_pad("3"),
     )
     cpu.map_timer16(
         registers=TCCR1A,
@@ -941,7 +965,7 @@ def pin_duties(cpu: Cpu) -> dict[str, tuple[int, int]]:
     Both numbers are timer counts, so `analogWrite(6, 128)` is `(129, 256)`.
     `pin_states` still calls the pad `unknown`, because a duty is not a level.
 
-    **What the registers ask of the part, and nothing here counts it out.** So
+    **Read from the registers, and not from the waveform the core makes.** So
     it holds at any prescaler, and a new `OCR0x` is reported at once where the
     part waits for the next period. The datasheet
     (ATmega328P, 7810D, sections 14.7.3 and 14.7.4) fixes the waveform from the
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-448, OH-440, OH-439, OH-443 and OH-446 are done and nothing open claims the core files, so the change lands now, from ceb742fc on the local branch oh-478-on-oh-469, where it is already resolved against OH-446's pin_levels.
