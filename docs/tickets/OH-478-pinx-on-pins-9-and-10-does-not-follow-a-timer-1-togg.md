---
id: OH-478
title: PINx on pins 9 and 10 does not follow a timer 1 toggle, or a match outside
  PWM
status: in-progress
priority: P2
owner: worker/oh-478
created: '2026-12-24'
touches:
- tests/avr/test_timer1_latch.py
- core/avr/cpu.h
- core/avr/cpu.cc
- tests/avr/test_timer1_output.py
- tests/avr/test_pin_interrupts.py
---

Left out of OH-469, whose change gives pins 9 and 10 the level of timer 1's compare outputs in its PWM modes. What is left is what OH-470 did for timers 0 and 2 in core/avr/{cpu.h,cpu.cc}: OC1A and OC1B held in a bit each that a match, a turn of a PWM mode or an FOC1x strobe moves, so that a pad toggled, cleared or set on a match in normal mode or CTC (modes 0, 4 and 12) reads through PINx, and so that a toggle on OC1A works in the PWM modes the datasheet gives it. Done when, with timer 1 in CTC, COM1A at 1 and OCR1A at 99, PINB bit 1 is a square wave of 200 ticks; when COM1x at 2 and 3 in normal mode and CTC move the pad at the first match and at no other; when FOC1A and FOC1B in TCCR1C move the pad and raise no flag, and do nothing in a PWM mode; and when the PWM tests of OH-469 still pass. Take it after OH-470 and OH-469. Files it needs: core/avr/{cpu.h,cpu.cc} and webui/boards/atmega328p.py, not claimed here because tickets queued before it hold them.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It goes on top of OH-469 and OH-470, which are both blocked and not on master, and they go on top of OH-449, which is open and not on master. On origin/master today core/avr has no compare output for any timer (cpu.h still says no mode drives OC1A or OC1B), so there is nothing for this to latch, and the last condition, that OH-469's PWM tests still pass, has no tests to run. Nothing was changed. Take it once OH-449, OH-469 and OH-470 have landed.

## Milestones

- [ ] With timer 1 in CTC (modes 4 and 12), COM1A at 1 and OCR1A at 99, PINB bit 1 is a square wave of 200 ticks, and pin 10 toggles at OCR1B the same way: tests in tests/avr/test_timer1_latch.py pass, and fail on the core as OH-469 leaves it.
- [ ] In normal mode and in CTC, COM1x at 2 and at 3 move the pad at the first match and at no other: tests in the same file pass.
- [ ] FOC1A and FOC1B in TCCR1C move the pad outside PWM, raise no flag and read zero, and do nothing in a PWM mode: a test in the same file passes.
- [ ] COM1A at 1 toggles OC1A in the PWM modes the datasheet gives it, and leaves the pin to its port in the others: a test sweeps the modes.
- [ ] The PWM tests of OH-469 (tests/avr/test_timer1_output.py) still pass, and so do the whole suite and every checker that runs here, on the change on top of OH-449, OH-470 and OH-469.
- [ ] The change is on origin/master.

**Note 2026-12-24:** Taken. OH-449, OH-470 and OH-469 are not on master, so the change is written on top of their three commits, rebased onto master 80e08fbc in a copy, and does not land before them. This ticket claims only its new test file.

**Note 2026-12-25:** Blocked, waiting for OH-449, OH-470 and OH-469 to land, in that order. The change is written, reviewed and tested, and none of it is on master. It is commit 16fc63f9 on the local branch `oh-478-on-oh-469`, and the same commit is the patch at the end of this ticket. The milestones are ticked from that branch.

## Where it stands, 2026-12-25

**The branch holds four commits on master 80e08fbc**, so whoever lands the three before this one need not rebase them again:

| Commit | Ticket | What was changed to fit it on that master |
|---|---|---|
| ceb742fc | OH-449 | ABI 16. The pad levels go into `Cpu::pin_levels`, and a step asks `note_pins` after the timers have ticked, so the pin interrupts see an edge a timer makes. OH-470's note says this part had not been run; tests/avr/test_pin_interrupts.py has a test of it now. |
| 8817cf66 | OH-470 | Nothing more. |
| 3099c4dd | OH-469 | ABI 17. |
| 16fc63f9 | OH-478 | This change. It takes no ABI number. |

The messages of ceb742fc and 3099c4dd still name the older ABI numbers 12 and 13. Set both numbers again if master has moved on from 15: two equal bumps merge without a conflict.

### What it does

- OC1A and OC1B are a bit each, in the `CompareUnit` timers 0 and 2 already have. A match, the turn of a PWM mode that loads OCR1x, or an FOC1x strobe outside PWM moves it, and nothing else does.
- `CompareUnit::turn` is the rule OH-470 had inside `tick_compare_timer`, now used by both timers. `with_timer16_outputs`, which worked the level out from the count, is gone.
- COM1A at 1 toggles pin 9 in modes 9, 11, 14 and 15. In the other PWM modes, and for pin 10 in all of them, the pad is its port's.
- The datasheet is silent or contradicts itself in a few places. The comment on `Timer16` in core/avr/cpu.h lists them with the choice made. One is mode 14: table 15-3 has pin 9 toggle there and section 15.9.3 does not.

### What was run

- **Without the change:** on 3099c4dd, 14 tests of test_timer1_latch.py and test_timer1_output.py fail, the square wave among them.
- **With it:** the whole pytest and every checker pass. check_board_contract, check_layering and check_part_schemas skip for want of a PICSimLab source checkout.
- **34 one-line changes to the new C++** each fail a test.
- **An opus review** refused it once, because one of those changes was not caught: dropping the `has_timer16_` test lets a timer that `configure` has unmapped go on driving its pads. There is a test for it now, and the second review approved. The reviewer also compared timer 1's pads with a model of their own over 3000 random runs in all sixteen modes, at the undivided clock, and the 8-bit timers with the core before the change over 400, and found no difference.
- **The expectations of test_timer1_output.py:** one period goes by before a waveform is read, because OC1x is 0 at reset. The waveforms are the ones OH-469 wrote. The cases that said a toggle, or a match outside PWM, reads the port are gone, since those are the outputs this change adds.

### Seen and left alone

- `map_timer16` on a timer that is already running leaves both compares at 0 until the next write, where `map_compare_timer` loads them. No board does that.
- In mode 11, an OCR1A lowered while the count is up may toggle pin 9 once more on the way down. That is read from the code, not run, and the datasheet does not settle it.

### Landing

Once OH-469 is on master:

1. Claim core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py (its docstring), tests/avr/test_timer1_output.py and tests/avr/test_pin_interrupts.py beside the test file this ticket has.
2. `git cherry-pick 16fc63f9`, or `git apply -3` the patch below.
3. `python3 tools/build_core.py`, then pytest and the checkers.

## The patch

Commit 16fc63f9 of `oh-478-on-oh-469`, on 3099c4dd.

```diff
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index f9bb9e51..61c49e16 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -496,36 +496,25 @@ const Waveform& Cpu::waveform() const {
     return kWaveforms[(a & 0x03) | ((b >> 1) & 0x0C)];
 }
 
-uint8_t Cpu::with_timer16_outputs(uint16_t pin, uint8_t output) const {
-    if (!has_timer16_ || waveform().slope == Slope::Clear) {
-        return output;
-    }
-    const Timer16State& state = timer16_state_;
-    // A match changes the pad on the tick that leaves the value, so the
-    // matching count still has the level from before it: the one under the
-    // match on the way up, and the one above it on the way down. The bottom,
-    // where the count turns, belongs to the way down.
-    const bool rising = waveform().slope == Slope::Fast ||
-                        (!state.counting_down && state.count != 0);
-    const uint8_t control = data_[timer16_.registers];
-    const auto drive = [&](const ComparePad& pad, uint8_t connection,
-                           uint16_t compare) {
-        // Two is non-inverting and three is the same waveform inverted.
-        if (pad.pin != pin || connection < 2) {
-            return;
-        }
-        const bool under = rising ? state.count <= compare : state.count < compare;
-        const bool high = under == (connection == 2);
-        output = static_cast<uint8_t>(high ? output | pad.mask : output & ~pad.mask);
-    };
-    drive(timer16_.pad_a, control >> 6, state.compare_a);
-    drive(timer16_.pad_b, (control >> 4) & 0x03, state.compare_b);
-    return output;
+uint8_t Cpu::timer16_connection_a() const {
+    const uint8_t connection = data_[timer16_.registers] >> 6;
+    // Of the PWM modes, a toggle works where OCR1A is the top, and in fast PWM
+    // to ICR1.
+    const Waveform& wave = waveform();
+    const bool toggles =
+        wave.slope == Slope::Clear || wave.top == Waveform::CompareA ||
+        (wave.slope == Slope::Fast && wave.top == Waveform::Capture);
+    return connection == 1 && !toggles ? 0 : connection;
+}
+
+uint8_t Cpu::timer16_connection_b() const {
+    const uint8_t connection = (data_[timer16_.registers] >> 4) & 0x03;
+    return connection == 1 && waveform().slope != Slope::Clear ? 0 : connection;
 }
 
 void Cpu::load_timer16_compares() {
-    timer16_state_.compare_a = timer16_word(kCompareA);
-    timer16_state_.compare_b = timer16_word(kCompareB);
+    timer16_state_.a.compare = timer16_word(kCompareA);
+    timer16_state_.b.compare = timer16_word(kCompareB);
 }
 
 void Cpu::write_timer16(uint16_t offset, uint8_t value) {
@@ -559,7 +548,17 @@ void Cpu::write_timer16(uint16_t offset, uint8_t value) {
         break;
     }
     case kControlC:
-        return;  // the force-compare strobes, which read zero
+        // FOC1A and FOC1B, which read zero. Outside the PWM modes a strobe is a
+        // match on the pad: it raises no flag and does not clear the count.
+        if (waveform().slope == Slope::Clear) {
+            if (value & 1u << 7) {
+                state.a.match(timer16_connection_a(), true);
+            }
+            if (value & 1u << 6) {
+                state.b.match(timer16_connection_b(), true);
+            }
+        }
+        return;
     case kControlB:
         value &= 0xDF;  // bit 5 here, and 3 and 2 of TCCR1A, are reserved
         break;
@@ -599,15 +598,18 @@ void Cpu::tick_timer16() {
     state.match_blocked = false;
 
     uint8_t raised = 0;
-    if (matching && state.count == state.compare_a) {
+    const uint16_t left = state.count;
+    const bool matched_a = matching && left == state.a.compare;
+    if (matched_a) {
         raised |= 1u << kCompareABit;
     }
-    if (matching && state.count == state.compare_b) {
+    const bool matched_b = matching && left == state.b.compare;
+    if (matched_b) {
         raised |= 1u << kCompareBBit;
     }
 
     const uint16_t top = wave.top == Waveform::Fixed      ? wave.fixed
-                         : wave.top == Waveform::CompareA ? state.compare_a
+                         : wave.top == Waveform::CompareA ? state.a.compare
                          : timer16_word(kInputCapture);
     // A top held in a register is a match like any other, and a write to the
     // count takes it away too: the datasheet has the count go on to 0xFFFF.
@@ -640,8 +642,20 @@ void Cpu::tick_timer16() {
     if (at_top && wave.top == Waveform::Capture) {
         raised |= 1u << kCaptureBit;
     }
+    // A match at the bottom is on the way up, a top of zero included.
+    const bool rising = !state.counting_down || left == 0;
+    const uint8_t connected_a = timer16_connection_a();
+    const uint8_t connected_b = timer16_connection_b();
+    if (matched_a) {
+        state.a.match(connected_a, rising);
+    }
+    if (matched_b) {
+        state.b.match(connected_b, rising);
+    }
     if (reload) {
         load_timer16_compares();
+        state.a.turn(connected_a, one_slope, left);
+        state.b.turn(connected_b, one_slope, left);
     }
     data_[timer16_.flag] |= raised;
 }
@@ -717,6 +731,10 @@ uint8_t Cpu::with_compare_outputs(uint16_t pin, uint8_t output) const {
         drive(mapped.map.pad_a, connection_a(mapped.map), mapped.a.level);
         drive(mapped.map.pad_b, connection_b(mapped.map), mapped.b.level);
     }
+    if (has_timer16_) {
+        drive(timer16_.pad_a, timer16_connection_a(), timer16_state_.a.level);
+        drive(timer16_.pad_b, timer16_connection_b(), timer16_state_.b.level);
+    }
     return output;
 }
 
@@ -730,6 +748,17 @@ void Cpu::CompareUnit::match(uint8_t connection, bool rising) {
     }
 }
 
+void Cpu::CompareUnit::turn(uint8_t connection, bool one_slope, uint16_t count) {
+    // One slope starts its period high. Two put the pad on the side of the
+    // match that the new compare is on, which is how it comes right when the
+    // compare moved past the count. A compare of zero is low throughout, a top
+    // of zero included.
+    const bool high = one_slope || (compare != 0 && count <= compare);
+    if (connection >= 2) {
+        level = high == (connection == 2);
+    }
+}
+
 void Cpu::load_compares(MappedCompareTimer& mapped) const {
     mapped.a.compare = data_[mapped.map.compare_a];
     mapped.b.compare = data_[mapped.map.compare_b];
@@ -831,20 +860,8 @@ void Cpu::tick_compare_timer(MappedCompareTimer& mapped) {
     }
     if (loads) {
         load_compares(mapped);
-        // Both turns set the pad whatever a match on the same tick did. The
-        // bottom of fast PWM starts it high. The top of phase correct puts it
-        // on the side of the match the new compare is on, which is how the pad
-        // comes right when the compare moved past the count. A compare of zero
-        // is low throughout, a top of zero included.
-        const auto turn = [&](CompareUnit& unit, uint8_t connection) {
-            const bool high =
-                !phase_correct || (unit.compare != 0 && left <= unit.compare);
-            if (connection >= 2) {
-                unit.level = high == (connection == 2);
-            }
-        };
-        turn(mapped.a, connected_a);
-        turn(mapped.b, connected_b);
+        mapped.a.turn(connected_a, !phase_correct, left);
+        mapped.b.turn(connected_b, !phase_correct, left);
     }
 
     data_[timer.counter] = static_cast<uint8_t>(count);
@@ -1484,8 +1501,7 @@ uint8_t Cpu::pin_levels(const Port& port) const {
     const uint8_t direction = data_[port.direction];
     const uint8_t output = data_[port.output];
     const uint8_t input = input_levels(port, output);
-    const uint8_t driven =
-        with_timer16_outputs(port.pin, with_compare_outputs(port.pin, output));
+    const uint8_t driven = with_compare_outputs(port.pin, output);
     return static_cast<uint8_t>((driven & direction) | (input & ~direction));
 }
 
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index 2f57ac51..bb3c4d4b 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -251,26 +251,26 @@ struct CompareTimer {
 /// sets its flag one count later, which is the datasheet's timing and why
 /// clear-on-compare takes OCR1A + 1 counts.
 ///
-/// In a PWM mode a pad whose compare output is non-inverting or inverting reads
-/// the level the count makes with the OCR1x in force, where its DDRx bit is
-/// set. It is worked out when the pad is read, so a program that writes TCNT1
-/// or the mode in the middle of a period, or that never starts the clock, sees
-/// at once a level the part would reach later or not at all.
+/// The pads are moved as `CompareTimer` says of the 8-bit timers', by a match,
+/// by the turn that loads OCR1x and by the FOC1x strobes in TCCR1C, which act
+/// only outside the PWM modes. In those, a toggle is OC1A's alone, and works
+/// where OCR1A is the top and in fast PWM to ICR1. Anywhere else the pad is its
+/// port's.
 ///
 /// ## What is not
 ///
-/// - The other compare outputs: a toggle in any mode, and a set or clear on
-///   match in the modes that are not PWM. A pad given one reads its PORTx.
 /// - Input capture. Nothing is wired to ICP1.
 /// - The T1 pin: a clock select naming it is a stopped timer.
-/// - The force-compare strobes, which only act on the outputs above. They read
-///   zero, as they do on the part.
 /// - GTCCR's prescaler reset, and PRR's bit that stops this timer's clock.
 ///
-/// Three cases the datasheet leaves open. A 0 written to a count on its way
+/// Five cases the datasheet leaves open. A 0 written to a count on its way
 /// down is taken for the bottom. A two-slope mode entered above its top, going
-/// up, goes on to 0xFFFF as after any missed top. And fast PWM that missed its
-/// top wraps at 0xFFFF without TOV1 and without loading OCR1x.
+/// up, goes on to 0xFFFF as after any missed top. Fast PWM that missed its top
+/// wraps at 0xFFFF without TOV1, without loading OCR1x and without turning the
+/// pads. Mode 13 is reserved, and drives the pads as normal mode does. And the
+/// toggle in mode 14 is table 15-3's, where section 15.9.3 has mode 15 only.
+/// A compare above TOP, and a strobe just before the tick of a match, do what
+/// `CompareTimer` says they do.
 struct Timer16 {
     /// TCCR1A, as a DATA address. The rest of the block follows it at the
     /// offsets below, on every part of this family.
@@ -964,16 +964,21 @@ private:
 
     uint64_t restarted_ = 0;   //< `executed_` at the last reset of the part
 
-    /// Half of a `CompareTimer`: one compare register and its output.
+    /// Half of a timer: one compare register and its output.
     struct CompareUnit {
         /// What the count is compared with. Different from OCRnx only in the
-        /// PWM modes, from a write until the next wrap or top.
-        uint8_t compare = 0;
+        /// PWM modes, from a write until the mode next loads it: at the wrap,
+        /// the top or the bottom.
+        uint16_t compare = 0;
         /// The OCnx register: the level the timer gives the pad.
         bool level = false;
 
         /// A match, or a strobe standing in for one, by the COMnx bits.
         void match(uint8_t connection, bool rising);
+
+        /// The turn of a PWM mode that has just loaded `compare`, whatever a
+        /// match on the same tick did. `count` is the one the turn is at.
+        void turn(uint8_t connection, bool one_slope, uint16_t count);
     };
 
     /// A `CompareTimer`, and what it holds that `data_` does not.
@@ -1006,11 +1011,8 @@ private:
         /// And the count after it matches nothing, a top held in a register
         /// included.
         bool match_blocked = false;
-        /// What the count is compared with. Different from OCR1A and OCR1B
-        /// only in the PWM modes, from a write until the mode next loads
-        /// them: at the wrap, the top or the bottom.
-        uint16_t compare_a = 0;
-        uint16_t compare_b = 0;
+        CompareUnit a{};
+        CompareUnit b{};
     };
     Timer16State timer16_state_;
 
@@ -1035,17 +1037,17 @@ private:
     void write_compare_timer(MappedCompareTimer& mapped, uint16_t address,
                              uint8_t value);
     void tick_compare_timer(MappedCompareTimer& mapped);
-    /// `output`, a port's PORTx, with the bits of the pads the 8-bit timers
-    /// are driving replaced by the levels they drive.
+    /// `output`, a port's PORTx, with the bits of the pads the timers are
+    /// driving replaced by the levels they drive.
     uint8_t with_compare_outputs(uint16_t pin, uint8_t output) const;
 
     bool in_timer16(uint16_t address) const;
     /// Instructions per count of timer 1; zero when its clock is stopped.
     uint16_t timer16_prescaler() const;
     const Waveform& waveform() const;
-    /// `output`, a port's PORTx, with the bits of the pads timer 1 is driving
-    /// replaced by the levels its count makes.
-    uint8_t with_timer16_outputs(uint16_t pin, uint8_t output) const;
+    /// COM1A or COM1B, and zero where the mode leaves the pad to its port.
+    uint8_t timer16_connection_a() const;
+    uint8_t timer16_connection_b() const;
     /// One of timer 1's 16-bit registers as `data_` holds it.
     uint16_t timer16_word(uint16_t offset) const;
     /// Put OCR1A and OCR1B in force.
diff --git a/tests/avr/test_pin_interrupts.py b/tests/avr/test_pin_interrupts.py
index e9aedd2e..3137e09e 100644
--- a/tests/avr/test_pin_interrupts.py
+++ b/tests/avr/test_pin_interrupts.py
@@ -329,7 +329,7 @@ def test_an_edge_timer_1_makes_on_its_pad_counts(uno):
     uno.write_data(board.OCR1A, 99)
     uno.write_data(board.TCCR1A, 0b1000_0001)  # COM1A1, and 8-bit fast PWM
     uno.write_data(board.TCCR1B, 0b1001)       # a count for each instruction
-    while uno.read_data(board.TCNT1) != 10:    # clear of either edge
+    for _ in range(256 + 10):    # the first period starts low, and has one edge
         uno.step()
     uno.write_data(board.PCMSK0, 1 << 1)
     uno.write_data(board.PCIFR, 1)
diff --git a/tests/avr/test_timer1_latch.py b/tests/avr/test_timer1_latch.py
new file mode 100644
index 00000000..ae29b9b7
--- /dev/null
+++ b/tests/avr/test_timer1_latch.py
@@ -0,0 +1,279 @@
+# OpenHardware — timer 1's compare outputs hold their level (OH-478).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# What `test_compare_latch.py` asks of timers 0 and 2, of timer 1. A match, the
+# turn that loads OCR1x or a FOC1x strobe moves the pad, and a program's other
+# writes do not. `test_timer1_output.py` has the steady waveforms.
+#
+# One count is one step throughout.
+
+import pytest
+
+from tests.avr.test_compare_output import levels, read_pad
+from tests.avr.test_timer1 import read16, run, write16
+from tests.avr.test_timer1_output import (
+    CLEAR, ICR1, NOT_PWM, OCR1A, ONE_SLOPE, PADS, PIN_9, PIN_10, SET, TOP,
+    TWO_SLOPES, start, waveform)
+from webui.boards import atmega328p as board
+
+TOGGLE = 1
+TCCR1C = board.TCCR1A + 2
+
+
+@pytest.fixture
+def uno(cpu):
+    board.install(cpu)
+    return cpu
+
+
+def connect(cpu, pad, com, mode) -> None:
+    """The control registers alone, with the clock running."""
+    cpu.write_data(board.TCCR1A, com << pad.com_shift | mode & 3)
+    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | 1)
+
+
+def strobe(cpu, *pads) -> None:
+    """FOC1A is bit 7 of TCCR1C and FOC1B bit 6."""
+    cpu.write_data(TCCR1C, sum(1 << 7 if pad == PIN_9 else 1 << 6 for pad in pads))
+
+
+def held_at(cpu, pad, level, mode, com, compare, *, top=TOP) -> None:
+    """`start` with the pad put at `level` by a strobe, its port the other way."""
+    start(cpu, pad, 12, SET if level else CLEAR, compare, top=top,
+          port=1 - level, clock=0)
+    strobe(cpu, pad)
+    assert read_pad(cpu, pad.label) == level
+    connect(cpu, pad, com, mode)
+
+
+# --- a match -----------------------------------------------------------------
+
+
+def test_a_toggled_pad_is_a_square_wave_in_clear_on_compare(uno):
+    """Half a period is TOP + 1 counts, so 99 makes a wave of 200, and OCR1x
+    says where in it the edges fall."""
+    for mode, held_in in ((4, OCR1A), (12, ICR1)):
+        for pad in PADS:
+            for top in (0, 1, 99, 1000):
+                for compare in ({top} if pad.compare == held_in
+                                else {0, top // 2, top}):
+                    for port in (0, 1):
+                        start(uno, pad, mode, TOGGLE, compare, top=top, port=port)
+                        wanted = [(step + top - compare) // (top + 1) & 1
+                                  for step in range(4 * (top + 1))]
+                        assert levels(uno, pad, len(wanted)) == wanted, (
+                            pad.label, mode, top, compare, port)
+
+
+def test_a_compare_past_the_top_toggles_nothing(uno):
+    for mode, pad in ((4, PIN_10), (12, PIN_9), (12, PIN_10)):
+        start(uno, pad, mode, TOGGLE, 10, top=9, port=1)
+        assert levels(uno, pad, 60) == [0] * 60, (mode, pad.label)
+
+
+def test_outside_pwm_a_pad_moves_at_the_first_match(uno):
+    """To the level it is given, where neither the next match nor the wrap moves
+    it. A toggled one goes back when the count has come round."""
+    for pad in PADS:
+        for mode in NOT_PWM:
+            for com, level in ((CLEAR, 0), (SET, 1)):
+                held_at(uno, pad, 1 - level, mode, com, 9, top=9)
+                wanted = [1 - level] * 10 + [level] * 40
+                assert levels(uno, pad, 50) == wanted, (pad.label, mode, com)
+        for mode in (0, 13):
+            start(uno, pad, mode, TOGGLE, 9)
+            assert levels(uno, pad, 50) == [0] * 10 + [1] * 40, (pad.label, mode)
+            write16(uno, board.TCNT1, 0xFFFE)
+            # A step for the write, two to the wrap and ten to the match's end.
+            assert levels(uno, pad, 20) == [1] * 13 + [0] * 7, (pad.label, mode)
+
+
+def test_pin_9_toggles_in_the_four_pwm_modes_that_let_it(uno):
+    """Once a period: at the top where that is OCR1A, and at OCR1A in fast PWM
+    to ICR1."""
+    for mode, compare, period in (
+            (9, TOP, 2 * TOP), (11, TOP, 2 * TOP), (15, TOP, TOP + 1),
+            (14, 0, TOP + 1), (14, 100, TOP + 1), (14, TOP, TOP + 1)):
+        for port in (0, 1):
+            start(uno, PIN_9, mode, TOGGLE, compare, port=port)
+            wanted = [(step + period - compare - 1) // period & 1
+                      for step in range(4 * period)]
+            assert levels(uno, PIN_9, len(wanted)) == wanted, (mode, compare)
+
+
+def test_a_match_that_a_write_of_the_count_hides_does_not_move_the_pad(uno):
+    for pad in PADS:
+        start(uno, pad, 0, SET, 9)
+        write16(uno, board.TCNT1, 9)
+        assert levels(uno, pad, 20) == [0] * 20
+        write16(uno, board.TCNT1, 8)
+        assert levels(uno, pad, 4) == [0, 0, 0, 1]
+
+
+# --- a strobe ----------------------------------------------------------------
+
+
+def test_a_strobe_is_a_match_on_the_pad_and_on_nothing_else(uno):
+    for pad in PADS:
+        for mode in NOT_PWM:
+            for com, after in ((TOGGLE, [1, 0]), (SET, [1, 1]), (CLEAR, [0, 0])):
+                start(uno, pad, mode, com, 0, clock=0)
+                write16(uno, board.TCNT1, 7)
+                for level in after:
+                    strobe(uno, pad)
+                    assert read_pad(uno, pad.label) == level, (pad.label, mode, com)
+                assert read16(uno, board.TCNT1) == 7
+                assert uno.read_data(board.TIFR1) == 0
+                assert uno.read_data(TCCR1C) == 0
+
+
+def test_a_strobe_moves_its_own_pad_only(uno):
+    for strobed in ((PIN_9,), (PIN_10,), PADS):
+        start(uno, PIN_9, 0, SET, 128, clock=0)
+        uno.write_data(board.DDRB, 0b110)
+        uno.write_data(board.TCCR1A, SET << 6 | SET << 4)
+        strobe(uno, *strobed)
+        for pad in PADS:
+            assert read_pad(uno, pad.label) == (pad in strobed)
+
+
+def test_a_strobe_in_a_pwm_mode_does_nothing(uno):
+    for pad in PADS:
+        for mode in (*TWO_SLOPES, *ONE_SLOPE):
+            start(uno, pad, mode, SET, 100, clock=0)
+            strobe(uno, pad)
+            assert read_pad(uno, pad.label) == 0, (pad.label, mode)
+
+
+def test_a_strobe_sets_up_a_pad_that_is_still_an_input(uno):
+    """How the datasheet says to give a pad its first level. COM 0 ignores the
+    strobe."""
+    for pad in PADS:
+        for com, level in ((0, 0), (SET, 1)):
+            start(uno, pad, 0, com, 128, clock=0, output=False)
+            strobe(uno, pad)
+            connect(uno, pad, SET, 0)
+            uno.write_data(board.DDRB, 0b110)
+            assert read_pad(uno, pad.label) == level, (pad.label, com)
+
+
+# --- what does not move a pad ------------------------------------------------
+
+
+def test_a_write_between_matches_leaves_the_pad_alone(uno):
+    """A pad set at count 9 in clear-on-compare, then each write that would have
+    moved a level worked out from the count."""
+    for pad in PADS:
+        def toggled():
+            start(uno, pad, 4, TOGGLE, 9, top=9)
+            run(uno, 12)
+            assert read_pad(uno, pad.label) == 1
+
+        for address, value in ((pad.compare, 200), (pad.compare, 3),
+                               (board.TCNT1, 0), (board.TCNT1, 1000)):
+            toggled()
+            write16(uno, address, value)
+            assert read_pad(uno, pad.label) == 1, (pad.label, address, value)
+        for mode in range(16):
+            for com in (CLEAR, SET):
+                toggled()
+                connect(uno, pad, com, mode)
+                assert read_pad(uno, pad.label) == 1, (pad.label, mode, com)
+
+
+# --- the turns of the PWM modes ----------------------------------------------
+
+
+def test_a_new_duty_cycle_starts_at_the_turn_that_loads_it(uno):
+    """The wrap of fast PWM, the top of phase correct and the bottom of phase
+    and frequency correct. The compare may have moved past the count there, and
+    then the pad moves with no match."""
+    for mode, load in ((14, TOP + 1), (10, TOP + 1), (8, 2 * TOP + 1)):
+        for pad in PADS:
+            for old, new in ((200, 50), (50, 200), (TOP, 50), (50, TOP),
+                             (50, 0), (0, 50), (TOP, 0), (0, TOP)):
+                for com in (CLEAR, SET):
+                    start(uno, pad, mode, com, old)
+                    before, after = (waveform(mode, each, TOP) for each in (old, new))
+                    period = len(before)
+                    run(uno, period + 100)
+                    write16(uno, pad.compare, new)
+                    wanted = (2 * before)[:load] + (3 * after)[load:]
+                    wanted = [level ^ (com == SET) for level in wanted[100:]]
+                    assert levels(uno, pad, len(wanted)) == wanted, (
+                        pad.label, mode, old, new, com)
+
+
+def test_phase_correct_started_past_its_compare_comes_right_at_the_top(uno):
+    """The match on the way up is missed, so the pad is high until the top puts
+    it low."""
+    for pad in PADS:
+        held_at(uno, pad, 1, 10, CLEAR, 50)
+        write16(uno, board.TCNT1, TOP - 5)
+        run(uno, 1)                              # which the write takes
+        assert levels(uno, pad, 10) == [1] * 6 + [0] * 4
+
+
+def test_a_top_of_zero_holds_a_two_slope_pad(uno):
+    """The count stands at 0. A compare of 0 is low and any other is high."""
+    for pad in PADS:
+        for mode in (8, 10):
+            for compare in (0, 5):
+                for com in (CLEAR, SET):
+                    start(uno, pad, mode, com, compare, top=0)
+                    run(uno, 3)
+                    wanted = (compare > 0) ^ (com == SET)
+                    assert levels(uno, pad, 20) == [wanted] * 20, (
+                        pad.label, mode, compare, com)
+
+
+def test_fast_pwm_that_missed_its_top_wraps_without_a_turn(uno):
+    """Nothing loads OCR1x there or starts the pad high."""
+    for pad in PADS:
+        start(uno, pad, 14, CLEAR, 50)
+        run(uno, TOP + 1 + 100)
+        write16(uno, board.TCNT1, 0xFFFE)
+        # A step for the write, two to the wrap and a period to the turn.
+        assert levels(uno, pad, 3 + TOP + 2) == [0] * (3 + TOP + 1) + [1]
+
+
+def test_leaving_the_pwm_modes_ends_the_buffering(uno):
+    """A compare written in fast PWM and not yet loaded is the one that counts
+    as soon as the mode is not PWM."""
+    for pad in PADS:
+        start(uno, pad, 14, SET, 200)
+        run(uno, 5)
+        write16(uno, pad.compare, 9)
+        connect(uno, pad, SET, 0)
+        assert levels(uno, pad, 10) == [0] * 5 + [1] * 5
+
+
+def test_the_first_period_after_a_reset_starts_low(uno):
+    """OC1x is zero at reset, and the turn that starts a period is one the count
+    has to come round to, so a pad that is not inverted waits for it."""
+    for pad in PADS:
+        for mode, com, wanted in (
+                (5, CLEAR, [0] * 256 + [1] * 51),
+                (5, SET, [0] * 51 + [1] * 205 + [0] * 51),
+                (1, CLEAR, [0] * 461 + [1] * 100),
+                (1, SET, [0] * 51 + [1] * 410 + [0] * 100)):
+            start(uno, pad, mode, com, 50, port=1)
+            assert levels(uno, pad, len(wanted)) == wanted, (pad.label, mode, com)
+
+
+def test_a_reset_puts_the_pads_low(uno):
+    for pad in PADS:
+        held_at(uno, pad, 1, 0, SET, 128)
+        start(uno, pad, 0, SET, 128, clock=0, port=1)
+        assert read_pad(uno, pad.label) == 0
+
+
+def test_configure_takes_the_pads_from_the_timer(uno):
+    uno.configure(uno.program_words, uno.data_bytes)
+    uno.map_port(pin=board.PINB, direction=board.DDRB, output=board.PORTB)
+    uno.write_data(board.TCCR1A, CLEAR << PIN_9.com_shift | CLEAR << PIN_10.com_shift)
+    for register in (board.DDRB, board.PORTB):
+        uno.write_data(register, 0b110)
+    assert uno.read_data(board.PINB) == 0b110, "plain bytes and a plain port again"
diff --git a/tests/avr/test_timer1_output.py b/tests/avr/test_timer1_output.py
index 469aeb68..4caeca25 100644
--- a/tests/avr/test_timer1_output.py
+++ b/tests/avr/test_timer1_output.py
@@ -39,7 +39,7 @@ CLEAR, SET = 0b10, 0b11
 ICR1, OCR1A = board.ICR1, board.OCR1A
 TWO_SLOPES = {1: 0xFF, 2: 0x1FF, 3: 0x3FF, 8: ICR1, 9: OCR1A, 10: ICR1, 11: OCR1A}
 ONE_SLOPE = {5: 0xFF, 6: 0x1FF, 7: 0x3FF, 14: ICR1, 15: OCR1A}
-NOT_PWM = (0, 4, 12, 13)
+NOT_PWM = (0, 4, 12, 13)      # 13 is reserved, and counts as 0 does
 
 #: The top for the modes that hold it in a register.
 TOP = 300
@@ -51,8 +51,8 @@ def uno(cpu):
     return cpu
 
 
-def start(cpu, pad: Pad, mode: int, com: int, compare: int, *, port: int = 0,
-          output: bool = True) -> None:
+def start(cpu, pad: Pad, mode: int, com: int, compare: int, *, top: int = TOP,
+          port: int = 0, output: bool = True, clock: int = 1) -> None:
     """Reset, then a loop at `MAIN` and `pad` given to timer 1, which counts
     from zero with this call. `port` is the pad's PORTx bit."""
     cpu.reset()
@@ -63,12 +63,12 @@ def start(cpu, pad: Pad, mode: int, com: int, compare: int, *, port: int = 0,
     cpu.write_data(direction, output << bit)
     cpu.write_data(latch, port << bit)
     # In mode 0, where a compare is in force as soon as it is written.
-    write16(cpu, OCR1A, TOP)
+    write16(cpu, OCR1A, top)
     write16(cpu, pad.compare, compare)
     cpu.write_data(board.TCCR1A, com << pad.com_shift | mode & 3)
     cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12)
-    write16(cpu, ICR1, TOP)      # which only the modes it is the top of take
-    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | 1)
+    write16(cpu, ICR1, top)      # which only the modes it is the top of take
+    cpu.write_data(board.TCCR1B, mode >> 2 << board.WGM12 | clock)
 
 
 def waveform(mode: int, compare: int, top: int) -> list[int]:
@@ -83,12 +83,15 @@ def waveform(mode: int, compare: int, top: int) -> list[int]:
 
 
 def expect(cpu, pad: Pad, mode: int, compare: int) -> None:
-    """Two whole periods, whatever PORTx says, and the inverse from COM 3."""
+    """Two whole periods, whatever PORTx says, and the inverse from COM 3. One
+    goes by first: the pad is low at reset, and the end of the first period is
+    what puts it right. `test_timer1_latch.py` has that first period."""
     top = {**TWO_SLOPES, **ONE_SLOPE}[mode]
     period = waveform(mode, compare, TOP if top in (ICR1, OCR1A) else top)
     for port in (0, 1):
         for com in (CLEAR, SET):
             start(cpu, pad, mode, com, compare, port=port)
+            run(cpu, len(period))
             wanted = [level ^ (com == SET) for level in period]
             assert levels(cpu, pad, 2 * len(period)) == 2 * wanted, (
                 pad.label, mode, compare, com, port)
@@ -102,6 +105,7 @@ def test_analogwrite_128_is_high_for_256_counts_of_510(uno):
     for pad in PADS:
         for port in (0, 1):
             start(uno, pad, 1, CLEAR, 128, port=port)
+            run(uno, 510)
             assert sum(levels(uno, pad, 510)) == 256
 
 
@@ -109,6 +113,7 @@ def test_fast_pwm_to_icr1_is_high_for_the_match_and_everything_under_it(uno):
     for pad in PADS:
         for port in (0, 1):
             start(uno, pad, 14, CLEAR, 100, port=port)
+            run(uno, TOP + 1)
             assert sum(levels(uno, pad, TOP + 1)) == 101
 
 
@@ -133,6 +138,7 @@ def test_a_new_duty_waits_for_the_turn_that_loads_it(uno):
             start(uno, pad, mode, CLEAR, old)
             before, after = waveform(mode, old, top), waveform(mode, new, top)
             turn = top if mode == 1 else len(before)
+            run(uno, len(before))
             seen = levels(uno, pad, 20)
             write16(uno, pad.compare, new)
             seen += levels(uno, pad, 2 * len(before) - 20)
@@ -159,6 +165,7 @@ def test_each_pad_has_a_compare_and_a_connection_of_its_own(uno):
         start(uno, PIN_10, 1, com, 60)
         uno.write_data(board.PORTS["B"][1], 0b110)
         uno.write_data(board.TCCR1A, CLEAR << 6 | com << 4 | 1)
+        run(uno, 510)
         seen = []
         for _ in range(510):
             seen.append((read_pad(uno, "9"), read_pad(uno, "10")))
@@ -171,12 +178,15 @@ def test_each_pad_has_a_compare_and_a_connection_of_its_own(uno):
 
 
 def test_a_pad_the_timer_does_not_drive_reads_its_port(uno):
-    """COM 0 leaves the pad to the port, in every mode. The others are the
-    outputs `core/avr/cpu.h`'s `Timer16` lists as not modelled."""
-    cases = [(mode, 0) for mode in range(16)]
-    cases += [(mode, 1) for mode in (*TWO_SLOPES, *ONE_SLOPE)]
-    cases += [(mode, com) for mode in NOT_PWM for com in (1, CLEAR, SET)]
+    """COM 0 leaves the pad to the port in every mode, and so does COM 1 in a
+    PWM mode, but for pin 9 in the four that toggle it. Fails if
+    `timer16_connection_a` or `timer16_connection_b` drops its test of the
+    mode."""
     for pad in PADS:
+        toggles = (9, 11, 14, 15) if pad == PIN_9 else ()
+        cases = [(mode, 0) for mode in range(16)]
+        cases += [(mode, 1) for mode in (*TWO_SLOPES, *ONE_SLOPE)
+                  if mode not in toggles]
         for mode, com in cases:
             for port in (0, 1):
                 start(uno, pad, mode, com, 128, port=port)
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 07011b58..c5b91665 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -72,10 +72,10 @@ from this timer's compare interrupt and was silent without it. It and timer 0
 are one mechanism in the core. `ASSR`'s external clock, `GTCCR`'s prescaler
 reset and `PRR`'s switches for the timers store what is written and do nothing.
 
-**The timers drive their six pads** (OH-449 and OH-470, and OH-469 for timer
-1's two). A program that reads `PINx` on a pad `analogWrite` has taken sees it
-go high and low, as it does on the part, and on timers 0 and 2 so does one that
-has the timer toggle, clear or set the pad on a match. `core/avr/cpu.h`'s
+**The timers drive their six pads** (OH-449 and OH-470, and OH-469 and OH-478
+for timer 1's two). A program that reads `PINx` on a pad `analogWrite` has taken
+sees it go high and low, as it does on the part, and so does one that has the
+timer toggle, clear or set the pad on a match. `core/avr/cpu.h`'s
 `CompareTimer` and `Timer16` say what moves a pad.
 
 **Timer 1 is the fourth**, added by OH-438 for the libraries that own it:
```

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, OH-469 is done, OH-470 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc, nobody claims webui/boards/atmega328p.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken to land. OH-449, OH-470 and OH-469 are on master, so the milestones are unticked and checked again on the landed forms. webui/boards/atmega328p.py is claimed by OH-555, which is in progress, so its one docstring paragraph is not part of this change.
