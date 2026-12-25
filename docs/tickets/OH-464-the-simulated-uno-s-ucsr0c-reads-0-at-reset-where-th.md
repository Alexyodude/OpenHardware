---
id: OH-464
title: The simulated Uno's UCSR0C reads 0 at reset where the part reads 0x06
status: in-progress
priority: P2
owner: worker/oh-464
created: '2026-12-24'
touches:
- core/avr/cpu.cc
- core/avr/cpu.h
- core/avr/abi.h
- core/avr/abi.py
- tests/avr/test_usart.py
- tests/avr/test_watchdog.py
---

Found by the review of OH-439. The ATmega328P starts UCSR0C (data 0xC2) at 0x06, eight data bits (datasheet 7810D, 19.10.4). The simulated Uno reads it as 0 after `board.install`, measured 2026-12-24, which is five data bits. Serial.begin writes the whole register, so an Arduino sketch does not notice. A bare program that relies on the documented default, or that changes one bit with a read and a write back, reads and stores a frame format the part would not have. The model does not use the frame format to send, so nothing printed is lost. Done when UCSR0C reads 0x06 on a new machine and after a reset, a watchdog restart included, in a test that fails without the fix. Files it needs: core/avr/cpu.cc, core/avr/cpu.h and the USART's mapping in core/avr/{abi.h,abi.cc,abi.py}, or webui/boards/atmega328p.py alone if the board can state it, and tests/avr/test_usart.py. Other open tickets hold the core and the board file, and Cpu::restart, where a reset puts each register back, comes with OH-439, so it starts after that lands.

**Note 2026-12-24:** Skipped by batch-oh-463 on 2026-12-24, nothing changed. Every file the fix needs is held by an open ticket: OH-448 has core/avr/cpu.cc, cpu.h, abi.h, abi.py and tests/avr/test_usart.py; OH-440 has core/avr/abi.cc and webui/boards/atmega328p.py. Take it once both are done, and after OH-439, which brings Cpu::restart.

## Milestones

- [x] On a core whose USART is mapped, UCSR0C reads 0x06 on a new machine and after `reset`, and a program's own write to it is kept until then: tests in tests/avr/test_usart.py pass, and fail on the core as it was.
- [x] After a watchdog restart UCSR0C reads 0x06 again, whatever the program had written: a test in tests/avr/test_watchdog.py passes, and fails on OH-439's core as it was.
- [x] A USART whose UCSRnC falls outside the data space is refused, and configuring a machine again with a smaller space writes nothing outside it: a test in tests/avr/test_usart.py passes.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master with OH-439's change in it.

**Note 2026-12-24:** Taken. OH-448 and OH-440 still hold every file the fix needs, and OH-439, which brings `Cpu::restart`, is on the local branch oh-439 (f23da159) and not on master. The fix is built and tested on top of that commit in a scratch clone in the meantime, and claims nothing. tools/tickets.py has no milestone command, so the list above is written by hand.

**Note 2026-12-24:** Decided. The core takes UCSRnC to be two above UCSRnA, as on the ATmega328P, 32U4 and 2560, and gives it 0x06 in `map_usart` and in `Cpu::restart`, as the TWI does with its registers. The other way, an address of its own in `avr_map_usart`, changes the C ABI and its version, which each waiting AVR ticket changes too. avr-libc's headers put UCSRnC two below on the ATtiny441, 841 and 1634: a board with one of those needs the address stated first. A board that only writes 0x06 at install loses it at a reset.

**Note 2026-12-24:** Milestones 1 to 3 ticked from the commit below. tests/avr has 291 passed with it. With OH-439's core and the new tests, three tests fail: the reset, the refusal and the watchdog restart. The configure test keeps the same size, for the reason OH-448's own test gives, and checks that UCSR0C reads 0 after it, so the dropped USART wrote nothing. The whole suite passes in five parts; after that only comments changed, and tests/avr and tests/rules were run again. The layering, board contract and part schema checkers skip, because this machine has no PICSimLab source, and the claim check fails there only because the files are held. An opus architect approved it; its three findings, all wording, are fixed.

**Note 2026-12-24, what this waits for:** OH-440, which holds core/avr/{cpu.cc,cpu.h,abi.h,abi.py}, and then OH-439, which brings `Cpu::restart` and tests/avr/test_watchdog.py. OH-448 is done. The fix is commit 43b0add4 on the local branch oh-464-owner, whose parent 9db8132c is OH-439's f23da159 joined onto master with OH-448 in it. When OH-439 is done: claim core/avr/cpu.cc, core/avr/cpu.h, core/avr/abi.h, core/avr/abi.py, tests/avr/test_usart.py and tests/avr/test_watchdog.py, cherry-pick that commit or apply the patch below with `git apply --3way`, build the cores, run everything, tick milestone 4 and land it. The ABI version does not move.

```diff
diff --git a/core/avr/abi.h b/core/avr/abi.h
index 8f9816b7..4af2aef5 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -86,7 +86,9 @@ AVR_API int avr_map_compare_timer(
 /// `data`, `status` and `control` are DATA addresses. `ready_mask` is the bits
 /// of `status` that always read set -- UDRE0 and TXC0, which is what makes
 /// Arduino's fast path fire and its `flush()` return. Returns 0 and maps
-/// nothing if any address is out of range or `enable_bit` is not 0-7.
+/// nothing if any address is out of range or `enable_bit` is not 0-7. UCSRnC is
+/// taken to be at `status` + 2, where the ATmega328P has it, and resets to
+/// eight data bits.
 AVR_API int avr_map_usart(AvrCpu* cpu, uint16_t data, uint16_t status,
                           uint16_t control, uint8_t enable_bit,
                           uint8_t ready_mask);
diff --git a/core/avr/abi.py b/core/avr/abi.py
index b35c185f..1010d69c 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -385,6 +385,7 @@ class Cpu:
 
         Keyword-only for the reason `map_timer` is: three data addresses in a
         row are three chances to swap two, and every one would be plausible.
+        UCSRnC is taken to be at `status` + 2 and has to fit as well.
         """
         # Checked here as well as in C, for the reason `map_port` gives.
         inside = (all(0 <= address < self.data_bytes
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index c484ecf0..a866d412 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -65,6 +65,11 @@ constexpr uint8_t kEepm = 3u << kEepmShift;
 /// EEPE works in the four instructions after the one that set EEMPE.
 constexpr uint64_t kEempeSteps = 4;
 
+/// UCSRnC, counted from UCSRnA, and its initial value: UCSZn1 and UCSZn0 set,
+/// which is eight data bits (datasheet 7810D, 19.10.4).
+constexpr uint32_t kUsartFormat = 2;
+constexpr uint8_t kEightDataBits = 0x06;
+
 }  // namespace
 
 Cpu::Cpu() { reset(); }
@@ -115,6 +120,9 @@ void Cpu::restart() {
     if (has_twi_) {
         reset_twi();
     }
+    if (has_usart_) {
+        reset_usart();
+    }
 }
 
 void Cpu::configure(uint32_t program_words, uint32_t data_bytes) {
@@ -865,16 +873,19 @@ bool Cpu::map_usart(const Usart& usart) {
     // makes: `write_data` indexes `data_[usart_.control]` without a bounds
     // check and is on the path of every store a program makes.
     const uint32_t size = static_cast<uint32_t>(data_.size());
-    if (usart.data >= size || usart.status >= size || usart.control >= size ||
-        usart.enable_bit > 7) {
+    if (usart.data >= size || usart.control >= size || usart.enable_bit > 7 ||
+        usart.status + kUsartFormat >= size) {
         return false;
     }
     usart_ = usart;
     has_usart_ = true;
     usart_output_.clear();
+    reset_usart();
     return true;
 }
 
+void Cpu::reset_usart() { data_[usart_.status + kUsartFormat] = kEightDataBits; }
+
 // --- the two-wire interface --------------------------------------------------
 
 namespace {
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index 4190aca7..c6ddb3ec 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -294,9 +294,12 @@ constexpr uint8_t kCaptureBit = 5;    //< ICF1, ICIE1
 /// `Serial.available()` answers false forever -- which is the truth, because
 /// nothing is wired to the other end. The three USART interrupts are likewise
 /// absent, and the fast path above is the reason none is needed.
+///
+/// The frame format. UCSR0C is stored, and comes up at 0x06, eight data bits,
+/// but a byte is sent whole whatever it says.
 struct Usart {
     uint16_t data = 0;        //< UDR0: a write is a byte of output
-    uint16_t status = 0;      //< UCSR0A
+    uint16_t status = 0;      //< UCSR0A, with UCSR0C two above it
     uint16_t control = 0;     //< UCSR0B, holding the transmit enable
     uint8_t enable_bit = 0;   //< TXEN0 in `control`
     uint8_t ready_mask = 0;   //< bits of `status` that always read set
@@ -696,6 +699,7 @@ private:
     bool write_watchdog(uint8_t value);
     void clock_watchdog();
     void reset_twi();
+    void reset_usart();
     bool write_twi_control(uint8_t value);
     bool eeprom_busy() const { return executed_ < eeprom_busy_until_; }
     bool eeprom_armed() const { return executed_ < eeprom_armed_until_; }
diff --git a/tests/avr/test_usart.py b/tests/avr/test_usart.py
index 4e54d4fb..9882d006 100644
--- a/tests/avr/test_usart.py
+++ b/tests/avr/test_usart.py
@@ -88,6 +88,19 @@ def test_the_status_register_still_remembers_what_was_written(uno):
     assert got & UDRE0, "the ready bits were lost"
 
 
+# --- the frame format -------------------------------------------------------
+
+
+def test_the_frame_format_comes_up_as_eight_data_bits(uno):
+    """0x06, datasheet 7810D, 19.10.4. A program that sets one bit with a read
+    and a write back stores what it read."""
+    assert uno.read_data(board.UCSR0C) == 0x06
+    uno.write_data(board.UCSR0C, 0x2E)
+    assert uno.read_data(board.UCSR0C) == 0x2E, "a program's own write is kept"
+    uno.reset()
+    assert uno.read_data(board.UCSR0C) == 0x06
+
+
 # --- transmitting -----------------------------------------------------------
 
 
@@ -213,6 +226,8 @@ def test_a_mapping_that_does_not_fit_is_refused_and_the_old_one_stays(uno):
     bad += [("enable_bit", value) for value in
             (8, board.TXEN0 - 0x100, board.TXEN0 + 0x100)]
     bad += [("ready_mask", value) for value in (-1, board.USART_READY + 0x100)]
+    # A reset writes UCSR0C, two above it.
+    bad += [("status", uno.data_bytes - 2)]
     for name, value in bad:
         with pytest.raises(abi.AbiError, match="cannot map a usart"):
             uno.map_usart(**good | {name: value})
@@ -227,6 +242,7 @@ def test_configure_drops_the_usart(uno):
     outside it. The same size here, for the reason test_timer.py gives."""
     uno.configure(program_words=uno.program_words, data_bytes=uno.data_bytes)
     assert uno.read_data(board.UCSR0A) == 0
+    assert uno.read_data(board.UCSR0C) == 0
     enable(uno)
     uno.write_data(board.UDR0, 0x41)
     assert uno.usart_output() == b""
diff --git a/tests/avr/test_watchdog.py b/tests/avr/test_watchdog.py
index c39b7137..badd6679 100644
--- a/tests/avr/test_watchdog.py
+++ b/tests/avr/test_watchdog.py
@@ -209,6 +209,7 @@ def test_a_bite_keeps_memory_and_output_and_resets_the_registers(cpu):
     cpu.pc = 0x100
     cpu.write_data(board.UCSR0B, 1 << board.TXEN0)
     cpu.write_data(board.UDR0, ord("x"))
+    cpu.write_data(board.UCSR0C, 0x2E)
     cpu.write_data(0x0100, 0xA5)
     cpu.write_data(0x08F0, 0x5A)
     cpu.write_data(board.DDRB, 0xFF)
@@ -227,6 +228,7 @@ def test_a_bite_keeps_memory_and_output_and_resets_the_registers(cpu):
     assert cpu.read_data(board.PIND) & 0x04, "the wire outside is still high"
     for name in ("DDRB", "TIMSK0", "UCSR0B", "TCNT0"):
         assert cpu.read_data(getattr(board, name)) == 0, name
+    assert cpu.read_data(board.UCSR0C) == 0x06
     assert cpu.read_data(SREG) == 0
     assert cpu.sp == cpu.data_bytes - 1
 
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-448 is done, OH-440 is done, OH-439 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-452 now holds core/avr/{cpu.cc,cpu.h,abi.h,abi.py} and tests/avr/test_watchdog.py, so the waiting patch is moved onto today's core in a scratch clone first and claims nothing yet.

**Note 2026-12-25:** The patch is fitted onto OH-452's restart in a scratch clone, on local branch oh-464-on-452 (6d4df42c). Three conflicts, in cpu.cc and abi.py, each keeping both sides; reset_usart() runs in Cpu::restart after the TWI's, before the ports. The three new tests fail on OH-452's core without it, and tests/avr passes with it (422). A sonnet architect approved it on today's core. The ABI version does not move. The order for the core files is agreed with the workers on them: OH-452, OH-464, OH-458, OH-456, then OH-470 and OH-469.

**Note 2026-12-25:** The reviewer named one gap: no test reads UCSR0C after a restart with Optiboot's option on, or out of a sleep. A probe on the fitted core did both on the Uno's own mapping: 0x2E written, 0x06 read after the bite, awake and in power-down. Both paths go through the one Cpu::restart that the watchdog test covers.

**Note 2026-12-25:** The fix is rebased onto master at 9906ab4e, which has OH-439 and OH-452 in it. The whole suite passes there, run in seven parts beside each other, and so do the checkers, except check_layering, check_board_contract and check_part_schemas, which say SKIPPED for want of PICSimLab source. On OH-452's core without the fix the three new tests fail and the other 45 in those two files pass. A review found nothing to change. A probe on the Uno's own mapping, awake and in power-down, reads UCSR0C back as 0x06 after a watchdog restart when the program had written 0x2E.
