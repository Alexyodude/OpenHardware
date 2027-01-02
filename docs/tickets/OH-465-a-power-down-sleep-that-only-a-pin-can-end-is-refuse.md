---
id: OH-465
title: A power-down sleep that only a pin can end is refused on the simulated Uno
status: open
priority: P2
owner: worker/oh-465
created: '2026-12-24'
touches:
- tests/avr/test_pin_wake.py
- tests/avr/arduino/pin_wake.cpp
---

Found in OH-451, which lets the watchdog end a power-down sleep and still refuses one the watchdog will not end. The other common low-power sketch attaches an interrupt to a button, sleeps in SLEEP_MODE_PWR_DOWN until the button is pressed, and stops at its first sleep here. The part wakes from a power-down on a pin change interrupt, and on INT0 or INT1 set to low level. The datasheet's sleep mode table says only the level interrupt of INT0 and INT1 does, so an edge there does not; that was not checked against the part. OH-446 adds the pin interrupts, so this starts after OH-446 and OH-451 land. Once a pin can end a sleep it is the board outside the core that ends it, so decide what a run loop does while it waits, as for an idle sleep that only a pin can end. Done when a compiled sketch that sleeps in SLEEP_MODE_PWR_DOWN with a pin change interrupt enabled and no watchdog prints a line after the pin changes and not before, millis() has not counted the sleep, and a power-down that no enabled interrupt can end is still refused. Files it needs beyond its new test: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and the sleep paragraph of webui/boards/atmega328p.py, which other open tickets claim now.

## Milestones

- [x] In core/avr, a power-down with only a pin change interrupt enabled halts, takes that port's vector when a pin its mask picks changes and not before, and timer 0's count is what it was when the part went to sleep: tests/avr/test_pin_wake.py passes, and fails on the core with OH-446 and OH-451 alone.
- [x] A power-down with INT0 or INT1 enabled ends on the level or edge EICRA chose, in each of its four settings, and not before: a test in tests/avr/test_pin_wake.py passes, and fails on the core with OH-446 and OH-451 alone.
- [x] A power-down that no enabled interrupt can end is still refused: nothing enabled, a pin change interrupt with nothing in its mask or a mask for another port, INT0 or a pin change interrupt with I clear: a test in tests/avr/test_pin_wake.py passes.
- [x] A compiled Arduino sketch that sleeps in SLEEP_MODE_PWR_DOWN on a pin change interrupt with no watchdog prints a line after the pin changes and not before, and its millis() has not counted the sleep: a test in tests/avr/test_pin_wake.py passes with avr-g++ present, and fails on the core with OH-446 and OH-451 alone.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-446's and OH-451's changes in it.

**Note 2026-12-24:** Taken. OH-446's pin interrupts and OH-451's power-down are written and not landed, and the three core files and the board file are claimed by the tickets of the landing order OH-443 records. This ticket claims only its new test files until then; its core change is built on a local branch that stacks OH-439, OH-451 and OH-446, and does not land before them.

**Note 2026-12-24, INT0 and INT1 edges:** Milestones 2 and 3 said an edge on INT0 or INT1 does not end a power-down and is refused, as this ticket's text does. The newer datasheet says otherwise, so both are reworded. Atmel's 7810D has the footnote "For INT1 and INT0, only level interrupt". Microchip's DS40002061B (2020) says in chapter 13 that the edge interrupts are detected asynchronously and can wake the part from modes other than idle, and its revision history says that footnote was removed. Its section 10.5 still names only the level. The errata sheet, DS80000855, could not be fetched, and nothing was checked against a part.

**Note 2026-12-24, what a run does while it waits:** It spends its instruction budget with the part halted, as it does for an idle sleep that only a pin can end, and one that nothing moves waits for good. The board's own text says so. Until OH-444 lands the page cannot drive a pin of the Uno, so in the page such a sketch now waits without a word where it used to stop at a named refusal.

**Note 2026-12-24, last: blocked, written and reviewed, and waits for OH-446 and OH-451 to land.** It is commit b00cba3a on the local branch `oh-465-pin-wake`, which holds OH-439 (f23da159), OH-451 (c5647a02), a port of OH-446's c0745a1a onto those (877f3c4f), and this change as its last commit alone. It is not on master, and the ticks above are for that branch. OH-451 waits for OH-448, OH-440 and OH-439, and the core files are claimed by other tickets now.

- Files: core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc, webui/boards/atmega328p.py, tests/avr/test_pin_wake.py, tests/avr/arduino/pin_wake.cpp.
- To land it, once OH-446 and OH-451 are on master: claim the first four files, cherry-pick b00cba3a or apply the patch below, run tools/build_core.py, then the whole suite and tools/checkall.py. It moves no ABI version. The sentence in the board's text names what every power-down refusal depends on, so reread it against what landed.
- Checked on that branch: the whole suite passes, and so do eight checkers of tools/checkall.py: layering, board contract, part schemas (these three against a fresh clone of PICSimLab), licences, deltas, banned symbols, board claims and facts. tools/checkall.py itself was not run there. The four tests of what is new fail without the change. The refusal test and the one with the watchdog and a pin both armed pass with and without it, and guard what was there. Seven wrong versions of the change, and one that lets the timers run on in a power-down, each fail at least one test.
- An opus critic reviewed the plan and found the datasheet conflict above. An opus architect rejected the first version over a wrong sentence in the board's text, and approved it corrected. Ralph cannot record that approval under MOI, so `ralph closeout` refused for want of it.
- Not tested: a reset during such a sleep, and EEPROM ready enabled beside a pin.
- Found and filed: OH-473, an idle sleep on a pin change with an empty mask is accepted.

**Note 2026-12-24:** Landing came back: OH-472 had been taken on origin/master by another ticket, so the one filed here is OH-473.

## The patch

Commit b00cba3a of `oh-465-pin-wake`, on 877f3c4f.

```diff
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index ff6bc826..680fa21d 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -803,6 +803,16 @@ bool Cpu::watchdog_can_wake() const {
     return (control & kWde) != 0 || ((control & kWdie) != 0 && flag(kFlagI));
 }
 
+bool Cpu::pin_can_wake() const {
+    return flag(kFlagI) &&
+           std::any_of(pin_interrupts_.begin(), pin_interrupts_.end(),
+                       [this](const Interrupt& source) {
+                           return (data_[source.enable] & source.enable_mask) != 0 &&
+                                  (source.source == Interrupt::Source::Pin ||
+                                   data_[source.select] != 0);
+                       });
+}
+
 // --- the watchdog ------------------------------------------------------------
 
 bool Cpu::map_watchdog(const Watchdog& watchdog) {
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index 6d0413a8..4f00b93e 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -636,9 +636,14 @@ public:
     /// the watchdog restarting the part, which it does with I clear too.
     bool can_wake() const;
 
-    /// The watchdog's part of that, and all that a power-down is accepted for.
+    /// The watchdog's part of that, and one of the two that can end a
+    /// power-down.
     bool watchdog_can_wake() const;
 
+    /// The other: with I set, INT0 or INT1, or a pin change interrupt whose mask
+    /// names a pin. Whether anything will move the pin is not asked.
+    bool pin_can_wake() const;
+
     // --- the watchdog -----------------------------------------------------
 
     /// Give this machine a watchdog. Call after `configure`, which drops it.
diff --git a/core/avr/exec.cc b/core/avr/exec.cc
index d2f6dca1..0ab5787a 100644
--- a/core/avr/exec.cc
+++ b/core/avr/exec.cc
@@ -496,16 +496,20 @@ StepResult step(Cpu& cpu) {
     // runs on, and the top of `step` wakes it when a timer, a pin or the
     // watchdog interrupts, an EEPROM write ends, or the watchdog restarts the
     // part. Where only a pin can, a run loop spends its budget waiting for
-    // something to move it, as the part does. The four cycles the silicon takes to wake are not modelled; nothing here
-    // counts cycles.
+    // something to move it, as the part does. The four cycles the silicon takes
+    // to wake are not modelled; nothing here counts cycles.
     //
     // Power-down stops the IO clock too, so the timers stand still and only the
-    // watchdog can end it. An EEPROM write goes on to its end, and EEPROM ready
-    // waits until the part is awake, or a program that leaves it enabled could
-    // never stay asleep. Any other interrupt already waiting when `sei; sleep`
-    // halts, such as an overflow, is still taken on the next step. Both are
-    // choices: the datasheet does not say what the part does. With the watchdog
-    // off it is refused all the same.
+    // watchdog, INT0, INT1 or a pin change can end it. An edge on INT0 or INT1
+    // does: Microchip's DS40002061B, chapter 13, has it found without the IO
+    // clock, and took out the footnote Atmel's 7810D has against it. Its
+    // section 10.5 still names only the level; not checked against a part. An
+    // EEPROM write goes on to its end, and EEPROM ready waits until the part is
+    // awake, or a program that leaves it enabled could never stay asleep. Any
+    // other interrupt already waiting when `sei; sleep` halts, such as an
+    // overflow, is still taken on the next step. Both are choices: the
+    // datasheet does not say what the part does. With none of those set to end
+    // it, it is refused all the same.
     //
     // **A sleep that nothing modelled could end falls through and refuses.**
     // The other modes are refused whatever could wake them, though timer 2 can
@@ -529,7 +533,8 @@ StepResult step(Cpu& cpu) {
         }
         const uint8_t mode = smcr & kSleepModeMask;
         const bool power_down = mode == kSleepPowerDown;
-        if (power_down ? cpu.watchdog_can_wake() : mode == 0 && cpu.can_wake()) {
+        if (power_down ? cpu.watchdog_can_wake() || cpu.pin_can_wake()
+                       : mode == 0 && cpu.can_wake()) {
             cpu.sleep(power_down);
             return StepResult::Ok;
         }
diff --git a/tests/avr/arduino/pin_wake.cpp b/tests/avr/arduino/pin_wake.cpp
new file mode 100644
index 00000000..b1a234d2
--- /dev/null
+++ b/tests/avr/arduino/pin_wake.cpp
@@ -0,0 +1,48 @@
+// OpenHardware — a sketch that sleeps until a pin changes.
+//
+// SPDX-License-Identifier: MIT
+// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+//
+// OH-465. Every change of pin 2 prints one line with `millis()` in it, and the
+// watchdog is off, so in a power-down nothing but that pin is left to wake for.
+// Pin 3 picks the sleep: left to its pull-up it is a power-down, in which
+// `millis()` stands still; pulled low it is an idle sleep, in which timer 0 runs
+// on and wakes the part too, so the loop sleeps again until pin 2 has changed.
+//
+// As with every sketch here the binary is not committed, for the licence
+// reason `blink.cpp` states.
+
+#include <Arduino.h>
+#include <avr/sleep.h>
+
+volatile bool woken = false;
+
+ISR(PCINT2_vect) {
+    woken = true;
+}
+
+void setup() {
+    pinMode(2, INPUT_PULLUP);
+    pinMode(3, INPUT_PULLUP);
+    Serial.begin(9600);
+    set_sleep_mode(digitalRead(3) == LOW ? SLEEP_MODE_IDLE : SLEEP_MODE_PWR_DOWN);
+    *digitalPinToPCMSK(2) |= _BV(digitalPinToPCMSKbit(2));
+    PCIFR = _BV(digitalPinToPCICRbit(2));
+    *digitalPinToPCICR(2) |= _BV(digitalPinToPCICRbit(2));
+}
+
+void loop() {
+    noInterrupts();
+    while (!woken) {
+        sleep_enable();
+        interrupts();
+        sleep_cpu();
+        sleep_disable();
+        noInterrupts();
+    }
+    woken = false;
+    interrupts();
+    Serial.print("woke at ");
+    Serial.println(millis());
+    Serial.flush();
+}
diff --git a/tests/avr/test_pin_wake.py b/tests/avr/test_pin_wake.py
new file mode 100644
index 00000000..ccc0af35
--- /dev/null
+++ b/tests/avr/test_pin_wake.py
@@ -0,0 +1,201 @@
+# OpenHardware — a power-down sleep that only a pin can end.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# OH-465. Such a sleep used to be refused, because only the watchdog could end a
+# power-down here. The last test compiles `arduino/pin_wake.cpp`; the rest run on
+# the bare core and need no toolchain.
+
+import pathlib
+import re
+
+import pytest
+
+from core.avr import abi
+from webui import api
+from webui.boards import atmega328p as board
+
+from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
+
+SKETCH = pathlib.Path(__file__).parent / "arduino" / "pin_wake.cpp"
+
+WDIF, WDIE, WDCE, WDE = 0x80, 0x40, 0x10, 0x08
+SREG, SREG_I = 0x5F, 0x80
+SMCR, SLEEP_ENABLE, POWER_DOWN = 0x53, 0x01, 0x04
+SEI, SLEEP, RJMP_SELF = 0x9478, 0x9588, 0xCFFF
+
+#: Where the part stands once it has halted: past the `sleep` at 0x100.
+ASLEEP = 0x101
+
+INT0, INT1 = 2, 4
+LOW, CHANGE, FALLING, RISING = range(4)
+
+D2, D3 = board.HEADER["2"], board.HEADER["3"]
+HIGH = {pin: True for pin in board.HEADER.values()}
+
+#: Each pin change interrupt: its vector, its bit in PCICR and PCIFR, its mask
+#: register, and two pins of its port.
+PIN_CHANGES = tuple(
+    (6 + 2 * bit, 1 << bit, mask, board.HEADER[watched], board.HEADER[other])
+    for bit, (mask, watched, other) in enumerate((
+        (board.PCMSK0, "8", "9"), (board.PCMSK1, "A0", "A1"),
+        (board.PCMSK2, "2", "4"))))
+
+
+@pytest.fixture
+def uno(cpu):
+    """The Uno about to run a `sleep`, every pin high, the watchdog off."""
+    board.install(cpu)
+    cpu.write_data(board.TCCR0B, 0x03)   # clock / 64, as Arduino's init() has it
+    for address in (*range(0, 2 * 26, 2), 0x100):
+        cpu.write_program(address, RJMP_SELF)
+    cpu.pc = 0x100
+    board.drive_gpio(cpu, HIGH)
+    step(cpu, 10 * board.INSTRUCTIONS_PER_TICK)
+    cpu.write_program(0x100, SLEEP)
+    cpu.write_program(ASLEEP, RJMP_SELF)
+    cpu.write_data(SMCR, POWER_DOWN | SLEEP_ENABLE)
+    cpu.write_data(SREG, SREG_I)
+    return cpu
+
+
+def step(cpu, count: int) -> None:
+    for _ in range(count):
+        cpu.step()
+
+
+def halted(cpu) -> bool:
+    """Whether the part sleeps through ten timer ticks, its timer still."""
+    before = cpu.read_data(board.TCNT0)
+    step(cpu, 10 * board.INSTRUCTIONS_PER_TICK)
+    return cpu.pc == ASLEEP and cpu.read_data(board.TCNT0) == before
+
+
+def awake(cpu, vector: int, count: int) -> None:
+    """The next step takes `vector`, and timer 0 goes on from `count`."""
+    cpu.step()
+    assert cpu.pc == vector
+    assert cpu.read_data(board.TCNT0) == count
+    step(cpu, 10 * board.INSTRUCTIONS_PER_TICK)
+    assert cpu.read_data(board.TCNT0) == (count + 10) % 256
+
+
+def sleep_again(cpu) -> int:
+    """Back at the `sleep`, every pin high and no flag up; timer 0's count."""
+    board.drive_gpio(cpu, HIGH)
+    for flags in (board.EIFR, board.PCIFR):
+        cpu.write_data(flags, 0x07)
+    cpu.pc = 0x100
+    cpu.write_data(SREG, SREG_I)
+    return cpu.read_data(board.TCNT0)
+
+
+def test_a_pin_change_ends_a_power_down_and_the_timer_has_not_counted_it(uno):
+    for vector, bit, mask, watched, other in PIN_CHANGES:
+        count = sleep_again(uno)
+        uno.write_data(mask, 1 << watched[1])
+        uno.write_data(board.PCICR, bit)
+        assert halted(uno)
+        board.drive_gpio(uno, {**HIGH, other: False})
+        assert halted(uno), "that pin is not in the mask"
+        board.drive_gpio(uno, {**HIGH, other: False, watched: False})
+        awake(uno, vector, count)
+
+
+def test_int0_and_int1_end_a_power_down_on_what_eicra_chose(uno):
+    """An edge too, which Microchip's DS40002061B says and Atmel's 7810D denies."""
+    for number, pin, vector in ((0, D2, INT0), (1, D3, INT1)):
+        uno.write_data(board.EIMSK, 1 << number)
+        for sense in (LOW, CHANGE, FALLING, RISING):
+            uno.write_data(board.EICRA, sense << 2 * number)
+            count = sleep_again(uno)
+            assert halted(uno)
+            board.drive_gpio(uno, {**HIGH, pin: False})
+            if sense == RISING:
+                assert halted(uno), "that edge was not chosen"
+                board.drive_gpio(uno, HIGH)
+            awake(uno, vector, count)
+            assert uno.read_data(board.EIFR) == 0
+
+
+def test_a_pin_that_is_due_as_the_part_goes_to_sleep_wakes_it_at_once(uno):
+    """`sei; sleep` lets nothing in between, so nothing is lost there either."""
+    uno.write_program(0xFF, SEI)
+    uno.write_data(board.EIMSK, 0x01)
+    for sense in (LOW, FALLING):
+        uno.write_data(board.EICRA, sense)
+        sleep_again(uno)
+        uno.pc = 0xFF
+        uno.write_data(SREG, 0)
+        board.drive_gpio(uno, {**HIGH, D2: False})
+        step(uno, 2)
+        assert uno.pc == ASLEEP
+        uno.step()
+        assert uno.pc == INT0
+
+
+def test_the_watchdog_and_a_pin_each_end_a_power_down_the_other_could(uno):
+    uno.map_watchdog(control=board.WDTCSR, status=board.MCUSR,
+                     vector=board.WDT_VECTOR, instructions=1000)
+    uno.write_data(board.EICRA, FALLING)
+    uno.write_data(board.EIMSK, 0x01)
+    for pin_first in (True, False):
+        sleep_again(uno)
+        for control in (WDIF, WDIE):   # off and its flag clear, then on
+            uno.write_data(board.WDTCSR, WDCE | WDE)
+            uno.write_data(board.WDTCSR, control)
+        step(uno, 500)
+        assert uno.pc == ASLEEP
+        if pin_first:
+            board.drive_gpio(uno, {**HIGH, D2: False})
+        step(uno, 600)
+        assert uno.pc == (INT0 if pin_first else board.WDT_VECTOR)
+
+
+def test_a_power_down_nothing_enabled_can_end_is_refused(uno):
+    portd = 1 << 2
+    for name, eimsk, pcicr, pcmsk2, sreg in (
+            ("nothing enabled", 0, 0, portd, SREG_I),
+            ("a pin change with no pin", 0, 0x04, 0, SREG_I),
+            ("a mask for another port", 0, 0x01, portd, SREG_I),
+            ("INT0 with I clear", 1, 0, 0, 0),
+            ("a pin change with I clear", 0, 0x04, portd, 0)):
+        uno.pc = 0x100
+        uno.write_data(board.EIMSK, eimsk)
+        uno.write_data(board.PCMSK2, pcmsk2)
+        uno.write_data(board.PCICR, pcicr)
+        uno.write_data(SREG, sreg)
+        with pytest.raises(abi.Unimplemented):
+            uno.step()
+            pytest.fail(name)
+
+
+def test_a_compiled_sketch_wakes_on_its_pin_and_millis_has_not_counted_the_sleep():
+    """The ticket's done condition, through the path the browser takes."""
+    image, _ = compile_sketch(SKETCH, SERIAL_SOURCES)
+    twenty = 20 * 256 * board.INSTRUCTIONS_PER_TICK   # overflows of timer 0
+    printed = {}
+    for idle in (False, True):
+        with api.load_firmware(BOARD, image, base=0) as session:
+            def drive(pin_2: bool) -> None:
+                session.cpu.drive_port(board.PIND, driven=0x0C,
+                                       levels=pin_2 << 2 | (not idle) << 3)
+
+            def lines() -> list[int]:
+                text = session.state()["uart"]["text"]
+                return [int(at) for at in re.findall(r"woke at (\d+)\r\n", text)]
+
+            level = True
+            drive(level)
+            for wakes in range(3):
+                step(session, twenty)
+                assert len(lines()) == wakes, "nothing until the pin changes"
+                level = not level
+                drive(level)
+                step(session, twenty // 4)
+                assert len(lines()) == wakes + 1
+            printed[idle] = lines()
+    asleep, awake = printed[False], printed[True]
+    assert asleep[-1] - asleep[0] <= 1, "two sleeps, not counted"
+    assert 48 <= awake[-1] - awake[0] <= 54, "the same two, counted"
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index f41e5dd1..3fac3c72 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -151,8 +151,11 @@ and not a gap.
 and so `millis()`. A sleep that nothing here could end is refused at the
 instruction. In idle that is with no interrupt already due and none that
 anything running could raise, or interrupts off altogether, with the watchdog
-not set to restart the part; in power-down it is with the watchdog off, or set
-only to interrupt with I clear. Timer 1's capture interrupt counts only in the
+not set to restart the part; in power-down it is with the watchdog not set to
+restart the part, and either I clear or none of the watchdog's interrupt, INT0,
+INT1 and a pin change interrupt whose mask names a pin enabled. While only a pin
+can end a sleep, a run spends its budget waiting for one to move, and one that
+nothing moves waits for good. Timer 1's capture interrupt counts only in the
 modes ICR1 is the top of, because nothing drives the capture pin. Every other
 mode is refused, though on the part timer 2 can run on and end power-save and
 extended standby, and the watchdog can end them all.
```

**Note 2026-12-24:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The latest notes mark the first three milestones done, which means OH-446 and OH-451 have landed and are no longer a wait. The last milestone, the compiled-sketch check, is not marked done, and the ticket's own wait is the files it needs (core/avr/cpu.h, core/avr/cpu.cc, core/avr/exec.cc and the sle. The sweep rechecks it on 2026-12-31; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-446 is done, OH-451 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc, nobody claims core/avr/exec.cc, nobody claims webui/boards/atmega328p.py.
