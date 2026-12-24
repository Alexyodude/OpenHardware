---
id: OH-457
title: A refused store to TCNT0 says the address is outside the data memory
status: in-progress
priority: P2
owner: worker/oh-457
created: '2026-12-24'
touches:
- tests/avr/test_timer.py
- tests/avr/test_twi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/abi.py
---

Found in OH-440. core/avr refuses a store to timer 0's counter, on purpose. Measured 2026-12-24 on the Uno: the message is '0x0046 is outside the 2304 bytes of data memory', which is false, and sends whoever reads it looking for a bad pointer. The cause is that core/avr/abi.py's _fault_message knows one reason for a refused access. OH-440 adds a second: Cpu::refusal and avr_fault_reason carry a peripheral's own words, and refuse_adc in core/avr/cpu.cc is the pattern. Needs: the timer's refusal to give its reason the same way, and the same for any other peripheral on the core that refuses an address inside the space. Done when a store to TCNT0 raises MemoryFault with a message that names the timer's counter and does not say 'outside', with a test in tests/avr/test_timer.py that fails without it. Files it needs: core/avr/cpu.cc and tests/avr/test_timer.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.cc is claimed by OH-438 (in-progress) and tests/avr/test_timer.py by OH-448 (in-progress). The way it asks the reason to be given, Cpu::refusal and avr_fault_reason, comes with OH-440 and is not on origin/master either.

## Milestones

- [x] A store to TCNT0 raises MemoryFault with a message that names timer 0's counter and does not say 'outside': a test in tests/avr/test_timer.py passes, and fails on the core as it was.
- [x] Every other place in core/avr that refuses a data address inside the space says why in its own words, and a test per place fails if the words are taken out.
- [x] tests/avr and tools/checkall.py pass on the change.
- [x] The change is on origin/master, or, while other open tickets hold its files, its tested patch is in this ticket and applies to OH-440's commit.

**Note 2026-12-24:** The fix is written, tested and reviewed, and waits for OH-440 to land. It is built on OH-440's commit (a18240ae, on top of OH-441) because the way it gives a reason, `Cpu::refusal` and `avr_fault_reason`, comes with that commit. For the same reason the last milestone no longer says the patch applies to origin/master: it cannot until then.

Master has moved since the measurement above: OH-442 taught `_fault_message` about addresses inside the space, so the message no longer says 'outside'. It says "the peripheral at 0x0046 refused that write" and points at `write_data`, and still does not name the counter.

Four places in core/avr refuse an address inside the space. The ADC's two (ADATE, and a channel with no answer) say why with OH-440. The patch does the same for the other two: timer 0's counter, and the TWI asked for a byte after its read address went unanswered. `note_fault` takes the reason as an optional last argument, so the plain message in abi.py stays for a peripheral that gives none. OH-439's watchdog, on its branch, is one such: its `note_fault(watchdog_.control, false)` needs a reason too.

Checked on OH-440's commit with the patch: the whole suite, and every checker that runs here (three need a PICSimLab source checkout and skip). Both changed tests fail on the core as it was, and cutting any one of the four reasons fails a test. An architect review approved it.

To land it once OH-440 is done: claim the five files in the patch, take the patch out of this file and `git apply --3way` it, rebuild the cores, and run the tests. OH-448 is done, so this ticket holds the two test files now. OH-440 is done too. OH-467 claimed core/avr/cpu.cc, cpu.h and abi.py seconds before this ticket did, for one short turn; this ticket asks for the turn after it, ahead of the next long one. The patch applies to master at 071d9db7. The ABI version does not move.

## The patch

```diff
diff --git a/core/avr/abi.py b/core/avr/abi.py
index 862ae814..63bfa49c 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -778,8 +778,7 @@ class Cpu:
         size = self.program_words if program else self.data_bytes
         unit = "words" if program else "bytes"
         if address < size:
-            # Inside it, so a peripheral refused a write: TCNT0 at any time,
-            # or TWCR asking an empty bus for a byte after a refused read.
+            # Inside it, so a peripheral refused a write and gave no reason.
             return (
                 f"the peripheral at 0x{address:04x} refused that write, "
                 f"because this model has no true answer to it: see "
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 0b553aaa..790de691 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -241,9 +241,11 @@ bool Cpu::write_data(uint16_t address, uint8_t value) {
     //
     // Nothing in `framework-arduino-avr` writes TCNT0; `analogWrite` touches
     // OCR0A and OCR0B. The day something does, this
-    // faults and names the address, which is the loud answer.
+    // faults and says why, which is the loud answer.
     if (has_timer_ && address == timer_.counter) {
-        note_fault(address, false);
+        note_fault(address, false,
+                   "timer 0's counter is worked out from the instructions executed, "
+                   "so there is nowhere to keep a value written to it");
         return false;
     }
     // Timer 2's count is stored, so it takes the write. The datasheet hides a
@@ -803,8 +805,7 @@ bool Cpu::hold_adc(const uint16_t* codes) {
 }
 
 void Cpu::refuse_adc(const std::string& why) const {
-    note_fault(adc_.control, false);
-    refusal_ = why;
+    note_fault(adc_.control, false, why);
 }
 
 bool Cpu::write_adc_control(uint8_t value) {
@@ -954,7 +955,10 @@ bool Cpu::write_twi_control(uint8_t value) {
                 case kTwMrSlaNack:
                     // The datasheet's Table 21-4 offers only a START or a STOP
                     // here, and does not say what a third choice would do.
-                    note_fault(twi_.control, false);
+                    note_fault(twi_.control, false,
+                               "the TWI was asked for a byte after its read address "
+                               "went unanswered, where the datasheet offers only a "
+                               "START or a STOP");
                     return false;
                 default:
                     next = kTwMtDataNack;
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index c95a1639..3b61bc9a 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -690,10 +690,11 @@ public:
     /// The address of the most recent refused access, for the message.
     uint32_t fault_address() const { return fault_address_; }
     bool fault_was_program() const { return fault_was_program_; }
-    void note_fault(uint32_t address, bool program) const {
+    /// `why` is a peripheral's own words, for an address inside the space.
+    void note_fault(uint32_t address, bool program, const std::string& why = "") const {
         fault_address_ = address;
         fault_was_program_ = program;
-        refusal_.clear();
+        refusal_ = why;
     }
 
     /// Why a peripheral refused the most recent refused access. Empty when the
diff --git a/tests/avr/test_timer.py b/tests/avr/test_timer.py
index fbf8d82e..afb6a9bc 100644
--- a/tests/avr/test_timer.py
+++ b/tests/avr/test_timer.py
@@ -183,7 +183,9 @@ def test_writing_the_counter_is_refused_rather_than_dropped(uno):
     """
     with pytest.raises(abi.MemoryFault) as caught:
         uno.write_data(board.TCNT0, 0)
-    assert "0x0046" in str(caught.value)
+    said = str(caught.value)
+    assert "0x0046 was refused: timer 0's counter" in said
+    assert "outside" not in said
 
 
 def test_a_timer_outside_the_data_space_is_refused_with_its_numbers(uno):
diff --git a/tests/avr/test_twi.py b/tests/avr/test_twi.py
index 63a6e1bd..2e0aff32 100644
--- a/tests/avr/test_twi.py
+++ b/tests/avr/test_twi.py
@@ -151,7 +151,7 @@ def test_a_byte_asked_for_after_a_refused_read_is_refused_by_name(twi):
     before = [twi.read_data(at) for at in (TWCR, TWSR, TWDR)]
     with pytest.raises(abi.MemoryFault) as caught:
         go(twi)
-    assert "0x00bc refused that write" in str(caught.value)
+    assert "0x00bc was refused: the TWI" in str(caught.value)
     assert "outside" not in str(caught.value)
     assert [twi.read_data(at) for at in (TWCR, TWSR, TWDR)] == before
     assert go(twi, TWSTO) == (False, 0xF8)
```
