---
id: OH-470
title: A pad a timer toggles, or sets on a match outside PWM, reads its PORTx bit
  through PINx
status: in-progress
priority: P2
owner: worker/oh-470
created: '2026-12-24'
touches:
- tests/avr/test_compare_latch.py
- tests/avr/test_compare_output.py
- tests/avr/test_pin_interrupts.py
- core/avr/cpu.cc
- core/avr/cpu.h
- webui/boards/atmega328p.py
---

Left out of OH-449, whose change computes the pad's level from the count in the PWM modes with COM 2 or 3, on timers 0 and 2. Two uses of the compare output still read the PORTx bit through PINx: a toggle (COM 01), in normal and CTC modes and on OC0A and OC2A in PWM modes 5 and 7, and a set or clear on match (COM 2 or 3) in normal and CTC modes. Neither can be computed from the count, because the level depends on what earlier matches did, so they need a latched OCnx bit per pad that the tick writes, as the silicon has. The same latch would give the exact level after a program writes OCRnx, TCNTn or the mode inside a period, which OH-449 computes as if the new values had always held, and FOCnx in the non-PWM modes. Done when a pad at COM 01 in CTC reads as a square wave of 2 * (OCRnA + 1) ticks through PINx, COM 2 and 3 in CTC read low and high after the first match, and the PWM tests in tests/avr/test_compare_output.py still pass. Arduino's analogWrite and tone use none of these; a sketch that sets the registers itself does. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc}, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. core/avr/{cpu.h,cpu.cc} are claimed by OH-440 (in-progress), and this goes on top of OH-449, which is blocked and not on master (local branch oh-449-owner, patch in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [x] A pad at COM 01 in CTC reads through PINx as a square wave of 2 * (OCRnA + 1) ticks, on timer 0 and on timer 2.
- [x] In CTC and in normal mode COM 2 reads low, and COM 3 high, from the first match on, and neither moves at a later one.
- [x] OC0A and OC2A at COM 01 in PWM modes 5 and 7 toggle at a match with OCRnA.
- [x] FOCnx in a mode that is not PWM moves the pad as a match does and raises no flag; in a PWM mode it does nothing.
- [x] A write of OCRnx, TCNTn or the mode inside a period leaves the pad where the last match put it until the next one.
- [x] The PWM tests in tests/avr/test_compare_output.py (OH-449) still pass, and so do the rest of tests/avr and the checkers.

**Note 2026-12-24, the change is written and does not land yet:** It waits for OH-449, whose compare outputs it builds on and which is not on master, and for the core files, which OH-453 claims now. The agreed order is OH-453, OH-449, then this and OH-469. The change is one commit, 75173414, on the local branch `oh-470-on-oh-449`, on top of OH-449's change as it applied to master at 7283f28f (e6fabe28 there). The same commit is the patch at the end of this ticket.

- Files to claim when it lands: core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py (its docstring only), tests/avr/test_compare_output.py and tests/avr/test_compare_latch.py, which is new. It changes no function of the ABI and takes no ABI number.
- What it does: each compare unit holds its OCnx bit (`CompareUnit::level`). A match, the turn of a PWM mode or an FOCnx strobe moves it, and nothing else does. In the PWM modes OCRnx is double buffered, as the datasheet says. `CompareTimer`'s comment lists the five places where the datasheet is silent and a choice was made.
- Milestone 6 as met: `expect()` in tests/avr/test_compare_output.py now runs one period before it samples, because OCnx is 0 at reset and the first period can differ. The waveforms it asserts are the ones OH-449 wrote. tests/avr/test_compare_latch.py asserts the first period itself.
- Checked on that branch: all of tests/avr, and check_licenses, check_deltas, check_banned_symbols and check_board_claims. The whole suite passed on the commit before the last one, which changed two comments. check_layering, check_board_contract and check_part_schemas skip without a PICSimLab source checkout. 25 one-line changes to the new rules each fail a test in the two files.
- Review: an opus architect first refused it. In mode 5, with TOP lowered under the count, every tick above the new TOP loaded OCRnx again and moved the pad without a match. That is fixed and has a test, and the second review approved it. It compared 864 steady waveforms with OH-449's and found them the same.

**For whoever rebases OH-449 first:** rebasing it onto a19541d0 conflicts in core/avr/{abi.h,abi.py,cpu.cc,cpu.h}, webui/boards/atmega328p.py and tests/avr/test_ports.py. One conflict needs a decision. OH-446 moved the PINx read into `Cpu::pin_levels`, which `note_pins` also uses to find edges, so `with_compare_outputs` belongs in `pin_levels`. Then `note_pins` also has to run when a timer moves a pad. Otherwise an INT1 or pin change interrupt on a PWM pad is missed, or is raised late, at the next write to the port. Once a step asks after the timers have ticked, this change needs nothing more for it. That part is read from the code and has not been run.

**Note 2026-12-25, the change is moved onto today's core and waits its turn:** The sessions that change core/avr agreed the order OH-452, OH-464, OH-458, OH-456, this, OH-469. The change is one commit, d73cff66, on the local branch `oh-470-over-456`, on top of OH-456's branch `oh-456-owner` (d8b051ff). It replaces the patch below, which is for an older core and stays only until the change lands.

- Files still to claim when OH-456 is done: core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py.
- What moved: `with_compare_outputs` is read through `Cpu::pin_levels`, so a pad a timer moves raises INT1 and pin change flags. A write of the count no longer asks for that look at the pads, because it no longer moves one. `test_a_write_to_a_stopped_timer_that_moves_its_pad_is_an_edge` in tests/avr/test_pin_interrupts.py expected a write of OCR2B or TCNT2 to move the pad at once, as OH-449 computed it. It now writes COM2B and FOC2B, and holds that OCR2B and TCNT2 raise neither flag.
- Checked there: tests/avr, 495 passed. On the same change over OH-458's branch, each of 23 one-line mutants failed a test.

## Patch

Apply it from the repository root with `git apply -3`, on top of OH-449's change.

```diff
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 93d42058..d0a114da 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -90,8 +90,7 @@ void Cpu::restart() {
     sleeping_ = false;
     restarted_ = executed_;
     for (MappedCompareTimer& mapped : compare_timers_) {
-        mapped.counting_down = false;
-        mapped.count_written = false;
+        mapped = {mapped.map};
     }
     timer16_state_ = {};
     watchdog_start_ = executed_;
@@ -248,10 +247,10 @@ bool Cpu::write_data(uint16_t address, uint8_t value) {
         if (address == mapped.map.counter) {
             mapped.count_written = true;
         }
-        // FOCnA and FOCnB are strobes that read as zero, and the two bits below
-        // them are reserved. Only the mode and the clock select are kept.
-        if (address == mapped.map.control_b) {
-            value &= 0x0F;
+        if (address == mapped.map.control_a || address == mapped.map.control_b ||
+            address == mapped.map.compare_a || address == mapped.map.compare_b) {
+            write_compare_timer(mapped, address, value);
+            return true;
         }
     }
     if (in_timer16(address)) {
@@ -588,6 +587,7 @@ bool Cpu::map_compare_timer(const CompareTimer& timer) {
                        }),
         compare_timers_.end());
     compare_timers_.push_back({timer});
+    load_compares(compare_timers_.back());
     list_interrupts();
     return true;
 }
@@ -601,43 +601,74 @@ uint8_t Cpu::compare_timer_mode(const CompareTimer& timer) const {
                                 ((data_[timer.control_b] >> 1) & 0x04));
 }
 
+uint8_t Cpu::connection_a(const CompareTimer& timer) const {
+    const uint8_t connection = data_[timer.control_a] >> 6;
+    // The PWM modes are the odd ones. A toggle there is OCnA's alone, and only
+    // in the two whose TOP is OCRnA.
+    const uint8_t mode = compare_timer_mode(timer);
+    return connection == 1 && (mode == 1 || mode == 3) ? 0 : connection;
+}
+
+uint8_t Cpu::connection_b(const CompareTimer& timer) const {
+    const uint8_t connection = (data_[timer.control_a] >> 4) & 0x03;
+    return connection == 1 && (compare_timer_mode(timer) & 1) ? 0 : connection;
+}
+
 uint8_t Cpu::with_compare_outputs(uint16_t pin, uint8_t output) const {
-    for (const MappedCompareTimer& mapped : compare_timers_) {
-        const CompareTimer& timer = mapped.map;
-        const uint8_t control = data_[timer.control_a];
-        const uint8_t mode = compare_timer_mode(timer);
-        // The PWM modes are the odd ones, and the first of each pair of them
-        // is phase correct.
-        if ((mode & 1) == 0) {
-            continue;
+    const auto drive = [&](const ComparePad& pad, uint8_t connection, bool level) {
+        if (pad.pin == pin && connection != 0) {
+            output = static_cast<uint8_t>(level ? output | pad.mask : output & ~pad.mask);
         }
-        const uint8_t count = data_[timer.counter];
-        // Which side of a match the count is on. A match sets or clears the pad
-        // on the tick that leaves the value, so counting up the matching value
-        // is still before it. Counting down the same rule puts it after, and
-        // the bottom, where the count turns, belongs to the way down.
-        const bool rising = (mode & 2) || (!mapped.counting_down && count != 0);
-        const auto drive = [&](const ComparePad& pad, uint8_t connection,
-                               uint8_t compare) {
-            // Two is non-inverting and three is the same waveform inverted.
-            if (pad.pin != pin || connection < 2) {
-                return;
-            }
-            const bool before_match = rising ? count <= compare : count < compare;
-            const bool high = before_match == (connection == 2);
-            output = static_cast<uint8_t>(high ? output | pad.mask : output & ~pad.mask);
-        };
-        drive(timer.pad_a, control >> 6, data_[timer.compare_a]);
-        drive(timer.pad_b, (control >> 4) & 0x03, data_[timer.compare_b]);
+    };
+    for (const MappedCompareTimer& mapped : compare_timers_) {
+        drive(mapped.map.pad_a, connection_a(mapped.map), mapped.a.level);
+        drive(mapped.map.pad_b, connection_b(mapped.map), mapped.b.level);
     }
     return output;
 }
 
+void Cpu::CompareUnit::match(uint8_t connection, bool rising) {
+    if (connection == 1) {
+        level = !level;
+    } else if (connection != 0) {
+        // Two clears the pad on the way up and sets it on the way down. Three
+        // is the same inverted.
+        level = (connection == 3) == rising;
+    }
+}
+
+void Cpu::load_compares(MappedCompareTimer& mapped) const {
+    mapped.a.compare = data_[mapped.map.compare_a];
+    mapped.b.compare = data_[mapped.map.compare_b];
+}
+
+void Cpu::write_compare_timer(MappedCompareTimer& mapped, uint16_t address,
+                              uint8_t value) {
+    const CompareTimer& timer = mapped.map;
+    const bool control_b = address == timer.control_b;
+    // FOCnA and FOCnB are strobes that read as zero, and the two bits below
+    // them are reserved. Only the mode and the clock select are kept.
+    data_[address] = control_b ? value & 0x0F : value;
+    if (compare_timer_mode(timer) & 1) {
+        return;
+    }
+    // Outside the PWM modes OCRnx is not buffered, and a strobe is a match on
+    // the pad: it raises no flag and does not clear the count.
+    load_compares(mapped);
+    if (control_b && (value & 1u << 7)) {
+        mapped.a.match(connection_a(timer), true);
+    }
+    if (control_b && (value & 1u << 6)) {
+        mapped.b.match(connection_b(timer), true);
+    }
+}
+
 void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
     const CompareTimer& timer = mapped.map;
     const uint16_t max = 0xFF;
-    const uint16_t compare_a = data_[timer.compare_a];
-    uint16_t count = data_[timer.counter];
+    const uint16_t compare_a = mapped.a.compare;
+    const uint16_t left = data_[timer.counter];
+    uint16_t count = left;
     uint8_t raised = 0;
 
     // Before the count moves: see `CompareTimer` for why a flag belongs to the
@@ -649,7 +680,8 @@ void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
     if (matched_a) {
         raised |= 1u << kCompareABit;
     }
-    if (!mapped.count_written && count == data_[timer.compare_b]) {
+    const bool matched_b = !mapped.count_written && count == mapped.b.compare;
+    if (matched_b) {
         raised |= 1u << kCompareBBit;
     }
     mapped.count_written = false;
@@ -659,8 +691,11 @@ void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
     // 4 and 6 are reserved, and count as normal mode does.
     const uint8_t mode = compare_timer_mode(timer);
     const bool compare_a_is_top = mode == 2 || mode == 5 || mode == 7;
+    const bool phase_correct = mode == 1 || mode == 5;
+    // The tick that loads the compares: the wrap in fast PWM, and the top.
+    bool loads = false;
 
-    if (mode == 1 || mode == 5) {
+    if (phase_correct) {
         // Phase correct: up to TOP and back down, overflowing at BOTTOM. The
         // ends are tested before the move, so a counter that enters this mode
         // at 0 goes up and one left above TOP comes down.
@@ -668,6 +703,8 @@ void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
         if (count >= top) {
             mapped.counting_down = true;
         }
+        // Not while the count is above TOP, where a TOP that shrank leaves it.
+        loads = count == top;
         if (count == 0) {
             mapped.counting_down = false;
             raised |= 1u << kOverflowBit;
@@ -687,9 +724,36 @@ void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
         if (count == max || (fast_pwm && wraps)) {
             raised |= 1u << kOverflowBit;
         }
+        loads = fast_pwm && wraps;
         count = wraps ? 0 : count + 1;
     }
 
+    const uint8_t connected_a = connection_a(timer);
+    const uint8_t connected_b = connection_b(timer);
+    if (matched_a) {
+        mapped.a.match(connected_a, !mapped.counting_down);
+    }
+    if (matched_b) {
+        mapped.b.match(connected_b, !mapped.counting_down);
+    }
+    if (loads) {
+        load_compares(mapped);
+        // Both turns set the pad whatever a match on the same tick did. The
+        // bottom of fast PWM starts it high. The top of phase correct puts it
+        // on the side of the match the new compare is on, which is how the pad
+        // comes right when the compare moved past the count. A compare of zero
+        // is low throughout, a top of zero included.
+        const auto turn = [&](CompareUnit& unit, uint8_t connection) {
+            const bool high =
+                !phase_correct || (unit.compare != 0 && left <= unit.compare);
+            if (connection >= 2) {
+                unit.level = high == (connection == 2);
+            }
+        };
+        turn(mapped.a, connected_a);
+        turn(mapped.b, connected_b);
+    }
+
     data_[timer.counter] = static_cast<uint8_t>(count);
     data_[timer.flag] |= raised;
 }
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index b194f9e1..93d62e81 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -172,24 +172,31 @@ struct ComparePad {
 /// 249, and the overflow flag works the same way. Raising it on arrival gives
 /// the same period and makes the first interval after a start one tick short.
 ///
-/// ## The pads, and which waveforms they carry
-///
-/// In a PWM mode a pad whose compare output is non-inverting or inverting
-/// reads the level the count and OCRnx make, where its DDRx bit is set. The
-/// level is worked out when the pad is read and never stored, so it cannot
-/// drift from the count. The silicon changes the pad at a match and at the end
-/// of the period and holds it between them. So a program that writes OCRnx,
-/// TCNTn or the mode in the middle of a period, or that never starts the clock,
-/// sees here at once a level the part would reach later or not at all.
+/// ## The pads, and what moves them
+///
+/// Each compare unit has a bit of its own, the datasheet's OCnx register, and
+/// a pad whose compare output is connected reads it where its DDRx bit is set.
+/// It is zero at reset. A match moves it, on the tick that raises the flag, and
+/// so do the turns of the PWM modes and the FOCnx strobes. Nothing else does:
+/// a write of OCRnx, TCNTn, COMnx or the mode leaves the bit where it was until
+/// the next of those. A write that connects or disconnects the output does
+/// switch the pad at once, between the bit and its port.
+///
+/// In the PWM modes OCRnx is buffered: what a program writes there is compared
+/// with the count from the next wrap, or the next top in phase correct, so a
+/// change of duty cycle never makes a pulse of neither length. Leaving those
+/// modes ends the wait.
+///
+/// The datasheet leaves five things open, and these are choices. COMnB of one
+/// is "reserved" in the PWM modes, and the pad is its port's there. Modes 4 and
+/// 6 are reserved, and count and drive as normal mode does. A phase-correct
+/// compare above TOP holds the pad where a compare equal to it does. A strobe
+/// just before the tick of a match is a second match, so it toggles twice. And
+/// fast PWM that missed its top wraps at 0xFF as at any other: it raises TOVn,
+/// loads OCRnx and turns the pad, where timer 1 below does not.
 ///
 /// ## What it does not model
 ///
-/// - The other compare outputs: a toggle in any mode, and a set or clear on
-///   match in the modes that are not PWM. Those hold a level from one match to
-///   the next, and a pad given one reads its PORTx.
-/// - The OCRnA and OCRnB double buffers. In the PWM modes the silicon holds a
-///   new value until the counter reaches TOP or BOTTOM; here it takes effect
-///   at once.
 /// - A clock on the T0 pin, ASSR's external clock, GTCCR's prescaler reset,
 ///   and PRR switching the timer off. Those registers store what is written,
 ///   and this timer reads none of them.
@@ -216,7 +223,7 @@ struct CompareTimer {
 /// ## Why this is not `CompareTimer` with a wider counter
 ///
 /// It has registers the 8-bit timers have not: an input capture that can also
-/// be the top, and the shared byte below. Its compares are double buffered.
+/// be the top, and the shared byte below.
 ///
 /// ## The shared byte
 ///
@@ -802,6 +809,18 @@ private:
 
     uint64_t restarted_ = 0;   //< `executed_` at the last reset of the part
 
+    /// Half of a `CompareTimer`: one compare register and its output.
+    struct CompareUnit {
+        /// What the count is compared with. Different from OCRnx only in the
+        /// PWM modes, from a write until the next wrap or top.
+        uint8_t compare = 0;
+        /// The OCnx register: the level the timer gives the pad.
+        bool level = false;
+
+        /// A match, or a strobe standing in for one, by the COMnx bits.
+        void match(uint8_t connection, bool rising);
+    };
+
     /// A `CompareTimer`, and what it holds that `data_` does not.
     struct MappedCompareTimer {
         CompareTimer map;
@@ -810,6 +829,8 @@ private:
         /// The program has just written the count, which hides the next
         /// compare.
         bool count_written = false;
+        CompareUnit a{};
+        CompareUnit b{};
     };
     std::vector<MappedCompareTimer> compare_timers_;
 
@@ -844,6 +865,13 @@ private:
     uint16_t compare_timer_prescaler(const CompareTimer& timer) const;
     /// WGMn2:0, as the datasheet's table numbers the modes.
     uint8_t compare_timer_mode(const CompareTimer& timer) const;
+    /// COMnA or COMnB, and zero where the mode leaves the pad to its port.
+    uint8_t connection_a(const CompareTimer& timer) const;
+    uint8_t connection_b(const CompareTimer& timer) const;
+    void load_compares(MappedCompareTimer& mapped) const;
+    /// A write of a control or compare register of the timer.
+    void write_compare_timer(MappedCompareTimer& mapped, uint16_t address,
+                             uint8_t value);
     void tick_compare_timer(MappedCompareTimer& mapped);
     /// `output`, a port's PORTx, with the bits of the pads the 8-bit timers
     /// are driving replaced by the levels they drive.
diff --git a/tests/avr/test_compare_latch.py b/tests/avr/test_compare_latch.py
new file mode 100644
index 00000000..c7ee1f98
--- /dev/null
+++ b/tests/avr/test_compare_latch.py
@@ -0,0 +1,357 @@
+# OpenHardware — the compare outputs that hold their level (OH-470).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# Each compare unit of timers 0 and 2 keeps its pad's level in a bit the
+# datasheet calls OCnx. A match, a turn of a PWM mode or a FOCnx strobe moves
+# it, and a program's other writes do not. `test_compare_output.py` has the
+# steady waveforms; this file has what a level worked out from the count cannot
+# show.
+
+import importlib.util
+import pathlib
+
+import pytest
+
+from webui.boards import atmega328p as board
+
+_spec = importlib.util.spec_from_file_location(
+    "compare_output_helpers",
+    pathlib.Path(__file__).resolve().parent / "test_compare_output.py")
+pwm = importlib.util.module_from_spec(_spec)
+_spec.loader.exec_module(pwm)
+
+from_a = [pad for pad in pwm.PADS if pad.compare == pad.compare_a]
+from_b = [pad for pad in pwm.PADS if pad.compare != pad.compare_a]
+TOGGLE, CLEAR, SET = 1, pwm.CLEAR, pwm.SET
+FLAGS = {board.TCNT0: board.TIFR0, board.TCNT2: board.TIFR2}
+
+
+@pytest.fixture
+def uno(cpu):
+    board.install(cpu)
+    return cpu
+
+
+def connect(cpu, pad, com, mode) -> None:
+    cpu.write_data(pad.control_a, com << pad.com_shift | mode[0])
+
+
+def strobe(cpu, pad, mode, clock=pwm.EVERY_INSTRUCTION) -> None:
+    """FOCnA is bit 7 of TCCRnB and FOCnB bit 6."""
+    force = 1 << 7 if pad.compare == pad.compare_a else 1 << 6
+    cpu.write_data(pad.control_b, force | mode[1] | clock)
+
+
+def held_at(cpu, pad, level, mode, **setup) -> None:
+    """`start` with the pad put at `level` by a strobe, its port the other way,
+    and nothing connected yet."""
+    pwm.start(cpu, pad, pwm.NORMAL, SET if level else CLEAR,
+              port=1 - level, clock=0, **setup)
+    strobe(cpu, pad, pwm.NORMAL, clock=0)
+    assert pwm.read_pad(cpu, pad.label) == level
+    connect(cpu, pad, 0, mode)
+    cpu.write_data(pad.control_b, mode[1] | pwm.EVERY_INSTRUCTION)
+
+
+def test_a_toggled_pad_is_a_square_wave_in_clear_on_compare(uno):
+    """Half a period is OCRnA + 1 counts, and a B pad's edges fall where OCRnB
+    puts them."""
+    for pad in pwm.PADS:
+        for top in (0, 1, 9, 255):
+            for compare in {top} if pad in from_a else {0, top // 2, top}:
+                for port in (0, 1):
+                    pwm.start(uno, pad, pwm.CTC, TOGGLE, compare, top=top,
+                              port=port)
+                    wanted = [(step + top - compare) // (top + 1) & 1
+                              for step in range(4 * (top + 1))]
+                    assert pwm.levels(uno, pad, len(wanted)) == wanted, (
+                        pad.label, top, compare, port)
+
+
+def test_a_compare_past_the_top_toggles_nothing(uno):
+    for pad in from_b:
+        pwm.start(uno, pad, pwm.CTC, TOGGLE, 10, top=9, port=1)
+        assert pwm.levels(uno, pad, 60) == [0] * 60
+
+
+def test_outside_pwm_a_pad_is_cleared_or_set_at_the_first_match(uno):
+    """And stays there: neither the next match nor the wrap moves it."""
+    for pad in pwm.PADS:
+        for mode, compare in ((pwm.NORMAL, 9), (pwm.CTC, 9)):
+            for com, level in ((CLEAR, 0), (SET, 1)):
+                held_at(uno, pad, 1 - level, mode, compare=compare, top=9)
+                connect(uno, pad, com, mode)
+                wanted = [1 - level] * 10 + [level] * 600
+                assert pwm.levels(uno, pad, 610) == wanted, (pad.label, mode, com)
+
+
+def test_the_a_pads_toggle_in_the_pwm_modes_that_turn_at_the_a_register(uno):
+    """Fast PWM to OCRnA matches every OCRnA + 1 counts, and phase correct
+    every 2 * OCRnA, at the top."""
+    for pad in from_a:
+        for top in (1, 9, 255):
+            for port in (0, 1):
+                for mode, half in ((pwm.FAST_TO_OCRA, top + 1),
+                                   (pwm.PHASE_CORRECT_TO_OCRA, 2 * top)):
+                    pwm.start(uno, pad, mode, TOGGLE, top, port=port)
+                    wanted = [(step + half - top - 1) // half & 1
+                              for step in range(4 * half)]
+                    assert pwm.levels(uno, pad, len(wanted)) == wanted, (
+                        pad.label, mode, top)
+
+
+def test_a_strobe_is_a_match_on_the_pad_and_on_nothing_else(uno):
+    for pad in pwm.PADS:
+        for mode in (pwm.NORMAL, pwm.CTC):
+            for com, after in ((TOGGLE, [1, 0]), (SET, [1, 1]), (CLEAR, [0, 0])):
+                pwm.start(uno, pad, mode, com, 0, port=0, clock=0)
+                uno.write_data(pad.counter, 7)
+                for level in after:
+                    strobe(uno, pad, mode, clock=0)
+                    assert pwm.read_pad(uno, pad.label) == level, (pad.label, com)
+                assert uno.read_data(pad.counter) == 7
+                assert uno.read_data(FLAGS[pad.counter]) == 0
+                assert uno.read_data(pad.control_b) == mode[1]
+
+
+def test_a_strobe_moves_its_own_unit_only(uno):
+    for pad, other in (pwm.PADS[:2], pwm.PADS[1::-1], pwm.PADS[2:],
+                       pwm.PADS[:1:-1]):
+        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0)
+        port, bit = board.HEADER[other.label]
+        uno.write_data(board.PORTS[port][1],
+                       uno.read_data(board.PORTS[port][1]) | 1 << bit)
+        uno.write_data(pad.control_a, SET << 6 | SET << 4)
+        strobe(uno, pad, pwm.NORMAL, clock=0)
+        assert pwm.read_pad(uno, pad.label) == 1
+        assert pwm.read_pad(uno, other.label) == 0
+
+
+def test_a_strobe_in_a_pwm_mode_does_nothing(uno):
+    for pad in pwm.PADS:
+        for mode in (pwm.FAST, pwm.PHASE_CORRECT, pwm.FAST_TO_OCRA,
+                     pwm.PHASE_CORRECT_TO_OCRA):
+            pwm.start(uno, pad, mode, SET, 100, top=200, clock=0)
+            strobe(uno, pad, mode, clock=0)
+            assert pwm.read_pad(uno, pad.label) == 0, (pad.label, mode)
+
+
+def test_a_write_between_matches_leaves_the_pad_alone(uno):
+    """A pad set at count 9 of a period in clear-on-compare, then each write
+    that would have moved a level worked out from the count."""
+    for pad in pwm.PADS:
+        for address, value in ((pad.compare, 200), (pad.compare, 3),
+                               (pad.counter, 0), (pad.counter, 100),
+                               (pad.control_b, pwm.EVERY_INSTRUCTION | 1 << 3)):
+            pwm.start(uno, pad, pwm.CTC, TOGGLE, 9, top=9)
+            pwm.run(uno, 12)
+            assert pwm.read_pad(uno, pad.label) == 1
+            uno.write_data(address, value)
+            assert pwm.read_pad(uno, pad.label) == 1, (pad.label, address, value)
+        for mode in (pwm.NORMAL, pwm.FAST, pwm.PHASE_CORRECT):
+            pwm.start(uno, pad, pwm.CTC, TOGGLE, 9, top=9)
+            pwm.run(uno, 12)
+            connect(uno, pad, CLEAR, mode)
+            assert pwm.read_pad(uno, pad.label) == 1, (pad.label, mode)
+
+
+def test_a_match_that_a_write_of_the_count_hides_does_not_move_the_pad(uno):
+    for pad in pwm.PADS:
+        pwm.start(uno, pad, pwm.NORMAL, SET, 9)
+        uno.write_data(pad.counter, 9)
+        assert pwm.levels(uno, pad, 20) == [0] * 20
+        uno.write_data(pad.counter, 8)
+        assert pwm.levels(uno, pad, 4) == [0, 0, 1, 1]
+
+
+def test_a_new_duty_cycle_starts_with_a_fast_pwm_period(uno):
+    """Lowered past the count, where a compare that took effect at once would
+    be missed and leave the pad high for the rest of the period, and raised
+    after the match."""
+    for pad in pwm.PADS:
+        for old, new, when in ((200, 50, 100), (50, 200, 100), (255, 0, 7)):
+            pwm.start(uno, pad, pwm.FAST, CLEAR, old)
+            pwm.run(uno, 256 + when)
+            uno.write_data(pad.compare, new)
+            wanted = [int(count <= old) for count in range(when, 256)]
+            wanted += [int(count <= new) for count in range(256)]
+            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
+                pad.label, old, new)
+
+
+def test_a_new_duty_cycle_starts_at_the_top_of_a_phase_correct_period(uno):
+    """The way up is the old compare's and the way down the new one's. From
+    255 to less the pad falls at the top with no match, as the datasheet's
+    note on symmetry about the bottom says."""
+    for pad in pwm.PADS:
+        for old, new, when in ((200, 50, 100), (50, 200, 100), (255, 50, 7),
+                               (50, 255, 7), (50, 0, 7)):
+            pwm.start(uno, pad, pwm.PHASE_CORRECT, CLEAR, old)
+            pwm.run(uno, 510 + when)
+            uno.write_data(pad.compare, new)
+            wanted = [int(count <= old) for count in range(when, 256)]
+            wanted += [int(count < new) for count in range(254, 0, -1)]
+            wanted += [int(0 < new and count <= new) for count in range(256)]
+            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
+                pad.label, old, new)
+
+
+def test_phase_correct_started_past_its_compare_comes_right_at_the_top(uno):
+    """The match on the way up is missed, so the pad is high until the top
+    puts it low."""
+    for pad in pwm.PADS:
+        held_at(uno, pad, 1, pwm.PHASE_CORRECT, compare=50)
+        connect(uno, pad, CLEAR, pwm.PHASE_CORRECT)
+        uno.write_data(pad.counter, 250)
+        assert pwm.levels(uno, pad, 10) == [1] * 6 + [0] * 4
+
+
+def test_a_top_of_zero_holds_a_phase_correct_pad(uno):
+    """The count stands at 0. A compare of 0 is low and any other is high."""
+    for pad in pwm.PADS:
+        for compare in {0} if pad in from_a else {0, 5}:
+            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, CLEAR, compare, top=0)
+            pwm.run(uno, 2)
+            assert pwm.levels(uno, pad, 20) == [int(compare > 0)] * 20
+
+
+def test_leaving_the_pwm_modes_ends_the_buffering(uno):
+    """A compare written in fast PWM and not yet loaded is the one that counts
+    as soon as the mode is not PWM."""
+    for pad in pwm.PADS:
+        pwm.start(uno, pad, pwm.FAST, SET, 200)
+        pwm.run(uno, 5)
+        uno.write_data(pad.compare, 9)
+        connect(uno, pad, SET, pwm.NORMAL)
+        assert pwm.levels(uno, pad, 10) == [0] * 5 + [1] * 5
+
+
+def test_the_first_period_after_a_reset_starts_low(uno):
+    """OCnx is zero at reset and the bottom of fast PWM is a turn the count has
+    to come round to, so a pad that is not inverted waits a period."""
+    for pad in pwm.PADS:
+        for mode, com, wanted in (
+                (pwm.FAST, CLEAR, [0] * 256 + [1] * 51),
+                (pwm.FAST, SET, [0] * 51 + [1] * 205 + [0] * 51),
+                (pwm.PHASE_CORRECT, CLEAR, [0] * 461 + [1] * 100),
+                (pwm.PHASE_CORRECT, SET, [0] * 51 + [1] * 410 + [0] * 100)):
+            pwm.start(uno, pad, mode, com, 50, port=1)
+            assert pwm.levels(uno, pad, len(wanted)) == wanted, (
+                pad.label, mode, com)
+
+
+def test_a_buffered_register_reads_back_what_was_written(uno):
+    for pad in pwm.PADS:
+        pwm.start(uno, pad, pwm.FAST, CLEAR, 200)
+        pwm.run(uno, 100)
+        uno.write_data(pad.compare, 50)
+        assert uno.read_data(pad.compare) == 50
+
+
+def test_a_new_top_starts_with_a_period_and_a_zero_one_can_be_left(uno):
+    """The active OCRnA is the TOP that counts, and not the one written."""
+    for pad in from_a:
+        pwm.start(uno, pad, pwm.FAST_TO_OCRA, 0, 100)
+        pwm.run(uno, 10)
+        uno.write_data(pad.compare_a, 5)
+        pwm.run(uno, 90)
+        assert uno.read_data(pad.counter) == 100
+        pwm.run(uno, 1 + 6)
+        assert uno.read_data(pad.counter) == 0
+
+        pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, 0, 0)
+        pwm.run(uno, 5)
+        assert uno.read_data(pad.counter) == 0
+        uno.write_data(pad.compare_a, 3)
+        pwm.run(uno, 1 + 3)
+        assert uno.read_data(pad.counter) == 3
+
+
+def test_a_top_that_shrinks_puts_the_pad_low_until_the_new_match(uno):
+    """Phase correct to 100, then to 50. The turn at 100 is above the new
+    compare, so the pad falls there and rises on the way down at 50."""
+    for pad in from_a:
+        pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, CLEAR, 100)
+        pwm.run(uno, 200)
+        uno.write_data(pad.compare_a, 50)
+        wanted = [1] * 101 + [0] * 50 + [1] * 200
+        assert pwm.levels(uno, pad, len(wanted)) == wanted
+
+
+def test_a_write_while_the_count_falls_to_a_smaller_top_waits_for_it(uno):
+    """The count turned at 100, and OCRnB written at 80 is not loaded until
+    the new top, 50. Nor does the pad move when the pair is inverted there."""
+    for pad in from_b:
+        for com, held in ((CLEAR, 0), (SET, 1)):
+            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, com, 20, top=100)
+            pwm.run(uno, 200)
+            uno.write_data(pad.compare_a, 50)
+            pwm.run(uno, 100 + 20)
+            assert uno.read_data(pad.counter) == 80
+            uno.write_data(pad.compare, 90)
+            assert pwm.levels(uno, pad, 31) == [held] * 31
+            assert pwm.levels(uno, pad, 100) == [1 - held] * 100
+
+            pwm.start(uno, pad, pwm.PHASE_CORRECT_TO_OCRA, com, 20, top=100)
+            pwm.run(uno, 200)
+            uno.write_data(pad.compare_a, 50)
+            pwm.run(uno, 100 + 20)
+            connect(uno, pad, CLEAR + SET - com, pwm.PHASE_CORRECT_TO_OCRA)
+            assert pwm.levels(uno, pad, 30) == [held] * 30
+
+
+def test_a_write_of_the_count_does_not_hide_a_turn(uno):
+    """Only a match is hidden. A count written to 0xFF still ends the period,
+    and one written to zero does not start it."""
+    for pad in pwm.PADS:
+        pwm.start(uno, pad, pwm.FAST, CLEAR, 50)
+        pwm.run(uno, 256 + 100)
+        uno.write_data(pad.counter, 0)
+        assert pwm.levels(uno, pad, 20) == [0] * 20
+        uno.write_data(pad.counter, 255)
+        assert pwm.levels(uno, pad, 3) == [0, 1, 1]
+
+
+def test_a_strobe_sets_up_a_pad_that_is_still_an_input(uno):
+    """How the datasheet says to give a pad its first level. COM 0 ignores the
+    strobe, and one write can strobe both units."""
+    for pad, other in (pwm.PADS[:2], pwm.PADS[2:]):
+        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0, output=False)
+        uno.write_data(pad.control_a, 0)
+        uno.write_data(pad.control_b, 0b11 << 6)
+        uno.write_data(pad.control_a, SET << 6 | SET << 4)
+        for unit in (pad, other):
+            port, bit = board.HEADER[unit.label]
+            uno.write_data(board.PORTS[port][1], 1 << bit)
+            assert pwm.read_pad(uno, unit.label) == 0, "strobed at COM 0"
+            uno.write_data(board.PORTS[port][1], 0)
+        uno.write_data(pad.control_b, 0b11 << 6)
+        for unit in (pad, other):
+            port, bit = board.HEADER[unit.label]
+            uno.write_data(board.PORTS[port][1], 1 << bit)
+            assert pwm.read_pad(uno, unit.label) == 1
+
+
+def test_a_reset_puts_the_pads_low(uno):
+    for pad in pwm.PADS:
+        held_at(uno, pad, 1, pwm.NORMAL)
+        pwm.start(uno, pad, pwm.NORMAL, SET, clock=0, port=1)
+        assert pwm.read_pad(uno, pad.label) == 0
+
+
+def test_a_timer_mapped_while_it_runs_takes_the_compares_it_finds(cpu, monkeypatch):
+    maps = {}
+    map_compare_timer = cpu.map_compare_timer
+
+    def record(**registers):
+        maps[registers["counter"]] = registers
+        map_compare_timer(**registers)
+
+    monkeypatch.setattr(cpu, "map_compare_timer", record)
+    board.install(cpu)
+    for pad in pwm.PADS:
+        pwm.start(cpu, pad, pwm.NORMAL, SET, 9)
+        map_compare_timer(**maps[pad.counter])
+        assert pwm.levels(cpu, pad, 12) == [0] * 10 + [1] * 2
diff --git a/tests/avr/test_compare_output.py b/tests/avr/test_compare_output.py
index f7be7b01..5d809c5f 100644
--- a/tests/avr/test_compare_output.py
+++ b/tests/avr/test_compare_output.py
@@ -119,10 +119,13 @@ def levels(cpu, pad: Pad, steps: int) -> list[int]:
 
 def expect(cpu, pad: Pad, waveform: list[int], **setup) -> None:
     """`waveform` for two whole periods, whatever PORTx says, and its inverse
-    from the other compare output."""
+    from the other compare output. A period goes by first: the pad is low at
+    reset, and the end of the first period is what puts it right.
+    `test_compare_latch.py` has that first period."""
     for port in (0, 1):
         for com in (CLEAR, SET):
             start(cpu, pad, com=com, port=port, **setup)
+            run(cpu, len(waveform))
             wanted = [level ^ (com == SET) for level in waveform]
             assert levels(cpu, pad, 2 * len(waveform)) == 2 * wanted, (
                 pad.label, com, port, setup)
@@ -238,12 +241,15 @@ def test_the_timer_drives_its_own_pad_and_no_other(uno):
 
 
 def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
-    """COM 0 is a pad left to the port. The others are the compare outputs
-    `core/avr/cpu.h` lists as not modelled. Fails if `with_compare_outputs`
-    takes COM 1 for a PWM output, or drops its test of the mode."""
+    """COM 0 is a pad left to the port, and so is COM 1 in a PWM mode, but for
+    OCnA where OCRnA is TOP. Fails if `connection_a` or `connection_b` drops
+    its test of the mode."""
     for pad in PADS:
-        for mode, com in ((FAST, 0), (PHASE_CORRECT, 0), (FAST_TO_OCRA, 1),
-                          (NORMAL, CLEAR), (NORMAL, SET), (CTC, CLEAR)):
+        unconnected = [(mode, 0) for mode in (NORMAL, CTC, FAST, PHASE_CORRECT)]
+        unconnected += [(FAST, 1), (PHASE_CORRECT, 1)]
+        if pad.compare != pad.compare_a:
+            unconnected += [(FAST_TO_OCRA, 1), (PHASE_CORRECT_TO_OCRA, 1)]
+        for mode, com in unconnected:
             for port in (0, 1):
                 start(uno, pad, mode, com, port=port, top=200)
                 assert levels(uno, pad, 520) == [port] * 520, (pad, mode, com)
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index ebd2daef..2d65e2bf 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -69,15 +69,13 @@ models and what neither does.
 
 **Timer 2 is the third**, added by OH-436 for `tone()`, which toggles its pin
 from this timer's compare interrupt and was silent without it. It and timer 0
-are one mechanism in the core. A new `OCRnA` or `OCRnB` takes effect at once,
-where the part's PWM modes hold it back until the count turns. `ASSR`'s
-external clock, `GTCCR`'s prescaler reset and `PRR`'s switches for the timers
-store what is written and do nothing.
-
-**Timers 0 and 2 drive their four pads** (OH-449). A program that reads `PINx`
-on a pad `analogWrite` has taken sees it go high and low, as it does on the
-part. `core/avr/cpu.h`'s `CompareTimer` lists the compare outputs that are not
-driven.
+are one mechanism in the core. `ASSR`'s external clock, `GTCCR`'s prescaler
+reset and `PRR`'s switches for the timers store what is written and do nothing.
+
+**Timers 0 and 2 drive their four pads** (OH-449, OH-470). A program that reads
+`PINx` on a pad `analogWrite` has taken sees it go high and low, as it does on
+the part, and so does one that has a timer toggle, clear or set the pad on a
+match. `core/avr/cpu.h`'s `CompareTimer` says what moves a pad.
 
 **Timer 1 is the fourth**, added by OH-438 for the libraries that own it:
 `Servo` moves its pins from this timer's compare interrupt, and `TimerOne`
```

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-449 is on master (ABI 16). OH-452 is in progress and holds core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py, so this claims only its two test files until OH-452 is done, and the patch (8817cf66 on local branch oh-478-on-oh-469, tested on master 80e08fbc) is moved onto today's core meanwhile.

**Note 2026-12-25:** The order for core/avr is agreed with the other sessions: OH-452, OH-464, OH-458, OH-456, OH-470, OH-469. This takes no ABI number. The patch applies without a conflict on top of OH-452, OH-464 and OH-458. OH-449 landed with one test the patch did not know, tests/avr/test_pin_interrupts.py's edge of a stopped timer's pad: it took a write of OCR2B, TCNT2 or COM2B from 2 to 3 to move the pad at once, which a latched output does not do. It now holds what does move it, COM2B off and an FOC2B strobe, so that file is claimed too.
