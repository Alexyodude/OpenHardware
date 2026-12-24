---
id: OH-450
title: The Uno says unknown for pin 6 at COM0A 01 in a mode where the port still drives
  it
status: in-progress
priority: P2
owner: worker/oh-450
created: '2026-12-24'
touches:
- tests/avr/test_com_toggle.py
---

Found while planning OH-437. pin_states in webui/boards/atmega328p.py answers unknown for any TIMER_PINS pad with either COM bit set. The ATmega328P datasheet (7810D, section 14.9.1, the COM0A tables for fast and phase-correct PWM) says COM0A1:0 = 01 with WGM02 = 0 is 'Normal port operation, OC0A disconnected', so pin 6 then follows PORTD and the honest answer is high or low. OC0B at 01 is reserved in both PWM modes, so pin 5 may stay unknown. The same tables for timers 1 and 2 were not read: read them before changing pins 3, 9, 10 and 11. Arduino's analogWrite never writes 01, so only a sketch that sets the registers itself meets this. Done when a test with DDRD bit 6 set, COM0A = 01 and WGM = 3 or 1 reads pin 6 as its PORTD bit, and with WGM02 set, or in normal and CTC mode, still reads unknown. Files it needs: webui/boards/atmega328p.py.

## Milestones

- [x] The COM bit tables of all three timers are read in the datasheet (7810D), and the ticket states for each of the six PWM pads in which modes a COM of 01 leaves the pad to its port.
- [x] With DDRD bit 6 set, COM0A at 01 and WGM at 1 or 3, pin 6 reads as its PORTD bit, and with WGM02 set, or in normal and CTC mode, it still reads unknown: tests/avr/test_com_toggle.py passes, and fails on the board file as it was.
- [x] Each of the other five pads at COM 01 answers what its own table says in every waveform mode of its timer: a test in tests/avr/test_com_toggle.py sweeps the modes and passes.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change on top of origin/master.

**Note 2026-12-24:** Skipped by the OH-449 batch run: the file it needs, webui/boards/atmega328p.py, is claimed by OH-438 (in-progress), and the tickets queued on the AVR files claim it after that.

**Note 2026-12-24, what the datasheet says of COM 01 (7810D):** the mode is WGMn2:0, or WGM13:0 for timer 1.

| pin | output | modes where the port keeps the pin | every other mode | tables |
|---|---|---|---|---|
| 6 | OC0A | 1, 3 | 0, 2, 5, 7 toggle; 4, 6 reserved | 14-2, 14-3, 14-4, 14-8 |
| 5 | OC0B | none | 0, 2 toggle; the PWM tables say "Reserved" | 14-5, 14-6, 14-7, 14-8 |
| 11 | OC2A | 1, 3 | as pin 6 | 17-2, 17-3, 17-4, 17-8 |
| 3 | OC2B | none | as pin 5 | 17-5, 17-6, 17-7, 17-8 |
| 9 | OC1A | 1, 2, 3, 5, 6, 7, 8, 10 | 0, 4, 9, 11, 12, 14, 15 toggle; 13 reserved | 15-2, 15-3, 15-4, 15-5 |
| 10 | OC1B | 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 14, 15 | 0, 4, 12 toggle; 13 reserved | 15-2, 15-3, 15-4, 15-5 |

The datasheet does not agree with itself in two places, and the fix follows the tables. The text on timer 0's and timer 2's compare output units says either COM bit overrides the port "independent of the waveform generation mode", which is not what tables 14-3, 14-4, 17-3 and 17-4 say. Section 15.9.3 says OC1A toggles in fast PWM only in mode 15, where table 15-3 says 14 or 15; `unknown` in mode 14 is the safe answer to that. No real chip was measured.

**Note 2026-12-24, blocked by OH-441:** the fix is not on master. It is written, tested and reviewed, and waits only for `webui/boards/atmega328p.py`. OH-438 held that file when this was written; it is done, and OH-441 claimed the file next. The diff below is the whole change, rebased onto OH-438's timer 1. On master at 10921d99 with the diff applied, the whole suite and every row of tools/checkall.py pass; the three rows that need PICSimLab's source skip on this machine. Three of the five new tests fail on the board file as it was; the other two hold what must not change. An opus critic turned over each of the 64 pad and mode entries one at a time, and the tests caught all 64. The milestones above are ticked on that tree, not on master.

To land it once OH-441 is done: check `python tools/tickets.py owner webui/boards/atmega328p.py`, since OH-440, OH-439, OH-443 and OH-446 want the same file; claim it here with `set OH-450 --touch tests/avr/test_com_toggle.py webui/boards/atmega328p.py`; save the block below to a file and `git apply --3way` it, because a plain `git apply` stops when a neighbouring comment has changed, as it did after OH-438; run `python tools/build_core.py`, tests/avr and tests/webui; land. It merges with no conflict with OH-441's branch at 9bcf812a, and tests/avr passes there with the diff applied.

```diff
diff --git a/tests/avr/test_com_toggle.py b/tests/avr/test_com_toggle.py
new file mode 100644
index 00000000..069fbdae
--- /dev/null
+++ b/tests/avr/test_com_toggle.py
@@ -0,0 +1,85 @@
+# OpenHardware — the Uno's PWM pads at COMnx1:COMnx0 = 01 (OH-450).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# COM 01 toggles the pad in some waveform modes and leaves it to its port in
+# others. The expected modes are written out here from the ATmega328P
+# datasheet (7810D) rather than imported from the board file.
+
+import pytest
+
+from webui.boards import atmega328p as uno
+
+#: pad -> (TCCRnA, the position of its COM bits, how many modes its timer has,
+#: the modes whose table says "normal port operation" at COM 01). Tables 14-2 to
+#: 14-7 for timer 0, 15-2 to 15-4 for timer 1 and 17-2 to 17-7 for timer 2;
+#: 14-8, 15-5 and 17-8 number the modes.
+#: Every other mode toggles the pad or is reserved.
+PADS = {
+    "6": (0x44, 6, 8, {1, 3}),
+    "5": (0x44, 4, 8, set()),
+    "9": (0x80, 6, 16, set(range(16)) - {0, 4, 9, 11, 12, 13, 14, 15}),
+    "10": (0x80, 4, 16, set(range(16)) - {0, 4, 12, 13}),
+    "11": (0xB0, 6, 8, {1, 3}),
+    "3": (0xB0, 4, 8, set()),
+}
+
+
+@pytest.fixture
+def cpu():
+    abi = pytest.importorskip("core.avr.abi")
+    with abi.Cpu() as cpu:
+        uno.install(cpu)
+        for direction in (uno.DDRB, uno.DDRD):
+            cpu.write_data(direction, 0xFF)
+        yield cpu
+
+
+def answers(cpu, label, com, mode, other_bits=0) -> tuple[str, str]:
+    """What `pin_states` says of a pad with its port bit clear, then set."""
+    control, shift, _, _ = PADS[label]
+    cpu.write_data(control, com << shift | mode & 0b11)
+    cpu.write_data(control + 1, mode >> 2 << 3 | other_bits)
+    said = []
+    for level in (0x00, 0xFF):
+        for output in (uno.PORTB, uno.PORTD):
+            cpu.write_data(output, level)
+        said.append(uno.pin_states(cpu)[label])
+    return tuple(said)
+
+
+def test_pin_6_follows_its_port_where_wgm02_is_clear_in_a_pwm_mode(cpu):
+    for mode in (1, 3):
+        assert answers(cpu, "6", 0b01, mode) == ("low", "high"), mode
+    for mode in (0, 2, 5, 7):
+        assert answers(cpu, "6", 0b01, mode) == ("unknown", "unknown"), mode
+
+
+def test_every_pad_at_com_01_answers_as_its_own_table_says(cpu):
+    for label, (_, _, modes, port) in PADS.items():
+        for mode in range(modes):
+            expected = ("low", "high") if mode in port else ("unknown", "unknown")
+            assert answers(cpu, label, 0b01, mode) == expected, (label, mode)
+
+
+def test_com_00_is_always_the_port_and_10_and_11_never_are(cpu):
+    for label, (_, _, modes, _) in PADS.items():
+        for mode in range(modes):
+            assert answers(cpu, label, 0b00, mode) == ("low", "high"), (label, mode)
+            for com in (0b10, 0b11):
+                assert answers(cpu, label, com, mode) == (
+                    "unknown", "unknown"), (label, com, mode)
+
+
+def test_the_other_bits_of_control_register_b_do_not_change_the_mode(cpu):
+    """The clock select, and bit 4, which is a mode bit on timer 1 only."""
+    for label in ("6", "11"):
+        assert answers(cpu, label, 0b01, 3, 0b1_0111) == ("low", "high"), label
+    assert answers(cpu, "9", 0b01, 5, 0b1100_0111) == ("low", "high")
+
+
+def test_an_input_stays_an_input_at_com_01(cpu):
+    cpu.write_data(uno.DDRD, 0)
+    for mode in (1, 7):
+        assert answers(cpu, "6", 0b01, mode) == ("input", "input"), mode
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 6cf242dd..5f1c7c81 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -329,10 +329,8 @@ TIMER2_PRESCALERS = (0, 1, 8, 32, 64, 128, 256, 1024)
 
 #: The two `COMnx1:COMnx0` bits of one compare output, as a mask.
 #:
-#: **Zero means the pin is the port's and anything else means it is the
-#: timer's**, which is the whole of the test: the datasheet's table gives
-#: `00` as "normal port operation, OCnx disconnected" and every other value
-#: connects the compare output.
+#: `00` leaves the pin to its port, `10` and `11` give it to the timer, and
+#: what `01` does depends on the waveform mode: see `COM_01_PORT_MODES`.
 #:
 #: The same two pairs of bit numbers in all three timers -- `COM0B0 4`,
 #: `COM0B1 5`, `COM0A0 6`, `COM0A1 7` at `iom328p.h:224-227`, repeated exactly
@@ -340,6 +338,9 @@ TIMER2_PRESCALERS = (0, 1, 8, 32, 64, 128, 256, 1024)
 COM_B_MASK = (1 << 4) | (1 << 5)
 COM_A_MASK = (1 << 6) | (1 << 7)
 
+#: `COMnx0` alone, for both channels: what `COMnx1:COMnx0 = 01` leaves set.
+COM_01 = (1 << 4) | (1 << 6)
+
 #: `#define TOV0 0` at `iom328p.h:142` and `#define TOIE0 0` at 439. The same
 #: number in both registers, which is what lets the core carry one `bit`.
 TOV0 = TOIE0 = 0
@@ -677,6 +678,22 @@ TIMER_PINS: dict[str, tuple[int, int]] = {
     "11": (TCCR2A, COM_A_MASK),   # OC2A, PB3
 }
 
+#: label -> the waveform modes in which `COMnx1:COMnx0 = 01` leaves the pad to
+#: its port (OH-450). From the datasheet's compare output mode tables (7810D):
+#: 14-3 and 14-4 for OC0A, 15-3 and 15-4 for timer 1, 17-3 and 17-4 for OC2A,
+#: each of which says "normal port operation" of these and no others. Tables
+#: 14-8, 15-5 and 17-8 number the modes.
+#:
+#: Pins 3 and 5 have no row. For OC2B and OC0B `01` toggles the pad in normal
+#: and CTC modes, and the tables call it "Reserved" in the PWM modes, which is
+#: no answer about the pad.
+COM_01_PORT_MODES: dict[str, frozenset[int]] = {
+    "6": frozenset({1, 3}),
+    "9": frozenset({1, 2, 3, 5, 6, 7, 8, 10}),
+    "10": frozenset({1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 14, 15}),
+    "11": frozenset({1, 3}),
+}
+
 #: label -> the compare register behind that pad and the position of its COM
 #: bits in TCCR0A. Timer 0's two pads only: nothing reads a duty from timer 1
 #: or timer 2.
@@ -820,6 +837,17 @@ def uart0_output(cpu: Cpu) -> bytes:
     return cpu.usart_output()
 
 
+def waveform_mode(cpu: Cpu, control: int) -> int:
+    """The mode number of the timer whose `TCCRnA` is at `control`.
+
+    `TCCRnB` is the next address on all three timers and holds the mode's high
+    bits from bit 3 up: one on timers 0 and 2, two on timer 1.
+    """
+    high = 0b11 if control == TCCR1A else 0b1
+    return (cpu.read_data(control) & WGM0_LOW_MASK
+            | (cpu.read_data(control + 1) >> WGM02 & high) << 2)
+
+
 def pin_states(cpu: Cpu) -> dict[str, str]:
     """What every header pin this board knows about is doing, right now.
 
@@ -848,7 +876,8 @@ def pin_states(cpu: Cpu) -> dict[str, str]:
     bit 3, leaves `PORTD` bit 3 clear and hands the pad to timer 2's compare
     output, so reading `PORTD` answers `low` about a pin carrying a square
     wave. See `TIMER_PINS` for the six pads and the vendor table they come
-    from.
+    from, and `COM_01_PORT_MODES` for the one setting that leaves a pad to its
+    port in some modes (OH-450).
 
     **The direction register is asked FIRST, and that is not just ordering.**
     A compare output only reaches the pin when the DDR bit says output -- the
@@ -857,13 +886,13 @@ def pin_states(cpu: Cpu) -> dict[str, str]:
     so a pad with `COM` bits set and DDR clear really is an input, and saying
     `unknown` about it would be this function's own confident wrong answer.
     """
-    control = cpu.read_data(UCSR0B)
+    usart = cpu.read_data(UCSR0B)
     twi_on = cpu.read_data(TWCR) & (1 << TWEN)
     states: dict[str, str] = {}
     for label, (port, bit) in HEADER.items():
         mask = 1 << bit
         enable = USART_PINS.get(label)
-        if enable is not None and control & (1 << enable):
+        if enable is not None and usart & (1 << enable):
             states[label] = "unknown"
             continue
         if twi_on and (port, bit) in TWI_PINS:
@@ -874,9 +903,16 @@ def pin_states(cpu: Cpu) -> dict[str, str]:
             states[label] = "input"
             continue
         timer = TIMER_PINS.get(label)
-        if timer is not None and cpu.read_data(timer[0]) & timer[1]:
-            states[label] = "unknown"
-            continue
+        if timer is not None:
+            control, channel = timer
+            com = cpu.read_data(control) & channel
+            left_to_port = (
+                com == channel & COM_01
+                and waveform_mode(cpu, control) in COM_01_PORT_MODES.get(label, ())
+            )
+            if com and not left_to_port:
+                states[label] = "unknown"
+                continue
         states[label] = "high" if cpu.read_data(output) & mask else "low"
     return states
 
@@ -901,7 +937,7 @@ def pin_duties(cpu: Cpu) -> dict[str, tuple[int, int]]:
     """
     control = cpu.read_data(TCCR0A)
     clock = cpu.read_data(TCCR0B)
-    mode = (control & WGM0_LOW_MASK) | (clock >> WGM02 & 1) << 2
+    mode = waveform_mode(cpu, TCCR0A)
     select = clock & CS0_MASK
     held = cpu.read_data(GTCCR) & PRESCALER_HELD == PRESCALER_HELD
     # Select 1 is the undivided clock, which does not go through the prescaler.
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
