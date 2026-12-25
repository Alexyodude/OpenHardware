---
id: OH-456
title: The simulated Uno's ADC refuses the auto trigger and free running mode
status: in-progress
priority: P2
owner: worker/oh-456
created: '2026-12-24'
touches:
- tests/avr/test_adc_auto_trigger.py
- tests/avr/arduino/free_running.cpp
- tests/avr/test_adc.py
- core/avr/exec.cc
---

Found in OH-440, which gives the simulated Uno an ADC. A sketch that sets ADATE in ADCSRA asks the ADC to start conversions by itself: again as each one ends (free running), or on a timer, pin change or comparator event that ADTS2:0 in ADCSRB picks (ATmega328P datasheet 7810D, section 23.4 and Table 23-6). core/avr models none of that, so a store that sets ADATE faults and says so, rather than leave a sketch waiting for a result that never comes. analogRead does not use it; sketches that sample audio or a waveform do. Needs: free running first, where the end of a conversion starts the next, and the ADTS sources that are modelled after that, with the others still refused by name. Done when a compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks. Files it needs: core/avr/cpu.h, core/avr/cpu.cc and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h and core/avr/cpu.cc are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master, so there is no ADC here to add free running mode to. Take it once OH-440 has landed and the AVR queue is through.

**Note 2026-12-24 (worker/oh-456):** Taken while OH-438 and OH-440 are not on master. It was first built on the local branch `oh-440-adc-on-438` (the last note says where it is now), and claims only its own new test files until `core/avr/cpu.h`, `core/avr/cpu.cc` and `tests/avr/test_adc.py` are free. It lands after OH-440.

## Milestones

- [x] 1. In free running mode, one start gives a result after 25 ADC clocks and then one every 13, whether or not ADIF is cleared (`tests/avr/test_adc_auto_trigger.py`).
- [x] 2. A compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks.
- [x] 3. Timer 0's overflow and timer 1's compare match B, overflow and capture each start a conversion on the rise of their flag, as Table 23-6 and section 23.4 say.
- [x] 4. ADATE with any other ADTS source is refused, and the message names the source.
- [ ] 5. The new tests fail on OH-440's core without this change, and the full suite and `tools/checkall.py` pass with it.

**Note 2026-12-24, blocked by OH-440:** the change is written, tested and reviewed, and none of it is on master. It edits OH-440's ADC, so it goes in after OH-440 and not before. It is the patch below, one commit (2847bc3e) on the local branch `oh-456-adc`, on top of OH-440's commit 3c7bdfbf (`oh-440-adc-on-441`). That parent is OH-440's to land.

**What it does.**

- ADTS2:0 in ADCSRB picks what starts a conversion while ADATE is set: the end of the last one (free running), or the rise of timer 0's overflow flag or of timer 1's compare match B, overflow or capture flag. A conversion a flag started takes 13.5 ADC clocks (Table 23-1).
- The analog comparator, external interrupt 0 and timer 0's compare match A are refused by name, at whichever store completes the pair, because nothing here raises them. When OH-446 models the pin interrupts, or something raises OCF0A, `Cpu::adc_trigger` is the one place that lists them.
- A conversion that starts by itself on a channel with no code has no store to fault, so the next step is refused, until ADMUX or the held voltages give an answer or ADCSRA is written.
- **Decided: an idle sleep starts a conversion only with ADATE clear.** Section 23.6 asks for single conversion mode; section 9.3 does not repeat that. With ADATE set the trigger alone starts one, and a sleep no trigger could end is refused.
- Not modelled: the three CPU clocks that synchronise a trigger.

**What was run on 2847bc3e.** The whole suite passes. So does every row of `tools/checkall.py` that runs here, but for the claim check, which names the files OH-440 and OH-448 hold; that is why milestone 5 is not ticked. Three rows need a PICSimLab source checkout and say SKIPPED. On OH-440's earlier commit a18240ae without this change, whose core differs only by OH-461's fix to `fmuls`, every test of the new file fails. An opus architect approved the commit before the last rebase, after 400 random sleeps run beside the same program awake: none that would have ended was refused. After that approval only a comment was re-wrapped and one test extended.

**To land it once OH-440 is done:** claim the files, with `set OH-456 --touch` and all of `core/avr/abi.h core/avr/abi.py core/avr/cpu.cc core/avr/cpu.h core/avr/exec.cc webui/boards/atmega328p.py tests/avr/test_adc.py tests/avr/test_adc_auto_trigger.py tests/avr/arduino/free_running.cpp`. Save the block below to a file and `git apply --3way` it, or cherry-pick 2847bc3e. The docstring of `webui/boards/atmega328p.py` has conflicted at each rebase, in the paragraph that lists what is absent: keep both changes. Then `python tools/build_core.py`, the whole suite and `tools/checkall.py`, tick milestone 5, and land. It moves no ABI version. OH-457's patch applies on top of this one without a conflict.

```diff
diff --git a/core/avr/abi.h b/core/avr/abi.h
index e0a884d5..acdacff8 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -139,8 +139,9 @@ AVR_API int avr_map_eeprom(AvrCpu* cpu, uint16_t control, uint16_t data,
 /// Give the machine an ADC. Call AFTER `avr_configure`, which drops it.
 ///
 /// `data` is ADCL's DATA address and ADCH is the byte after it; `control` is
-/// ADCSRA and `mux` is ADMUX. `vector` is a WORD address. Returns 0 and maps
-/// nothing if one is out of range or two registers are the same.
+/// ADCSRA, ADCSRB is the byte after that, and `mux` is ADMUX. `vector` is a
+/// WORD address. Returns 0 and maps nothing if one is out of range or two
+/// registers are the same.
 AVR_API int avr_map_adc(AvrCpu* cpu, uint16_t data, uint16_t control,
                         uint16_t mux, uint32_t vector);
 
diff --git a/core/avr/abi.py b/core/avr/abi.py
index 862ae814..92f3a0f1 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -532,8 +532,9 @@ class Cpu:
         """Give the machine an ADC. Call after `configure`, which drops it.
 
         `data` is ADCL and ADCH is the byte after it; `control` is ADCSRA and
-        `mux` is ADMUX, all DATA addresses. `vector` is a WORD address. Until
-        `hold_adc` says what is on the pins, no selection has an answer.
+        ADCSRB is the byte after it; `mux` is ADMUX. All are DATA addresses, and
+        `vector` is a WORD address. Until `hold_adc` says what is on the pins,
+        no selection has an answer.
         """
         # The bounds check is `map_port`'s, for the same reason.
         inside = (all(0 <= address < self.data_bytes
@@ -543,10 +544,11 @@ class Cpu:
                 self._handle, data, control, mux, vector):
             raise AbiError(
                 f"cannot map an ADC with data=0x{data:04x} and the byte after "
-                f"it, control=0x{control:04x}, mux=0x{mux:04x} in "
-                f"{self.data_bytes} bytes of data, vector=0x{vector:04x} in "
-                f"{self.program_words} words of program: each must be inside "
-                f"its space and no two registers the same"
+                f"it, control=0x{control:04x} and the byte after it, "
+                f"mux=0x{mux:04x} in {self.data_bytes} bytes of data, "
+                f"vector=0x{vector:04x} in {self.program_words} words of "
+                f"program: each must be inside its space and no two registers "
+                f"the same"
             )
 
     def hold_adc(self, codes: typing.Mapping[int, int]) -> None:
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 0b553aaa..153ce6d9 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -91,6 +91,7 @@ void Cpu::reset() {
     adc_sample_ = 0;
     adc_result_ = 0;
     adc_done_at_ = 0;
+    adc_due_ = 0;
     note_fault(0, false);
     std::fill(data_.begin(), data_.end(), static_cast<uint8_t>(0));
     std::fill(program_.begin(), program_.end(), static_cast<uint16_t>(0xFFFF));
@@ -265,6 +266,9 @@ bool Cpu::write_data(uint16_t address, uint8_t value) {
         if (address == adc_.control) {
             return write_adc_control(value);
         }
+        if (address == adc_.control + 1) {
+            return write_adc_trigger(value);
+        }
         if (address == adc_.mux) {
             data_[address] = static_cast<uint8_t>(value & ~kAdcReservedMux);
             return true;
@@ -377,6 +381,9 @@ uint8_t Cpu::timer_count() const {
 
 void Cpu::note_executed() {
     ++executed_;
+    // Taken before the timers move, and after whatever the program stored, so
+    // a flag it has just cleared can rise again on this clock.
+    const bool trigger_was_low = has_adc_ && !adc_trigger_is_up();
     if (has_compare_timer_) {
         // The prescaler runs freely, so a tick falls where `executed_` is a
         // multiple of it and not that long after the clock was selected.
@@ -388,23 +395,21 @@ void Cpu::note_executed() {
     if (has_timer16_) {
         tick_timer16();
     }
-    if (has_adc_ && (data_[adc_.control] & kAdcStart) && executed_ >= adc_done_at_) {
-        adc_result_ = adc_sample_;
-        data_[adc_.control] = static_cast<uint8_t>(
-            (data_[adc_.control] & ~kAdcStart) | kAdcFlag);
-    }
-    if (!has_timer_) {
-        return;
+    if (has_timer_) {
+        // The overflow flag is set **whether or not the interrupt is enabled**,
+        // because that is what makes `micros()` correct: it reads the flag
+        // directly to notice an overflow that has happened but not yet been
+        // serviced, and adds one to the count itself.
+        const uint64_t now = executed_ / timer_.instructions_per_tick;
+        if ((now >> 8) != (timer_ticks_ >> 8)) {
+            data_[timer_.flag] |= static_cast<uint8_t>(1u << timer_.bit);
+        }
+        timer_ticks_ = now;
     }
-    // The overflow flag is set **whether or not the interrupt is enabled**,
-    // because that is what makes `micros()` correct: it reads the flag
-    // directly to notice an overflow that has happened but not yet been
-    // serviced, and adds one to the count itself.
-    const uint64_t now = executed_ / timer_.instructions_per_tick;
-    if ((now >> 8) != (timer_ticks_ >> 8)) {
-        data_[timer_.flag] |= static_cast<uint8_t>(1u << timer_.bit);
+    // Last, because a timer's flag can start a conversion.
+    if (has_adc_) {
+        tick_adc(trigger_was_low);
     }
-    timer_ticks_ = now;
 }
 
 // --- timer 1 -----------------------------------------------------------------
@@ -727,25 +732,35 @@ const Interrupt* Cpu::pending_interrupt() const {
     return nullptr;
 }
 
-bool Cpu::can_be_raised(const Interrupt& source) const {
-    if (has_compare_timer_ && source.flag == compare_timer_.flag) {
+bool Cpu::can_be_raised(uint16_t flag, uint8_t mask) const {
+    if (has_compare_timer_ && flag == compare_timer_.flag) {
         return compare_timer_prescaler() != 0;
     }
-    if (has_timer16_ && source.flag == timer16_.flag) {
+    if (has_timer16_ && flag == timer16_.flag) {
         // Nothing drives the capture pin, so the capture flag only ever goes
         // up where ICR1 is the top.
         return timer16_prescaler() != 0 &&
-               (source.flag_mask != 1u << kCaptureBit ||
-                waveform().top == Waveform::Capture);
+               (mask != 1u << kCaptureBit || waveform().top == Waveform::Capture);
     }
-    if (has_adc_ && source.flag == adc_.control) {
-        // An ADC that is on is not idle even at rest, because `sleep` starts a
-        // conversion.
-        return (data_[adc_.control] & kAdcEnable) != 0;
+    if (has_adc_ && flag == adc_.control) {
+        const uint8_t control = data_[adc_.control];
+        if ((control & kAdcEnable) == 0) {
+            return false;
+        }
+        if ((control & kAdcStart) || (control & kAdcAutoTrigger) == 0) {
+            // Converting, or `sleep` is about to start it.
+            return true;
+        }
+        // Waiting for its trigger. Free running waits for the end of a
+        // conversion, and none is running.
+        const uint8_t source = data_[adc_.control + 1] & kAdcSource;
+        const AdcTrigger trigger = adc_trigger(source);
+        return source != 0 && !adc_trigger_is_up() &&
+               can_be_raised(trigger.flag, trigger.mask);
     }
     // A TWI operation ends before the next instruction, so one that is not
     // pending now is not under way either.
-    return !(has_twi_ && source.flag == twi_.control);
+    return !(has_twi_ && flag == twi_.control);
 }
 
 bool Cpu::interrupt_possible() const {
@@ -756,7 +771,8 @@ bool Cpu::interrupt_possible() const {
         return false;
     }
     for (const Interrupt& source : interrupts_) {
-        if ((data_[source.enable] & source.enable_mask) && can_be_raised(source)) {
+        if ((data_[source.enable] & source.enable_mask) &&
+            can_be_raised(source.flag, source.flag_mask)) {
             return true;
         }
     }
@@ -777,9 +793,11 @@ bool Cpu::map_adc(const Adc& adc) {
     // Checked once here, as `map_timer` does and for its reason.
     const uint32_t size = static_cast<uint32_t>(data_.size());
     const uint32_t high = adc.data + 1u;
-    if (high >= size || adc.control >= size || adc.mux >= size ||
-        adc.control == adc.data || adc.control == high || adc.mux == adc.data ||
-        adc.mux == high || adc.mux == adc.control || adc.vector >= program_.size()) {
+    const uint32_t trigger = adc.control + 1u;
+    if (high >= size || trigger >= size || adc.mux >= size ||
+        adc.control == adc.data || adc.control == high || trigger == adc.data ||
+        adc.mux == adc.data || adc.mux == high || adc.mux == adc.control ||
+        adc.mux == trigger || adc.vector >= program_.size()) {
         return false;
     }
     adc_ = adc;
@@ -787,7 +805,9 @@ bool Cpu::map_adc(const Adc& adc) {
     adc_codes_.assign(kAdcSelections, kAdcNoAnswer);
     adc_warm_ = false;
     adc_result_ = 0;
+    adc_due_ = 0;
     data_[adc.control] = 0;
+    data_[trigger] = 0;
     list_interrupts();
     return true;
 }
@@ -807,10 +827,96 @@ void Cpu::refuse_adc(const std::string& why) const {
     refusal_ = why;
 }
 
+Cpu::AdcTrigger Cpu::adc_trigger(uint8_t source) const {
+    if (source == 0) {
+        return {adc_.control, kAdcFlag};
+    }
+    if (source == 4 && has_timer_) {
+        return {timer_.flag, static_cast<uint8_t>(1u << timer_.bit)};
+    }
+    if (source >= 5 && has_timer16_) {
+        constexpr uint8_t bits[] = {kCompareBBit, kOverflowBit, kCaptureBit};
+        return {timer16_.flag, static_cast<uint8_t>(1u << bits[source - 5])};
+    }
+    return {0, 0};
+}
+
+bool Cpu::adc_trigger_is_up() const {
+    const AdcTrigger trigger = adc_trigger(data_[adc_.control + 1] & kAdcSource);
+    return (data_[trigger.flag] & trigger.mask) != 0;
+}
+
+bool Cpu::can_auto_trigger(uint8_t source) const {
+    if (adc_trigger(source).mask != 0) {
+        return true;
+    }
+    static const char* const names[] = {
+        "free running mode",         "the analog comparator",
+        "external interrupt 0",      "timer 0's compare match A",
+        "timer 0's overflow",        "timer 1's compare match B",
+        "timer 1's overflow",        "timer 1's capture event",
+    };
+    refuse_adc("ADATE with ADTS2:0 at " + std::to_string(source) +
+               " starts the ADC on " + names[source] +
+               ", and nothing here raises that");
+    return false;
+}
+
+/// Store ADCSRB. Section 23.9.4: moving from a source whose flag is clear to
+/// one whose flag is set is an edge like any other, except into free running.
+bool Cpu::write_adc_trigger(uint8_t value) {
+    const uint16_t address = static_cast<uint16_t>(adc_.control + 1);
+    const uint8_t source = value & kAdcSource;
+    const uint8_t control = data_[adc_.control];
+    if (control & kAdcAutoTrigger) {
+        if (!can_auto_trigger(source)) {
+            return false;
+        }
+        const AdcTrigger next = adc_trigger(source);
+        if (source != 0 && !adc_trigger_is_up() && (data_[next.flag] & next.mask) &&
+            (control & (kAdcEnable | kAdcStart)) == kAdcEnable &&
+            !start_conversion(control, kAdcTriggeredHalfClocks)) {
+            return false;
+        }
+    }
+    data_[address] = static_cast<uint8_t>(value & (kAdcComparatorMux | kAdcSource));
+    return true;
+}
+
+/// One clock of the converter: end the conversion that is due to end, and start
+/// the one the auto trigger asks for.
+void Cpu::tick_adc(bool trigger_was_low) {
+    uint8_t& control = data_[adc_.control];
+    const bool ended = (control & kAdcStart) && executed_ >= adc_done_at_;
+    if (ended) {
+        adc_result_ = adc_sample_;
+        control = static_cast<uint8_t>((control & ~kAdcStart) | kAdcFlag);
+    }
+    // An edge while one is still running is ignored (section 23.3), and so is
+    // one the trigger is not enabled for.
+    const uint8_t armed = kAdcEnable | kAdcAutoTrigger;
+    if ((control & (armed | kAdcStart)) != armed) {
+        return;
+    }
+    if ((data_[adc_.control + 1] & kAdcSource) == 0) {
+        // Free running is the end of one starting the next, "independently of
+        // whether the ADC interrupt flag, ADIF is cleared or not".
+        adc_due_ = ended ? kAdcHalfClocks : adc_due_;
+    } else if (trigger_was_low && adc_trigger_is_up()) {
+        adc_due_ = kAdcTriggeredHalfClocks;
+    }
+    // No instruction asked for this one, so a refusal has none to stop. It
+    // stays due, and `step` refuses the next one.
+    start_due_conversion();
+}
+
+bool Cpu::start_due_conversion() {
+    return adc_due_ == 0 || start_conversion(data_[adc_.control], adc_due_);
+}
+
 bool Cpu::write_adc_control(uint8_t value) {
-    if (value & kAdcAutoTrigger) {
-        refuse_adc("ADATE asks the ADC to start conversions by itself, and "
-                   "nothing here models the auto trigger");
+    if ((value & kAdcAutoTrigger) &&
+        !can_auto_trigger(data_[adc_.control + 1] & kAdcSource)) {
         return false;
     }
     const uint8_t was = data_[adc_.control];
@@ -824,16 +930,18 @@ bool Cpu::write_adc_control(uint8_t value) {
         // Already converting. Writing a zero to ADSC "has no effect".
         now |= kAdcStart;
     } else if (value & kAdcStart) {
-        return start_conversion(now);
+        return start_conversion(now, kAdcHalfClocks);
     }
+    adc_due_ = 0;
     data_[adc_.control] = now;
     return true;
 }
 
-/// Start converting what ADMUX selects, with ADCSRA at `control` and ADSC. The
-/// channel and reference are taken here, because they are locked "once the
-/// conversion starts" (section 23.5).
-bool Cpu::start_conversion(uint8_t control) {
+/// Start converting what ADMUX selects, with ADCSRA at `control` and ADSC, for
+/// `half_clocks` unless it is the first since ADEN was set. The channel and
+/// reference are taken here, because they are locked "once the conversion
+/// starts" (section 23.5).
+bool Cpu::start_conversion(uint8_t control, uint32_t half_clocks) {
     const uint8_t mux = data_[adc_.mux];
     const uint16_t code = adc_codes_[mux & kAdcSelection];
     if (code == kAdcNoAnswer) {
@@ -846,8 +954,10 @@ bool Cpu::start_conversion(uint8_t control) {
     // Table 23-5, page 219: a division factor of 2 for ADPS at 0 and at 1, and
     // two to the power of ADPS after that.
     const uint32_t divide = 1u << std::max<int>(1, control & kAdcPrescaler);
-    adc_done_at_ = executed_ + (adc_warm_ ? kAdcClocks : kAdcFirstClocks) * divide;
+    adc_done_at_ =
+        executed_ + (adc_warm_ ? half_clocks : kAdcFirstHalfClocks) * divide / 2;
     adc_warm_ = true;
+    adc_due_ = 0;
     data_[adc_.control] = static_cast<uint8_t>(control | kAdcStart);
     return true;
 }
@@ -856,7 +966,9 @@ bool Cpu::sleep() {
     if (has_adc_) {
         const uint8_t control = data_[adc_.control];
         const uint8_t both = kAdcEnable | kAdcInterrupt;
-        if ((control & (both | kAdcStart)) == both && !start_conversion(control)) {
+        // Section 23.6 asks for single conversion mode, so not with ADATE set.
+        if ((control & (both | kAdcStart | kAdcAutoTrigger)) == both &&
+            !start_conversion(control, kAdcHalfClocks)) {
             return false;
         }
     }
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index c95a1639..3462bf7d 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -380,11 +380,24 @@ struct Twi {
 /// faults and `refusal` says which one. An invented number would read as a
 /// measurement.
 ///
+/// ## The auto trigger
+///
+/// With ADATE set, ADTS in ADCSRB picks what starts a conversion: the end of
+/// the last one, which is free running, or the rise of timer 0's overflow flag
+/// or of timer 1's compare match B, overflow or capture flag (Table 23-6). Only
+/// the rise counts, so a flag nothing clears starts one conversion. **A source
+/// nothing here raises is refused by name**, at whichever store completes the
+/// pair, because a sketch waiting on it would wait forever. That is the source
+/// and not the timer's mode: the capture flag is accepted, and never rises
+/// while ICR1 is not timer 1's top.
+///
+/// A conversion that starts by itself on a selection with no code has no store
+/// to fault, so the step after it is refused, and every one after that until
+/// the selection has an answer or ADCSRA is written.
+///
 /// ## What is not modelled
 ///
-/// - The auto trigger, and with it free running: a write that sets ADATE is
-///   refused rather than stored, because nothing here would trigger. ADCSRB is
-///   an ordinary byte.
+/// - The three CPU clocks that synchronise a trigger.
 /// - The lock that reading ADCL puts on the data register until ADCH is read.
 ///   A sketch that reads them the wrong way round, or ADCL alone, loses
 ///   results on the part and not here.
@@ -395,34 +408,39 @@ struct Twi {
 ///   at once, where the part's first answer after switching may be wrong.
 /// - PRADC, which would stop it, and DIDR0.
 /// - ADC noise reduction sleep, which `step` refuses. Idle sleep starts a
-///   conversion as section 23.6 says, **but only with ADIE set**. Section 9.3
-///   starts one whenever ADEN is, and Arduino's `init()` leaves ADEN set in
-///   every sketch, so a sketch that only sleeps would be refused for a channel
-///   it never asked about.
+///   conversion as section 23.6 says, in single conversion mode and **only
+///   with ADIE set**. Section 9.3 starts one whenever ADEN is, and Arduino's
+///   `init()` leaves ADEN set in every sketch, so a sketch that only sleeps
+///   would be refused for a channel it never asked about. With ADATE set the
+///   trigger alone starts one.
 struct Adc {
     uint16_t data = 0;        //< ADCL, as a DATA address; ADCH is the next one
-    uint16_t control = 0;     //< ADCSRA
+    uint16_t control = 0;     //< ADCSRA; ADCSRB is the next one
     uint16_t mux = 0;         //< ADMUX
     uint32_t vector = 0;      //< the handler, as a WORD address
 };
 
-/// ADCSRA's and ADMUX's bits. ATmega328P datasheet 7810D, sections 23.9.1 and
-/// 23.9.2, pages 217 to 219.
+/// ADCSRA's, ADCSRB's and ADMUX's bits. ATmega328P datasheet 7810D, sections
+/// 23.9.1, 23.9.2 and 23.9.4, pages 217 to 220.
 constexpr uint8_t kAdcPrescaler = 0x07;    //< ADPS2:0
 constexpr uint8_t kAdcInterrupt = 1u << 3; //< ADIE
 constexpr uint8_t kAdcFlag = 1u << 4;      //< ADIF
-constexpr uint8_t kAdcAutoTrigger = 1u << 5;
+constexpr uint8_t kAdcAutoTrigger = 1u << 5; //< ADATE
 constexpr uint8_t kAdcStart = 1u << 6;     //< ADSC, reads one while converting
 constexpr uint8_t kAdcEnable = 1u << 7;    //< ADEN
+constexpr uint8_t kAdcSource = 0x07;       //< ADTS2:0
+constexpr uint8_t kAdcComparatorMux = 1u << 6;  //< ACME, stored and no more
 constexpr uint8_t kAdcReservedMux = 1u << 4;  //< "will always read as zero"
 constexpr uint8_t kAdcLeftAdjust = 1u << 5;   //< ADLAR
 /// What picks an answer: REFS1:0 and MUX3:0.
 constexpr uint8_t kAdcSelection = 0xCF;
 
-/// How long a conversion takes, in ADC clocks. Table 23-1, page 210: the first
-/// after ADEN is set also initialises the analog circuitry.
-constexpr uint32_t kAdcFirstClocks = 25;
-constexpr uint32_t kAdcClocks = 13;
+/// How long a conversion takes, in halves of an ADC clock. Table 23-1, page
+/// 210: 25 clocks for the first after ADEN is set, which also initialises the
+/// analog circuitry, then 13, or 13.5 for one a trigger started.
+constexpr uint32_t kAdcFirstHalfClocks = 50;
+constexpr uint32_t kAdcHalfClocks = 26;
+constexpr uint32_t kAdcTriggeredHalfClocks = 27;
 
 /// `hold_adc`'s table: one entry for each value of ADMUX, and the entry that
 /// says there is no answer. Ten bits is the most an answer can be.
@@ -569,7 +587,8 @@ public:
 
     /// True when something modelled could interrupt: SREG's I is set, and an
     /// enabled source is pending, has a clock that will bring it round, or is an
-    /// ADC that is on, because `sleep` starts a conversion on one.
+    /// ADC that is converting, that `sleep` will start, or whose trigger can
+    /// still rise.
     bool interrupt_possible() const;
 
     /// The source whose vector the next step must take instead of the next
@@ -614,7 +633,7 @@ public:
     /// is where the handler returns to.
     ///
     /// Falling asleep starts a conversion if the ADC and its interrupt are
-    /// enabled. False, and awake, if that conversion is refused.
+    /// enabled and ADATE is clear. False, and awake, if that conversion is refused.
     bool sleep();
     void wake() { sleeping_ = false; }
     bool sleeping() const { return sleeping_; }
@@ -680,6 +699,10 @@ public:
     /// more bit set would toggle every pin that was high.
     bool write_bit(uint16_t address, uint8_t bit, bool on);
 
+    /// Make the start the ADC's auto trigger asked for and could not have.
+    /// False while the selection still has no answer.
+    bool start_due_conversion();
+
     /// Instructions retired. The other cores grew this for a timer; here it is
     /// the only way a test can say how far a program got — and, with a timer,
     /// an EEPROM or an ADC mapped, it is also the clock, so a step spent asleep
@@ -707,7 +730,18 @@ private:
     bool eeprom_armed() const { return executed_ < eeprom_armed_until_; }
     void write_eeprom_control(uint8_t value);
     bool write_adc_control(uint8_t value);
-    bool start_conversion(uint8_t control);
+    bool write_adc_trigger(uint8_t value);
+    bool start_conversion(uint8_t control, uint32_t half_clocks);
+    void tick_adc(bool trigger_was_low);
+    /// The flag whose rise ADTS picks. No mask when nothing here raises it.
+    struct AdcTrigger {
+        uint16_t flag;
+        uint8_t mask;
+    };
+    AdcTrigger adc_trigger(uint8_t source) const;
+    bool adc_trigger_is_up() const;
+    /// False, with the refusal noted, for a source nothing here raises.
+    bool can_auto_trigger(uint8_t source) const;
     void refuse_adc(const std::string& why) const;
 
     std::vector<uint16_t> program_;
@@ -772,7 +806,7 @@ private:
     void write_timer16(uint16_t offset, uint8_t value);
     void tick_timer16();
     /// Whether anything running will ever set this source's flag.
-    bool can_be_raised(const Interrupt& source) const;
+    bool can_be_raised(uint16_t flag, uint8_t mask) const;
 
     bool inhibit_ = false;
     bool sleeping_ = false;
@@ -804,6 +838,7 @@ private:
     uint16_t adc_sample_ = 0;    //< what the running conversion will give
     uint16_t adc_result_ = 0;    //< what the data register holds
     uint64_t adc_done_at_ = 0;   //< `executed_` when the running one ends
+    uint32_t adc_due_ = 0;       //< half clocks of an automatic start not made yet
 
     // `mutable` because the read path is const and a fault address is a
     // diagnostic rather than state the program can see — the same reasoning
diff --git a/core/avr/exec.cc b/core/avr/exec.cc
index 33b323aa..ae38be15 100644
--- a/core/avr/exec.cc
+++ b/core/avr/exec.cc
@@ -294,6 +294,10 @@ StepResult skip_next(Cpu& cpu) {
 }  // namespace
 
 StepResult step(Cpu& cpu) {
+    if (!cpu.start_due_conversion()) {
+        return StepResult::MemoryFault;
+    }
+
     // --- an interrupt, if one is due ---------------------------------------
     //
     // Before the fetch, because an interrupt is taken *instead of* the next
@@ -485,11 +489,12 @@ StepResult step(Cpu& cpu) {
     // The deeper modes stop timer 0's clock. Power-save and extended standby
     // can leave timer 2 running and are refused too, because only idle is
     // modelled. Idle needs I set, and one of these enabled: EEPROM ready, or an
-    // interrupt of a timer that is running or of an ADC that is on, whose
-    // conversion this sleep starts. A TWI operation ends before the next
-    // instruction, so none is ever under way in a sleep, and its interrupt
-    // wakes one only if it is due already. Halting with none of those would
-    // spin a run loop forever with no sign of why; a refusal names the word.
+    // interrupt of a timer that is running or of an ADC that will convert:
+    // this sleep starts it, or with ADATE set its trigger does. A TWI operation
+    // ends before the next instruction, so none is ever under way in a sleep,
+    // and its interrupt wakes one only if it is due already. Halting with none
+    // of those would spin a run loop forever with no sign of why; a refusal
+    // names the word.
     // An event a timer's registers can never reach, such as OCR2B or OCR1B
     // above TOP, is not looked for: that sleep halts here as it does on the
     // part. ICF1 is, where ICR1 is not the top, because then only the capture
diff --git a/tests/avr/arduino/free_running.cpp b/tests/avr/arduino/free_running.cpp
new file mode 100644
index 00000000..498c2bb3
--- /dev/null
+++ b/tests/avr/arduino/free_running.cpp
@@ -0,0 +1,40 @@
+// OpenHardware — the ADC in free running mode, read by its interrupt.
+//
+// SPDX-License-Identifier: MIT
+// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+//
+// OH-456. ADATE with ADTS2:0 at 0, started once: the end of each conversion
+// starts the next, so the interrupt runs again and again with nothing here
+// asking for it. Before the auto trigger was modelled the store to ADCSRA was
+// refused and the sketch stopped in `setup`.
+//
+// As with every sketch here the binary is not committed, for the licence
+// reason `blink.cpp` states.
+
+#include <Arduino.h>
+
+volatile uint16_t latest;
+volatile uint8_t conversions;
+
+ISR(ADC_vect) {
+    latest = ADC;
+    if (++conversions == 20) {
+        digitalWrite(13, HIGH);
+    }
+}
+
+void setup() {
+    pinMode(13, OUTPUT);
+    Serial.begin(9600);
+    ADMUX = _BV(REFS0);
+    ADCSRB = 0;
+    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADATE) | _BV(ADIE) | 7;
+    while (conversions < 20) {
+    }
+    noInterrupts();
+    const uint16_t code = latest;
+    interrupts();
+    Serial.println(code);
+}
+
+void loop() {}
diff --git a/tests/avr/test_adc.py b/tests/avr/test_adc.py
index c90bc153..14015eab 100644
--- a/tests/avr/test_adc.py
+++ b/tests/avr/test_adc.py
@@ -230,7 +230,8 @@ def test_a_selection_with_no_answer_is_refused_where_it_starts(adc):
         adc.step()
 
 
-def test_the_auto_trigger_is_refused(adc):
+def test_an_auto_trigger_nothing_raises_is_refused(adc):
+    adc.write_data(board.ADCSRB, 1)
     adc.set_reg(16, ADEN | ADATE)
     adc.write_program(0, STS_R16)
     adc.write_program(1, ADCSRA)
@@ -240,6 +241,7 @@ def test_the_auto_trigger_is_refused(adc):
 
 
 def test_a_refusal_does_not_colour_the_next_fault(adc):
+    adc.write_data(board.ADCSRB, 1)
     with pytest.raises(abi.MemoryFault, match="ADATE"):
         adc.write_data(ADCSRA, ADATE)
     with pytest.raises(abi.MemoryFault, match="outside") as caught:
@@ -288,6 +290,8 @@ def test_an_adc_that_cannot_be_mapped_is_refused(cpu):
     wrong += [{name: cpu.data_bytes} for name in ("data", "control", "mux")]
     wrong += [dict(data=cpu.data_bytes - 1), dict(control=ADCL), dict(control=ADCH),
               dict(mux=ADCL), dict(mux=ADCH), dict(mux=ADCSRA),
+              dict(mux=ADCSRA + 1), dict(control=ADCL - 1),
+              dict(control=cpu.data_bytes - 1),
               dict(vector=cpu.program_words), dict(vector=-1),
               dict(vector=board.ADC_VECTOR + (1 << 32))]
     for change in wrong:
diff --git a/tests/avr/test_adc_auto_trigger.py b/tests/avr/test_adc_auto_trigger.py
new file mode 100644
index 00000000..a86127a9
--- /dev/null
+++ b/tests/avr/test_adc_auto_trigger.py
@@ -0,0 +1,462 @@
+# OpenHardware — the ADC that starts itself, OH-456.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# ADATE hands the start of a conversion to whatever ADTS2:0 picks: the end of
+# the last one, which is free running, or the rise of a timer's flag. The
+# conversion itself is `test_adc.py`'s.
+#
+# Section and table numbers are the ATmega328P datasheet's, 7810D.
+
+import pytest
+
+from core.avr import abi
+from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
+from tests.avr.test_arduino_sketch import HERE as SKETCHES
+from webui import api
+from webui.boards import atmega328p as board
+
+ADCSRA, ADCSRB, ADMUX = board.ADCSRA, board.ADCSRB, board.ADMUX
+ADEN, ADSC, ADATE, ADIF, ADIE = 0x80, 0x40, 0x20, 0x10, 0x08
+ARMED = ADEN | ADATE
+AVCC = 0x40
+CODES = {AVCC | 3: 0x2A5, AVCC | 4: 0x3FF}
+
+#: Table 23-6.
+COMPARATOR, INT0, COMPARE_0A, OVERFLOW_0 = 1, 2, 3, 4
+COMPARE_1B, OVERFLOW_1, CAPTURE_1 = 5, 6, 7
+
+SPIN, SLEEP, RETI, OUT_TIFR1_R16 = 0xCFFF, 0x9588, 0x9518, 0xBB06
+SMCR, SREG = 0x53, 0x5F
+HOME = 0x100
+
+#: ADPS at 0 divides by two, so an ADC clock is two steps.
+FIRST, NORMAL, TRIGGERED = 50, 26, 27
+
+
+@pytest.fixture
+def adc(cpu):
+    """An ADC and no timer, spinning on one word."""
+    cpu.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
+    cpu.hold_adc(CODES)
+    return spinning(cpu)
+
+
+@pytest.fixture
+def uno(cpu):
+    """The board, with timer 1 still and the ADC past its first conversion."""
+    board.install(cpu)
+    cpu.hold_adc(CODES)
+    spinning(cpu)
+    cpu.write_data(ADCSRA, ADEN | ADSC)
+    run(cpu, FIRST)
+    cpu.write_data(ADCSRA, ADEN | ADIF)
+    return cpu
+
+
+def spinning(cpu):
+    cpu.write_program(HOME, SPIN)
+    cpu.pc = HOME
+    cpu.write_data(ADMUX, AVCC | 3)
+    return cpu
+
+
+def run(cpu, steps: int) -> None:
+    for _ in range(steps):
+        cpu.step()
+
+
+def converting(cpu) -> bool:
+    return bool(cpu.read_data(ADCSRA) & ADSC)
+
+
+def result(cpu) -> int:
+    return cpu.read_data(board.ADCL) | cpu.read_data(board.ADCL + 1) << 8
+
+
+def ends(cpu, steps: int) -> list[int]:
+    """The steps on which ADIF went up, clearing it each time."""
+    seen = []
+    for step in range(1, steps + 1):
+        cpu.step()
+        control = cpu.read_data(ADCSRA)
+        if control & ADIF:
+            seen.append(step)
+            cpu.write_data(ADCSRA, control)
+    return seen
+
+
+def overflow_in(cpu, clocks: int) -> None:
+    """Timer 1 in normal mode, TOV1 going up on the `clocks`th step from here."""
+    cpu.write_data(board.TCCR1A, 0)
+    cpu.write_data(board.TCCR1B, 0)
+    # The clock a write to the count lands on is lost to it.
+    count = 0x10000 - (clocks - 1)
+    cpu.write_data(board.TCNT1 + 1, count >> 8 & 0xFF)
+    cpu.write_data(board.TCNT1, count & 0xFF)
+    cpu.write_data(board.TCCR1B, 1)
+
+
+# --- free running -----------------------------------------------------------
+
+
+def test_one_start_converts_every_13_adc_clocks_for_ever(adc):
+    adc.write_data(ADCSRA, ARMED | ADSC)
+    assert ends(adc, FIRST + 4 * NORMAL) == [FIRST + n * NORMAL for n in range(5)]
+    assert converting(adc), "and ADSC stays high"
+
+
+def test_free_running_goes_on_whether_or_not_adif_is_cleared(adc):
+    """Section 23.3. ADIF is left up, and each result is the next channel's."""
+    adc.write_data(ADCSRA, ARMED | ADSC)
+    run(adc, FIRST)
+    adc.write_data(ADMUX, AVCC | 4)
+    run(adc, NORMAL)
+    assert result(adc) == 0x2A5, "the one running when ADMUX changed"
+    run(adc, NORMAL - 1)
+    assert result(adc) == 0x2A5
+    run(adc, 1)
+    assert result(adc) == 0x3FF
+    assert adc.read_data(ADCSRA) == ARMED | ADSC | ADIF
+
+
+def test_free_running_needs_a_first_start(adc):
+    adc.write_data(ADCSRA, ARMED)
+    assert ends(adc, 200) == []
+    assert not converting(adc)
+
+
+def test_clearing_adate_lets_the_last_conversion_finish(adc):
+    adc.write_data(ADCSRA, ARMED | ADSC)
+    run(adc, FIRST + 5)
+    adc.write_data(ADCSRA, ADEN | ADIF)
+    assert ends(adc, 200) == [NORMAL - 5]
+    assert not converting(adc)
+
+
+def test_clearing_aden_stops_it_at_once(adc):
+    adc.write_data(ADCSRA, ARMED | ADSC)
+    run(adc, FIRST + 5)
+    adc.write_data(ADCSRA, ADATE | ADIF)
+    assert ends(adc, 200) == []
+    assert adc.read_data(ADCSRA) == ADATE
+
+
+def test_a_start_that_nobody_can_answer_stops_the_machine(adc):
+    """No store asked for it, so the step after it is what is refused."""
+    adc.write_data(ADCSRA, ARMED | ADSC)
+    run(adc, 5)
+    adc.write_data(ADMUX, AVCC | 5)
+    run(adc, FIRST - 5)
+    assert result(adc) == 0x2A5, "the one before it is not lost"
+    for _ in range(2):
+        before = adc.executed()
+        with pytest.raises(abi.MemoryFault, match="channel 5"):
+            adc.step()
+        assert (adc.pc, adc.executed()) == (HOME, before)
+    adc.write_data(ADMUX, AVCC | 4)
+    run(adc, NORMAL)
+    assert result(adc) == 0x3FF, "a selection with an answer ends the wait"
+    adc.write_data(ADMUX, AVCC | 5)
+    run(adc, NORMAL)
+    with pytest.raises(abi.MemoryFault, match="channel 5"):
+        adc.step()
+    adc.hold_adc({**CODES, AVCC | 5: 0x111})
+    run(adc, NORMAL)
+    assert result(adc) == 0x111, "and so does an answer for this one"
+
+
+def test_a_start_that_waits_is_forgotten_with_the_run_that_asked(adc):
+    def wait():
+        adc.write_data(ADMUX, AVCC | 3)
+        adc.write_data(ADCSRA, ARMED | ADSC)
+        adc.write_data(ADMUX, AVCC | 5)
+        run(adc, FIRST)
+
+    wait()
+    adc.write_data(ADCSRA, 0)
+    run(adc, 1)
+    wait()
+    adc.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
+    run(adc, 1)
+    adc.hold_adc(CODES)
+    wait()
+    adc.reset()
+    spinning(adc)
+    run(adc, 1)
+
+
+# --- the timers' flags ------------------------------------------------------
+
+
+def test_each_timer_flag_starts_one_conversion_when_it_rises(uno):
+    """Tables 23-1 and 23-6: 13.5 ADC clocks, whoever pulled the trigger."""
+    # ICR1 takes a store, and raises its flag, only in a mode it is the top of.
+    topped_by_icr1 = 3 << board.WGM12
+    for source, flag, mode in ((COMPARE_1B, board.OCF1B, 0),
+                               (OVERFLOW_1, board.TOV1, 0),
+                               (CAPTURE_1, board.ICF1, topped_by_icr1)):
+        uno.write_data(board.TCCR1B, mode)
+        uno.write_data(ADCSRA, 0)
+        uno.write_data(ADCSRA, ADEN | ADSC)
+        run(uno, FIRST)
+        uno.write_data(ADCSRB, source)
+        uno.write_data(ADCSRA, ARMED | ADIF)
+        for register, value in ((board.OCR1B, 20), (board.ICR1, 30),
+                                (board.OCR1A, 0x8000),
+                                (board.TCNT1, 0xFFF0 if source == OVERFLOW_1 else 0)):
+            uno.write_data(register + 1, value >> 8)
+            uno.write_data(register, value & 0xFF)
+        uno.write_data(board.TIFR1, 0xFF)
+        uno.write_data(board.TCCR1B, mode | 1)
+        for _ in range(100):
+            assert not converting(uno)
+            uno.step()
+            if uno.read_data(board.TIFR1) & 1 << flag:
+                break
+        else:
+            raise AssertionError(f"source {source} never rose")
+        assert converting(uno), source
+        assert ends(uno, 200) == [TRIGGERED], (source, "and the flag stays up")
+
+
+def test_timer_0_overflow_starts_a_conversion(uno):
+    uno.write_data(ADCSRB, OVERFLOW_0)
+    uno.write_data(ADCSRA, ARMED)
+    period = 256 * 64
+    run(uno, -uno.executed() % period - 1)
+    assert not converting(uno)
+    run(uno, 1)
+    assert converting(uno)
+    assert ends(uno, 200) == [TRIGGERED]
+
+
+def test_a_flag_must_be_cleared_before_it_triggers_again(uno):
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    uno.write_data(ADCSRA, ARMED)
+    overflow_in(uno, 5)
+    run(uno, 5)
+    assert converting(uno)
+    assert ends(uno, 100) == [TRIGGERED]
+    overflow_in(uno, 5)
+    assert ends(uno, 100) == []
+    uno.write_data(board.TIFR1, 1 << board.TOV1)
+    overflow_in(uno, 5)
+    assert ends(uno, 100) == [5 + TRIGGERED]
+
+
+def test_an_edge_during_a_conversion_is_ignored(uno):
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    uno.write_data(ADCSRA, ARMED | ADSC)
+    overflow_in(uno, 5)
+    assert ends(uno, 100) == [NORMAL], "ADSC still starts one, of 13 clocks"
+    assert uno.read_data(board.TIFR1) & 1 << board.TOV1
+
+
+def test_an_edge_counts_only_while_adate_and_aden_are_set(uno):
+    """Figure 23-2 puts ADATE after the edge detector, so an edge it did not
+    pass is gone."""
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    for control in (ADEN, ADATE):
+        uno.write_data(ADCSRA, control)
+        uno.write_data(board.TIFR1, 0xFF)
+        overflow_in(uno, 5)
+        run(uno, 10)
+        assert uno.read_data(board.TIFR1) & 1 << board.TOV1
+        uno.write_data(ADCSRA, ARMED)
+        assert ends(uno, 100) == [], control
+
+
+def test_the_first_conversion_after_aden_takes_25_clocks_here_too(uno):
+    uno.write_data(ADCSRA, 0)
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    uno.write_data(ADCSRA, ARMED)
+    overflow_in(uno, 5)
+    assert ends(uno, 100) == [5 + FIRST]
+
+
+def test_moving_to_a_source_that_is_up_is_an_edge(uno):
+    """Section 23.9.4, and into free running it is not one."""
+    overflow_in(uno, 5)
+    run(uno, 10)
+    uno.write_data(ADCSRB, COMPARE_1B)
+    uno.write_data(board.TIFR1, 1 << board.OCF1B)
+    uno.write_data(ADCSRA, ARMED)
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    assert ends(uno, 100) == [TRIGGERED]
+
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    assert not converting(uno), "up already"
+
+    uno.write_data(board.TCCR1B, 0)
+    uno.write_data(board.TIFR1, 0xFF)
+    uno.write_data(ADCSRA, ADEN | ADSC)
+    run(uno, NORMAL)
+    uno.write_data(ADCSRA, ARMED)
+    assert uno.read_data(ADCSRA) & ADIF
+    uno.write_data(ADCSRB, 0)
+    run(uno, 5)
+    assert not converting(uno)
+
+
+def test_a_move_during_a_conversion_does_not_restart_it(uno):
+    overflow_in(uno, 5)
+    run(uno, 10)
+    uno.write_data(ADCSRB, COMPARE_1B)
+    uno.write_data(board.TIFR1, 1 << board.OCF1B)
+    uno.write_data(ADCSRA, ARMED | ADSC)
+    run(uno, 5)
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    assert ends(uno, 100) == [NORMAL - 5]
+
+
+def test_a_move_with_the_adc_off_starts_nothing(uno):
+    overflow_in(uno, 5)
+    run(uno, 10)
+    uno.write_data(ADCSRA, ADATE)
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    assert uno.read_data(ADCSRA) == ADATE
+
+
+def test_a_flag_cleared_on_the_clock_it_rises_still_triggers(uno):
+    """The store takes it down before that clock puts it back up."""
+    overflow_in(uno, 5)
+    run(uno, 10)
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    uno.write_data(ADCSRA, ARMED)
+    uno.write_program(HOME - 1, OUT_TIFR1_R16)
+    uno.write_data(16, 1 << board.TOV1)
+    overflow_in(uno, 5)
+    run(uno, 4)
+    assert not converting(uno)
+    uno.pc = HOME - 1
+    run(uno, 1)
+    assert uno.read_data(board.TIFR1) & 1 << board.TOV1
+    assert converting(uno)
+
+
+def test_a_move_whose_conversion_has_no_answer_is_refused(uno):
+    overflow_in(uno, 5)
+    run(uno, 10)
+    uno.write_data(ADCSRA, ARMED)
+    uno.write_data(ADMUX, AVCC | 5)
+    with pytest.raises(abi.MemoryFault, match="channel 5"):
+        uno.write_data(ADCSRB, OVERFLOW_1)
+    assert uno.read_data(ADCSRB) == 0
+
+
+# --- asleep -----------------------------------------------------------------
+
+
+def asleep_soon(cpu, control: int) -> None:
+    """`sleep`, then the spin, with every interrupt the ADC's."""
+    cpu.write_program(HOME - 1, SLEEP)
+    cpu.write_program(board.ADC_VECTOR, RETI)
+    cpu.pc = HOME - 1
+    cpu.write_data(SMCR, 1)
+    cpu.write_data(SREG, 0x80)
+    cpu.write_data(ADCSRA, control)
+
+
+def test_a_sleep_leaves_the_start_to_the_trigger(uno):
+    """Section 23.6 has a sleep start one in single conversion mode only."""
+    uno.write_data(ADCSRB, OVERFLOW_1)
+    asleep_soon(uno, ARMED | ADIE)
+    overflow_in(uno, 40)
+    for _ in range(39):
+        run(uno, 1)
+        assert not converting(uno)
+    run(uno, 1)
+    assert converting(uno)
+    run(uno, TRIGGERED)
+    assert uno.pc == HOME, "asleep until it ends"
+    run(uno, 1)
+    assert uno.pc == board.ADC_VECTOR
+
+
+def test_a_sleep_free_running_ends_with_each_conversion(adc):
+    asleep_soon(adc, ARMED | ADIE | ADSC)
+    run(adc, FIRST)
+    assert adc.pc == HOME
+    run(adc, 1)
+    assert adc.pc == board.ADC_VECTOR
+
+
+def test_a_sleep_no_trigger_can_end_is_refused(uno):
+    def refused(source, why):
+        uno.write_data(ADCSRA, ADEN)
+        uno.write_data(ADCSRB, source)
+        asleep_soon(uno, ARMED | ADIE)
+        with pytest.raises(abi.Unimplemented, match="0x9588"):
+            uno.step()
+        assert not converting(uno), why
+
+    refused(0, "free running that nobody started")
+    overflow_in(uno, 5)
+    refused(CAPTURE_1, "ICR1 is not the top")
+    uno.pc = HOME
+    run(uno, 10)
+    refused(OVERFLOW_1, "the flag is up, and nothing asleep clears it")
+    uno.write_data(board.TCCR1B, 0)
+    uno.write_data(board.TIFR1, 0xFF)
+    refused(OVERFLOW_1, "timer 1 is stopped")
+
+
+# --- what is refused --------------------------------------------------------
+
+
+def test_a_source_nothing_raises_is_refused_by_name(uno):
+    for source, name in ((COMPARATOR, "analog comparator"),
+                         (INT0, "external interrupt 0"),
+                         (COMPARE_0A, "timer 0's compare match A")):
+        uno.write_data(ADCSRA, 0)
+        uno.write_data(ADCSRB, source)
+        with pytest.raises(abi.MemoryFault, match=name):
+            uno.write_data(ADCSRA, ARMED)
+        assert uno.read_data(ADCSRA) == 0
+        uno.write_data(ADCSRB, 0)
+        uno.write_data(ADCSRA, ARMED)
+        with pytest.raises(abi.MemoryFault, match=name):
+            uno.write_data(ADCSRB, source)
+        assert uno.read_data(ADCSRB) == 0
+
+
+def test_a_timer_that_is_not_there_is_no_source(adc):
+    for source, name in ((OVERFLOW_0, "timer 0's overflow"),
+                         (COMPARE_1B, "timer 1's compare match B"),
+                         (OVERFLOW_1, "timer 1's overflow"),
+                         (CAPTURE_1, "timer 1's capture event")):
+        adc.write_data(ADCSRB, source)
+        with pytest.raises(abi.MemoryFault, match=name):
+            adc.write_data(ADCSRA, ARMED)
+
+
+def test_adcsrb_keeps_adts_and_acme_and_mapping_clears_it(adc):
+    adc.write_data(ADCSRB, 0xFF)
+    assert adc.read_data(ADCSRB) == 0x47
+    adc.map_adc(data=board.ADCL, control=ADCSRA, mux=ADMUX, vector=board.ADC_VECTOR)
+    assert adc.read_data(ADCSRB) == 0
+
+
+# --- a sketch ---------------------------------------------------------------
+
+
+def test_a_compiled_sketch_has_its_interrupt_run_every_13_adc_clocks():
+    image, _ = compile_sketch(SKETCHES / "arduino" / "free_running.cpp", SERIAL_SOURCES)
+    with api.load_firmware(BOARD, image, base=0) as session:
+        cpu = session.cpu
+        board.hold_volts(cpu, {board.HEADER["A0"]: 2.5})
+        entries = []
+        while len(entries) < 101:
+            assert cpu.executed() < 400_000, f"{len(entries)} interrupts"
+            session.step()
+            if cpu.pc == board.ADC_VECTOR:
+                entries.append(cpu.executed())
+        period = 13 * 128
+        # Timer 0's handler and the instruction under way hold an entry back a
+        # little. Nothing makes one early, and the delays do not add up.
+        for count, at in enumerate(entries):
+            assert abs(at - entries[0] - count * period) < 100, count
+        assert board.uart0_output(cpu) == b"512\r\n"
+        assert cpu.read_data(board.PORTB) & 1 << 5, "pin 13"
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 55250ffd..c2468559 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -129,11 +129,11 @@ itself drives it high, where the part would read near 1023.
 
 Timer 0's compare-match interrupts, the PWM waveform (`pin_duties` reads timer
 0's duty from its registers, and nothing here toggles a pin), USART reception,
-the ADC's auto trigger, SPI (OH-443), pin interrupts (OH-446) and the watchdog
-(OH-439). Same growth rule the other two boards keep: a peripheral is added
-when a real image needs it and not before -- timer 0 is here because a real
-image spun forever without it, and USART0's transmitter is here because a real
-image printed into a register nothing read.
+the ADC's auto trigger from a flag nothing here raises, SPI (OH-443), pin
+interrupts (OH-446) and the watchdog (OH-439). Same growth rule the other two
+boards keep: a peripheral is added when a real image needs it and not before
+-- timer 0 is here because a real image spun forever without it, and USART0's
+transmitter is here because a real image printed into a register nothing read.
 
 Reception is absent on purpose rather than by omission: nothing is wired to
 the other end, so `Serial.available()` answering false forever is the truth
@@ -502,9 +502,11 @@ EE_READY_VECTOR = 22 * VECTOR_WORDS
 #:     #define ADCSRA _SFR_MEM8(0x7A)
 #:     #define ADMUX  _SFR_MEM8(0x7C)
 #:
-#: ADCH is 0x79, the byte after ADCL. All `_SFR_MEM8`, so no +0x20.
+#: ADCH is 0x79, the byte after ADCL, and ADCSRB is 0x7B, the byte after
+#: ADCSRA (`iom328p.h:489`). All `_SFR_MEM8`, so no +0x20.
 ADCL = 0x78
 ADCSRA = 0x7A
+ADCSRB = 0x7B
 ADMUX = 0x7C
 
 #: `#define ADC_vect _VECTOR(21)` at `iom328p.h:863`, so word 42.
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-440 is done, OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again after the sweep. OH-440, OH-438, OH-446, OH-449 and OH-451 are on master, so the patch below is being moved onto them. OH-452 is in progress and holds core/avr/cpu.h, core/avr/cpu.cc, core/avr/abi.h, core/avr/abi.py and webui/boards/atmega328p.py; this ticket claims those once it is done, and until then only exec.cc and the ADC tests.
