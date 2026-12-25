---
id: OH-469
title: PINx on pins 9 and 10 reads the PORTx bit, not timer 1's compare output
status: in-progress
priority: P2
owner: worker/oh-469
created: '2026-12-24'
touches:
- tests/avr/test_timer1_output.py
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
- tests/avr/test_pin_interrupts.py
---

Left out of OH-449, whose change makes PINx read the compare output on the pads of timers 0 and 2 (pins 6, 5, 11 and 3) in the PWM modes. Pins 9 and 10 are OC1A and OC1B, and after analogWrite(9, 128) PINB bit 1 still reads its PORTB bit. Timer 1 is Timer16 in core/avr/cpu.h, a different mechanism with sixteen modes, some with TOP at ICR1, so it needs its own pads and its own reading of WGM13:0; Cpu::with_compare_outputs in OH-449's core/avr/cpu.cc is where the level goes in. OH-450's notes hold the table of what COM1x 01 does in each mode. Done when, with timer 1 in the 8-bit phase-correct mode analogWrite uses and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, a fast PWM mode with TOP at ICR1 has a test of the same kind, and a pad with COM 0 or with DDR clear reads its port or its pull-up. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. Every file it needs, core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, is claimed by OH-440 (in-progress), and it goes on top of OH-449, which is blocked and not on master (its change is on the local branch oh-449-owner and in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [x] With timer 1 in mode 1, COM1A at 2 and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, and pin 10 follows OCR1B the same way: tests in tests/avr/test_timer1_output.py pass, and fail on the core as OH-449 leaves it.
- [x] In fast PWM with TOP at ICR1 (mode 14), PINB bit 1 is high for OCR1A + 1 of the ICR1 + 1 ticks, and for the rest with COM1A at 3: a test in the same file passes, and fails without the change.
- [x] Every other PWM mode of timer 1 is high for the ticks its own TOP gives, and a pad with COM 0, or with DDR clear, or in a mode that is not PWM reads its port or its pull-up: tests in the same file pass.
- [x] The whole test suite and every checker of tools/checkall.py that runs here pass on the change on top of OH-449's.
- [ ] The change stands on a master with OH-449 and OH-451 in it: the tests of the first three milestones and the whole suite pass there, and a separate reviewer has approved it.
- [ ] It is on origin/master.

**Note 2026-12-24:** Taken. OH-449 is not on master, and OH-443, OH-446 and OH-453 are ahead of both for the core files, so this ticket claims only its new test file. The change is written on OH-449's commit in a copy and does not land before it.

**Note 2026-12-24, the change is written:** It waits for OH-449, which is blocked and not on master, and for the core files, which OH-446 has just changed (5396ded4) and OH-453 takes after it. It is one commit, 6eee2107, on the local branch `oh-469-on-oh-449`, on top of OH-449's 2b418282 (local branch `oh-449-on-master`), and the same commit is the patch at the end of this ticket. Nothing of it is on master, so the milestones are ticked from that branch.

- What it does: `Cpu::with_timer16_outputs` works out the level of pins 9 and 10 when `PINx` is read, in the twelve PWM modes, from the count and the OCR1x in force. A toggle, and a set or clear outside PWM, still read the port: OH-478, which goes after this and OH-470.
- Files to claim when it lands: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and tests/avr/test_ports.py, which pins the ABI number.
- Checked on that branch: the whole suite in five parts, 3475 passed and 0 failed, and again tests/avr, tests/webui and tests/rules after a last change to two comments. check_licenses, check_deltas, check_banned_symbols, check_board_claims and check_facts pass; check_layering, check_board_contract and check_part_schemas skip for want of a PICSimLab source checkout. On the core as OH-449 leaves it seven of the nine new tests fail; the other two hold what must not change. Eighteen planted faults in the new code are all caught.
- Review: an opus architect first refused it, because tests/avr/test_ports.py still pinned ABI 12 and four comments were wrong. Those are fixed and the second review approved it, having compared the pads with a model of its own in every PWM mode.

Landing: after OH-449 is on master. Claim the files, `git rebase --onto origin/master 2b418282` on a branch at 6eee2107 (or `git apply --3way` the patch). Set the ABI version to master's plus one by hand in abi.h, abi.py and tests/avr/test_ports.py: it is 13 here, master's is 13 too since OH-446, and OH-449 needs a number of its own first. Two equal bumps merge without a conflict. On master e850425b the branch with OH-449 under it conflicts in cpu.cc, cpu.h and atmega328p.py, and not on the ABI number, which both sides set to 13. Then `python3 tools/build_core.py`, and the tests.

## The patch

Commit 6eee2107 of `oh-469-on-oh-449`, on 2b418282.

```diff
diff --git a/core/avr/abi.cc b/core/avr/abi.cc
index 329789b0..94c2b12a 100644
--- a/core/avr/abi.cc
+++ b/core/avr/abi.cc
@@ -120,7 +120,8 @@ int avr_map_compare_timer(AvrCpu* cpu, uint16_t counter, uint16_t control_a,
 int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
                     uint16_t enable, uint32_t capture_vector,
                     uint32_t compare_a_vector, uint32_t compare_b_vector,
-                    uint32_t overflow_vector) {
+                    uint32_t overflow_vector, uint16_t pad_a_pin,
+                    uint8_t pad_a_mask, uint16_t pad_b_pin, uint8_t pad_b_mask) {
     avr::Timer16 timer;
     timer.registers = registers;
     timer.flag = flag;
@@ -129,6 +130,8 @@ int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
     timer.compare_a_vector = compare_a_vector;
     timer.compare_b_vector = compare_b_vector;
     timer.overflow_vector = overflow_vector;
+    timer.pad_a = {pad_a_pin, pad_a_mask};
+    timer.pad_b = {pad_b_pin, pad_b_mask};
     return as_handle(cpu)->cpu.map_timer16(timer) ? 1 : 0;
 }
 
diff --git a/core/avr/abi.h b/core/avr/abi.h
index 535569ac..51e297d7 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -23,7 +23,7 @@ extern "C" {
 #endif
 
 /// Bumped whenever this header's shape changes.
-#define AVR_ABI_VERSION 12
+#define AVR_ABI_VERSION 13
 
 typedef struct AvrCpu AvrCpu;
 
@@ -45,12 +45,16 @@ AVR_API uint32_t avr_data_bytes(const AvrCpu* cpu);
 /// `registers` is the DATA address of TCCRnA, and the rest of the block --
 /// TCCRnB, TCCRnC, TCNTn, ICRn, OCRnA, OCRnB -- follows it as it does on every
 /// part of this family. `flag` and `enable` are DATA addresses and the four
-/// vectors WORD addresses. Returns 0 and maps nothing if any is out of range.
+/// vectors WORD addresses. Each pad is the PINx that reads OCnA or OCnB, a DATA
+/// address, and the pad's mask in it, zero for one that is not wired. Returns 0
+/// and maps nothing if any is out of range.
 AVR_API int avr_map_timer16(AvrCpu* cpu, uint16_t registers, uint16_t flag,
                             uint16_t enable, uint32_t capture_vector,
                             uint32_t compare_a_vector,
                             uint32_t compare_b_vector,
-                            uint32_t overflow_vector);
+                            uint32_t overflow_vector, uint16_t pad_a_pin,
+                            uint8_t pad_a_mask, uint16_t pad_b_pin,
+                            uint8_t pad_b_mask);
 
 /// Give the machine an 8-bit timer. Call AFTER `avr_configure`, which drops
 /// it. One whose counter is already mapped is replaced.
diff --git a/core/avr/abi.py b/core/avr/abi.py
index cc71935e..7691c7cc 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -36,7 +36,7 @@ except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match AVR_ABI_VERSION in abi.h.
-ABI_VERSION = 12
+ABI_VERSION = 13
 
 #: Must match avr::StepResult.
 OK = 0
@@ -131,7 +131,8 @@ _SIGNATURES = {
     "avr_configure": ([ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], None),
     "avr_map_timer16": (
         [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
-         ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
+         ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32]
+        + [ctypes.c_uint16, ctypes.c_uint8] * 2,
         ctypes.c_int,
     ),
     "avr_map_compare_timer": (
@@ -360,29 +361,36 @@ class Cpu:
         compare_a_vector: int,
         compare_b_vector: int,
         overflow_vector: int,
+        pad_a: tuple[int, int] = (0, 0),
+        pad_b: tuple[int, int] = (0, 0),
     ) -> None:
         """Give the machine a 16-bit timer. Call after `configure`.
 
         `registers` is the DATA address of TCCRnA, which the rest of the block
         follows. `flag` and `enable` are DATA addresses too, and the vectors
-        are WORD addresses. Keyword-only for the reason `map_compare_timer` is.
+        are WORD addresses. The pads and the keywords are as in
+        `map_compare_timer`.
         """
         # Checked here as well as in C, for the reason `map_port` gives.
         inside = (all(0 <= address < self.data_bytes
-                      for address in (registers, flag, enable))
+                      for address in (registers, flag, enable, pad_a[0], pad_b[0]))
+                  and all(0 <= mask <= 0xFF for mask in (pad_a[1], pad_b[1]))
                   and all(0 <= vector < self.program_words for vector in (
                       capture_vector, compare_a_vector, compare_b_vector,
                       overflow_vector)))
         if not inside or not self._lib.avr_map_timer16(
                 self._handle, registers, flag, enable, capture_vector,
-                compare_a_vector, compare_b_vector, overflow_vector):
+                compare_a_vector, compare_b_vector, overflow_vector,
+                *pad_a, *pad_b):
             raise AbiError(
                 f"cannot map a 16-bit timer with registers=0x{registers:04x}, "
                 f"flag=0x{flag:04x}, enable=0x{enable:04x} in "
                 f"{self.data_bytes} bytes of data, vectors "
                 f"0x{capture_vector:04x}, 0x{compare_a_vector:04x}, "
                 f"0x{compare_b_vector:04x} and 0x{overflow_vector:04x} in "
-                f"{self.program_words} words of program"
+                f"{self.program_words} words of program, and pads read at "
+                f"0x{pad_a[0]:04x} mask 0x{pad_a[1]:02x} and "
+                f"0x{pad_b[0]:04x} mask 0x{pad_b[1]:02x}"
             )
 
     def map_usart(
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 93d42058..8e9b3780 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -195,7 +195,8 @@ bool Cpu::read_data(uint16_t address, uint8_t& out) const {
             // What an input sees: the driven level, or its pull-up.
             const uint8_t input = static_cast<uint8_t>(
                 (port.levels & port.driven) | (output & ~port.driven));
-            const uint8_t driven = with_compare_outputs(port.pin, output);
+            const uint8_t driven = with_timer16_outputs(
+                port.pin, with_compare_outputs(port.pin, output));
             out = static_cast<uint8_t>((driven & direction) | (input & ~direction));
             return true;
         }
@@ -393,7 +394,8 @@ bool Cpu::map_timer16(const Timer16& timer) {
     // Checked once here, for the reason `map_compare_timer` gives.
     const uint32_t size = static_cast<uint32_t>(data_.size());
     if (timer.registers + kTimer16Bytes > size || timer.flag >= size ||
-        timer.enable >= size) {
+        timer.enable >= size || timer.pad_a.pin >= size ||
+        timer.pad_b.pin >= size) {
         return false;
     }
     for (uint32_t vector : {timer.capture_vector, timer.compare_a_vector,
@@ -432,6 +434,33 @@ const Waveform& Cpu::waveform() const {
     return kWaveforms[(a & 0x03) | ((b >> 1) & 0x0C)];
 }
 
+uint8_t Cpu::with_timer16_outputs(uint16_t pin, uint8_t output) const {
+    if (!has_timer16_ || waveform().slope == Slope::Clear) {
+        return output;
+    }
+    const Timer16State& state = timer16_state_;
+    // A match changes the pad on the tick that leaves the value, so the
+    // matching count still has the level from before it: the one under the
+    // match on the way up, and the one above it on the way down. The bottom,
+    // where the count turns, belongs to the way down.
+    const bool rising = waveform().slope == Slope::Fast ||
+                        (!state.counting_down && state.count != 0);
+    const uint8_t control = data_[timer16_.registers];
+    const auto drive = [&](const ComparePad& pad, uint8_t connection,
+                           uint16_t compare) {
+        // Two is non-inverting and three is the same waveform inverted.
+        if (pad.pin != pin || connection < 2) {
+            return;
+        }
+        const bool under = rising ? state.count <= compare : state.count < compare;
+        const bool high = under == (connection == 2);
+        output = static_cast<uint8_t>(high ? output | pad.mask : output & ~pad.mask);
+    };
+    drive(timer16_.pad_a, control >> 6, state.compare_a);
+    drive(timer16_.pad_b, (control >> 4) & 0x03, state.compare_b);
+    return output;
+}
+
 void Cpu::load_timer16_compares() {
     timer16_state_.compare_a = timer16_word(kCompareA);
     timer16_state_.compare_b = timer16_word(kCompareB);
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index b194f9e1..2eadd35e 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -235,12 +235,19 @@ struct CompareTimer {
 /// sets its flag one count later, which is the datasheet's timing and why
 /// clear-on-compare takes OCR1A + 1 counts.
 ///
+/// In a PWM mode a pad whose compare output is non-inverting or inverting reads
+/// the level the count makes with the OCR1x in force, where its DDRx bit is
+/// set. It is worked out when the pad is read, so a program that writes TCNT1
+/// or the mode in the middle of a period, or that never starts the clock, sees
+/// at once a level the part would reach later or not at all.
+///
 /// ## What is not
 ///
-/// - The pins. No mode drives OC1A or OC1B.
+/// - The other compare outputs: a toggle in any mode, and a set or clear on
+///   match in the modes that are not PWM. A pad given one reads its PORTx.
 /// - Input capture. Nothing is wired to ICP1.
 /// - The T1 pin: a clock select naming it is a stopped timer.
-/// - The force-compare strobes, which only act on the pins above. They read
+/// - The force-compare strobes, which only act on the outputs above. They read
 ///   zero, as they do on the part.
 /// - GTCCR's prescaler reset, and PRR's bit that stops this timer's clock.
 ///
@@ -258,6 +265,8 @@ struct Timer16 {
     uint32_t compare_a_vector = 0;
     uint32_t compare_b_vector = 0;
     uint32_t overflow_vector = 0;
+    ComparePad pad_a;              //< OC1A
+    ComparePad pad_b;              //< OC1B
 };
 
 /// Where a timer's events sit in its flag and enable registers. The first
@@ -324,9 +333,9 @@ struct Usart {
 ///
 /// ## What is not modelled
 ///
-/// - A pad that timer 1 or the USART has taken over still reads its PORTx and
-///   DDRx here. TXD reads as the port left it, not as the byte going out. The
-///   8-bit timers' pads read their waveform: see `CompareTimer`.
+/// - A pad that the USART has taken over still reads its PORTx and DDRx here.
+///   TXD reads as the port left it, not as the byte going out. The timers' pads
+///   read their waveform: see `CompareTimer` and `Timer16`.
 /// - MCUCR's PUD bit, which turns every pull-up off at once.
 /// - The synchronizer, which makes a pin read one clock after it changed.
 /// - DIDR0 and DIDR1, which make the PINx bits of the analog pads they name
@@ -615,8 +624,9 @@ public:
 
     /// Give this machine timer 1. Call after `configure`, which drops it.
     ///
-    /// Returns false and maps nothing if the register block, the flag or the
-    /// enable is outside the data space, or a vector outside program memory.
+    /// Returns false and maps nothing if the register block, the flag, the
+    /// enable or a pad's PINx is outside the data space, or a vector outside
+    /// program memory.
     bool map_timer16(const Timer16& timer);
 
     /// True when something modelled could interrupt: SREG's I is set, and an
@@ -853,6 +863,9 @@ private:
     /// Instructions per count of timer 1; zero when its clock is stopped.
     uint16_t timer16_prescaler() const;
     const Waveform& waveform() const;
+    /// `output`, a port's PORTx, with the bits of the pads timer 1 is driving
+    /// replaced by the levels its count makes.
+    uint8_t with_timer16_outputs(uint16_t pin, uint8_t output) const;
     /// One of timer 1's 16-bit registers as `data_` holds it.
     uint16_t timer16_word(uint16_t offset) const;
     /// Put OCR1A and OCR1B in force.
diff --git a/tests/avr/test_ports.py b/tests/avr/test_ports.py
index 451ec536..8fa88aec 100644
--- a/tests/avr/test_ports.py
+++ b/tests/avr/test_ports.py
@@ -158,5 +158,5 @@ def test_mapping_again_or_resizing_forgets_what_was_wired(port):
 
 
 def test_the_binding_and_the_library_agree_on_the_version(cpu):
-    assert abi.ABI_VERSION == 12
-    assert cpu._lib.avr_abi_version() == 12
+    assert abi.ABI_VERSION == 13
+    assert cpu._lib.avr_abi_version() == 13
diff --git a/tests/avr/test_timer1_output.py b/tests/avr/test_timer1_output.py
new file mode 100644
index 00000000..469aeb68
--- /dev/null
+++ b/tests/avr/test_timer1_output.py
@@ -0,0 +1,224 @@
+# OpenHardware — timer 1 driving pins 9 and 10 (OH-469).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# What `test_compare_output.py` asks of timers 0 and 2, of the timer with the
+# buffered compares and the tops of its own. One count is one step throughout.
+# The numbers are the datasheet's: with two slopes a pad is high for 2 * OCR1x
+# counts of 2 * TOP, and with one for OCR1x + 1 of TOP + 1.
+#
+# Each mode's waveform runs with the pad's PORTx bit clear and set, because
+# `PINx` used to read that bit and either value alone could be right by luck.
+
+import typing
+
+import pytest
+
+from core.avr import abi
+from tests.avr.test_compare_output import HERE, MAIN, levels, read_pad
+from tests.avr.test_timer1 import MAPPING, run, write16
+from webui.boards import atmega328p as board
+
+
+class Pad(typing.NamedTuple):
+    label: str
+    compare: int
+    com_shift: int
+
+
+PIN_9 = Pad("9", board.OCR1A, 6)
+PIN_10 = Pad("10", board.OCR1B, 4)
+PADS = (PIN_9, PIN_10)
+
+#: COM1x1:0 for a pad cleared on the match counting up, and for its inverse.
+CLEAR, SET = 0b10, 0b11
+
+#: The PWM modes by WGM13:0, and what holds each one's top: a constant, ICR1 or
+#: OCR1A.
+ICR1, OCR1A = board.ICR1, board.OCR1A
+TWO_SLOPES = {1: 0xFF, 2: 0x1FF, 3: 0x3FF, 8: ICR1, 9: OCR1A, 10: ICR1, 11: OCR1A}
+ONE_SLOPE = {5: 0xFF, 6: 0x1FF, 7: 0x3FF, 14: ICR1, 15: OCR1A}
+NOT_PWM = (0, 4, 12, 13)
+
+#: The top for the modes that hold it in a register.
+TOP = 300
+
+
+@pytest.fixture
+def uno(cpu):
+    board.install(cpu)
+    return cpu
+
+
+def start(cpu, pad: Pad, mode: int, com: int, compare: int, *, port: int = 0,
+          output: bool = True) -> None:
+    """Reset, then a loop at `MAIN` and `pad` given to timer 1, which counts
+    from zero with this call. `port` is the pad's PORTx bit."""
+    cpu.reset()
+    cpu.write_program(MAIN, HERE)
+    cpu.pc = MAIN
+    letter, bit = board.HEADER[pad.label]
+    _, direction, latch = board.PORTS[letter]
+    cpu.write_data(direction, output << bit)
+    cpu.write_data(latch, port << bit)
+    # In mode 0, where a compare is in force as soon as it is written.
+    write16(cpu, OCR1A, TOP)
+    write16(cpu, pad.compare, compare)
+    cpu.write_data(board.TCCR1A, com << pad.com_shift | mode & 3)
+    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12)
+    write16(cpu, ICR1, TOP)      # which only the modes it is the top of take
+    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | 1)
+
+
+def waveform(mode: int, compare: int, top: int) -> list[int]:
+    """One period from a count of 0, non-inverted."""
+    if mode in ONE_SLOPE:
+        return [1] * (compare + 1) + [0] * (top - compare)
+    if compare == 0:
+        return [0] * (2 * top)
+    # 0 to `compare`, all of the way up and down above it, and the rest of the
+    # way down, which is one count shorter: 0 was the first.
+    return [1] * (compare + 1) + [0] * (2 * (top - compare)) + [1] * (compare - 1)
+
+
+def expect(cpu, pad: Pad, mode: int, compare: int) -> None:
+    """Two whole periods, whatever PORTx says, and the inverse from COM 3."""
+    top = {**TWO_SLOPES, **ONE_SLOPE}[mode]
+    period = waveform(mode, compare, TOP if top in (ICR1, OCR1A) else top)
+    for port in (0, 1):
+        for com in (CLEAR, SET):
+            start(cpu, pad, mode, com, compare, port=port)
+            wanted = [level ^ (com == SET) for level in period]
+            assert levels(cpu, pad, 2 * len(period)) == 2 * wanted, (
+                pad.label, mode, compare, com, port)
+
+
+# --- the waveforms -----------------------------------------------------------
+
+
+def test_analogwrite_128_is_high_for_256_counts_of_510(uno):
+    """The Arduino core's `init()` puts timer 1 in mode 1."""
+    for pad in PADS:
+        for port in (0, 1):
+            start(uno, pad, 1, CLEAR, 128, port=port)
+            assert sum(levels(uno, pad, 510)) == 256
+
+
+def test_fast_pwm_to_icr1_is_high_for_the_match_and_everything_under_it(uno):
+    for pad in PADS:
+        for port in (0, 1):
+            start(uno, pad, 14, CLEAR, 100, port=port)
+            assert sum(levels(uno, pad, TOP + 1)) == 101
+
+
+def test_every_pwm_mode_follows_its_own_top(uno):
+    """At the ends too, where a pad with two slopes is steady. A pad whose own
+    compare is the top has only that one."""
+    for mode, top in {**TWO_SLOPES, **ONE_SLOPE}.items():
+        last = TOP if top in (ICR1, OCR1A) else top
+        for pad in PADS:
+            for compare in ([TOP] if top == pad.compare
+                            else [0, 1, 128, last - 1, last]):
+                expect(uno, pad, mode, compare)
+
+
+def test_a_new_duty_waits_for_the_turn_that_loads_it(uno):
+    """OCR1x is buffered: one written at count 20 is in force from the top in
+    mode 1, and from the bottom in modes 8 and 14. Fails if the pad is worked
+    out from the register."""
+    old, new = 50, 200
+    for pad in PADS:
+        for mode, top in ((1, 0xFF), (8, TOP), (14, TOP)):
+            start(uno, pad, mode, CLEAR, old)
+            before, after = waveform(mode, old, top), waveform(mode, new, top)
+            turn = top if mode == 1 else len(before)
+            seen = levels(uno, pad, 20)
+            write16(uno, pad.compare, new)
+            seen += levels(uno, pad, 2 * len(before) - 20)
+            assert seen == before[:turn] + after[turn:] + after, (pad, mode)
+
+
+def test_the_timer_drives_its_own_pad_and_no_other(uno):
+    """Each pad alone, with every other pad of the header an output held high
+    by its port."""
+    for pad in PADS:
+        start(uno, pad, 1, SET, 128)             # low until the match
+        for _, direction, latch in board.PORTS.values():
+            uno.write_data(direction, 0xFF)
+            uno.write_data(latch, 0xFF)
+        low = [label for label in board.HEADER if not read_pad(uno, label)]
+        assert low == [pad.label]
+
+
+def test_each_pad_has_a_compare_and_a_connection_of_its_own(uno):
+    """Pin 9 driven all along, and pin 10 beside it with every COM1B."""
+    for com, wanted in ((0, [0] * 510), (1, [0] * 510),
+                        (CLEAR, waveform(1, 60, 0xFF)),
+                        (SET, [level ^ 1 for level in waveform(1, 60, 0xFF)])):
+        start(uno, PIN_10, 1, com, 60)
+        uno.write_data(board.PORTS["B"][1], 0b110)
+        uno.write_data(board.TCCR1A, CLEAR << 6 | com << 4 | 1)
+        seen = []
+        for _ in range(510):
+            seen.append((read_pad(uno, "9"), read_pad(uno, "10")))
+            uno.step()
+        # Pin 9's OCR1A is `start`'s TOP, above what mode 1 counts to.
+        assert seen == [(1, level) for level in wanted], com
+
+
+# --- when the pad is the port's ----------------------------------------------
+
+
+def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
+    """COM 0 leaves the pad to the port, in every mode. The others are the
+    outputs `core/avr/cpu.h`'s `Timer16` lists as not modelled."""
+    cases = [(mode, 0) for mode in range(16)]
+    cases += [(mode, 1) for mode in (*TWO_SLOPES, *ONE_SLOPE)]
+    cases += [(mode, com) for mode in NOT_PWM for com in (1, CLEAR, SET)]
+    for pad in PADS:
+        for mode, com in cases:
+            for port in (0, 1):
+                start(uno, pad, mode, com, 128, port=port)
+                assert levels(uno, pad, 620) == [port] * 620, (pad, mode, com)
+
+
+def test_a_pad_that_is_an_input_reads_the_wire_and_not_the_timer(uno):
+    for pad in PADS:
+        for com in (CLEAR, SET):
+            for port in (0, 1):
+                start(uno, pad, 1, com, 128, port=port, output=False)
+                assert levels(uno, pad, 510) == [port] * 510, "the pull-up"
+                for wire in (0, 1):
+                    board.drive_gpio(uno, {board.HEADER[pad.label]: wire})
+                    assert levels(uno, pad, 510) == [wire] * 510, "the wire"
+                board.drive_gpio(uno, {})
+
+
+# --- the mapping -------------------------------------------------------------
+
+
+def test_a_pad_out_of_range_maps_nothing(cpu):
+    """In the binding, whose ctypes would cut the number to a good one, and in
+    C, for a caller that is not this binding."""
+    cpu.configure(program_words=board.PROGRAM_WORDS, data_bytes=board.DATA_BYTES)
+    pin = board.PORTS["B"][0]
+    good = {"pad_a": (pin, 1 << 1), "pad_b": (pin, 1 << 2)}
+    for name in good:
+        for bad in ((board.DATA_BYTES, 2), (-1, 2), (pin + 0x10000, 2),
+                    (pin, 0x100), (pin, -1)):
+            with pytest.raises(abi.AbiError):
+                cpu.map_timer16(**MAPPING, **{**good, name: bad})
+    numbers = [MAPPING[name] for name in (
+        "registers", "flag", "enable", "capture_vector", "compare_a_vector",
+        "compare_b_vector", "overflow_vector")]
+    for pads in ((board.DATA_BYTES, 2, pin, 4), (pin, 2, board.DATA_BYTES, 4)):
+        assert not cpu._lib.avr_map_timer16(cpu._handle, *numbers, *pads)
+    # And nothing was mapped: the count stays where it is written.
+    cpu.write_program(MAIN, HERE)
+    cpu.pc = MAIN
+    cpu.write_data(board.TCCR1B, 1)
+    cpu.write_data(board.TCNT1, 0x5A)
+    run(cpu, 9)
+    assert cpu.read_data(board.TCNT1) == 0x5A
+    cpu.map_timer16(**MAPPING, **good)
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index ebd2daef..85a87e3c 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -74,18 +74,17 @@ where the part's PWM modes hold it back until the count turns. `ASSR`'s
 external clock, `GTCCR`'s prescaler reset and `PRR`'s switches for the timers
 store what is written and do nothing.
 
-**Timers 0 and 2 drive their four pads** (OH-449). A program that reads `PINx`
-on a pad `analogWrite` has taken sees it go high and low, as it does on the
-part. `core/avr/cpu.h`'s `CompareTimer` lists the compare outputs that are not
-driven.
+**The timers drive their six pads** (OH-449, and OH-469 for timer 1's two). A
+program that reads `PINx` on a pad `analogWrite` has taken sees it go high and
+low, as it does on the part. `core/avr/cpu.h`'s `CompareTimer` and `Timer16`
+list the compare outputs that are not driven.
 
 **Timer 1 is the fourth**, added by OH-438 for the libraries that own it:
 `Servo` moves its pins from this timer's compare interrupt, and `TimerOne`
 calls the sketch back from its overflow. It follows its own registers as timer
 2 does, and the 16-bit ones go through the byte the datasheet calls TEMP, so a
-count read in two halves is one count. Its two output pads are not driven, and
-nothing is wired to its capture pin or its clock pin. `core/avr/cpu.h`'s
-`Timer16` lists what else it leaves out.
+count read in two halves is one count. Nothing is wired to its capture pin or
+its clock pin. `core/avr/cpu.h`'s `Timer16` lists what else it leaves out.
 
 **The three ports are the fifth**, added by OH-435. `PINB`, `PINC` and `PIND`
 read the *electrical level on the pins*: a pin driven as an output follows its
@@ -94,10 +93,10 @@ used to be stored zeroes, so `digitalRead` answered low about every pin
 whatever was on it. `map_port` in `core/avr` answers for them now, and
 `drive_gpio` below says what is wired to the header.
 
-**A pad the USART, timer 1 or the TWI holds is still read from its port.** The
-pads in `USART_PINS`, `TIMER_PINS` and `TWI_PINS` are `unknown` to `pin_states`
-once a peripheral has them, and a program reading `PINx` on one of those gets
-the port's answer instead, because the core has no level for them.
+**A pad the USART or the TWI holds is still read from its port.** The
+pads in `USART_PINS` and `TWI_PINS` are `unknown` to `pin_states` once a
+peripheral has them, and a program reading `PINx` on one of those gets the
+port's answer instead, because the core has no level for them.
 `core/avr/cpu.h`'s `Port` lists what else it does not model.
 
 **The TWI is another**, added by OH-442. `Wire` waits for its interrupt
@@ -146,12 +145,11 @@ unless its bootloader is replaced.
 
 ## What is deliberately absent
 
-Timer 1's PWM waveform, a clock from the T0 or T1 pin, USART reception, the
-ADC's auto trigger, SPI (OH-443) and pin interrupts (OH-446). Same growth rule
-the other two boards keep: a peripheral is added when a real image needs it and
-not before -- timer 0 is here because a real image spun forever without it, and
-USART0's transmitter is here because a real image printed into a register
-nothing read.
+A clock from the T0 or T1 pin, USART reception, the ADC's auto trigger, SPI
+(OH-443) and pin interrupts (OH-446). Same growth rule the other two boards
+keep: a peripheral is added when a real image needs it and not before -- timer 0
+is here because a real image spun forever without it, and USART0's transmitter
+is here because a real image printed into a register nothing read.
 
 Reception is absent on purpose rather than by omission: nothing is wired to
 the other end, so `Serial.available()` answering false forever is the truth
@@ -798,13 +796,12 @@ USART_PINS: dict[str, int] = {"0": RXEN0, "1": TXEN0}
 #: pin carrying a square wave. Measured 2026-08-26: `analogWrite(3, 128)` leaves
 #: `DDRD` 0b00001000, `PORTD` 0b00000000 and `TCCR2A` 0b00100001, `COM2B1` set.
 #:
-#: **`unknown` is the answer about the LEVEL.** `core/avr` drives four of these
-#: pads, so `PINx` has the level at this instant; timer 1's two it does not. But
-#: a view that samples a square wave now and then would show a steady `high` or
-#: `low` that the pad does not have, and reporting `low` is the confident wrong
-#: answer this ranks below a loud one. OH-71. How long
-#: the pad is high is another question, and `pin_duties` answers it for the two
-#: pads of timer 0.
+#: **`unknown` is the answer about the LEVEL.** `core/avr` drives these pads in
+#: the PWM modes, so `PINx` has the level at this instant there. But a view that
+#: samples a square wave now and then would show a steady `high` or `low` that
+#: the pad does not have, and reporting `low` is the confident wrong answer this
+#: ranks below a loud one. OH-71. How long the pad is high is another question,
+#: and `pin_duties` answers it for the two pads of timer 0.
 #:
 #: **Which pad belongs to which output is the vendor's own table**, not a
 #: recollection: `digital_pin_to_timer_PGM` in
@@ -850,8 +847,8 @@ class Cpu(typing.Protocol):
         pad_b: tuple[int, int]) -> None: ...
     def map_timer16(
         self, *, registers: int, flag: int, enable: int, capture_vector: int,
-        compare_a_vector: int, compare_b_vector: int,
-        overflow_vector: int) -> None: ...
+        compare_a_vector: int, compare_b_vector: int, overflow_vector: int,
+        pad_a: tuple[int, int], pad_b: tuple[int, int]) -> None: ...
     def map_usart(self, *, data: int, status: int, control: int,
                   enable_bit: int, ready_mask: int) -> None: ...
     def usart_output(self) -> bytes: ...
@@ -929,6 +926,8 @@ def install(cpu: Cpu) -> None:
         compare_a_vector=TIMER1_COMPA_VECTOR,
         compare_b_vector=TIMER1_COMPB_VECTOR,
         overflow_vector=TIMER1_OVF_VECTOR,
+        pad_a=_pad("9"),
+        pad_b=_pad("10"),
     )
     cpu.map_usart(
         data=UDR0,
```

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc, nobody claims core/avr/abi.h, nobody claims core/avr/abi.cc, nobody claims core/avr/abi.py, nobody claims webui/boards/atmega328p.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. The core files are free of OH-449 but claimed by OH-452, with OH-456, OH-458 and OH-464 also waiting for them, so the change is first moved onto today's master in a branch and claims its files when its turn comes.

**Note 2026-12-25:** The change is finished and waits only for its turn. It is local branch oh-469-on-470, commits a6085e8a, 5f4ec0a4 and e00081af, on OH-470's 9ff845ae (branch oh-470-over-456). On 5f4ec0a4 the whole suite passed, 3722 tests; the last commit changes comments only, and tests/avr passed on it. A separate reviewer approved it, with 11,015 random configurations against a model of their own and no mismatch, and the comments they asked for are in e00081af. Order agreed with OH-470's worker: OH-464, OH-458, OH-456, OH-470, then this. When OH-470 is done: claim core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py, tests/avr/test_ports.py and tests/avr/test_pin_interrupts.py, then git rebase --onto origin/master 9ff845ae oh-469-on-470, and set the ABI number to master's plus one in abi.h, abi.py and both lines of test_ports.py (19 on that base). The older notes about ABI 13 and commit 6eee2107 no longer hold.
