---
id: OH-458
title: The simulated Uno's ADC does not see a pull-up or a pad the sketch drives
status: in-progress
priority: P2
owner: worker/oh-458
created: '2026-12-24'
touches:
- tests/avr/test_pad_level.py
- tests/avr/arduino/pad.cpp
- core/avr/abi.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- tests/avr/test_ports.py
- tests/avr/test_watchdog.py
- tests/avr/test_power_down.py
- webui/boards/atmega328p.py
---

Found in OH-440. On the ATmega328P the ADC and the port look at one pad, so analogRead(A0) after pinMode(A0, INPUT_PULLUP) reads near 1023 with nothing wired, and so does a pad the sketch itself drives high. Here webui/boards/atmega328p.py keeps drive_gpio (levels) and hold_volts (voltages) as separate statements, and the ADC converts what hold_volts said and 0 for a pad it left out, whatever PORTC and DDRC hold. Its docstring says so. A sketch that reads a button or a resistor ladder on an analog pin through the pull-up gets 0. The other way round too: a pad held at 5 V with hold_volts still reads low through digitalRead. Needs: one answer for a pad from both sides, and a stated rule for a voltage between the logic thresholds. Decide where it lives: the core knows the direction and output registers, and only the board knows volts. Done when a compiled sketch's analogRead(A0) with the pull-up on and nothing held reads 1023, and digitalRead(A0) with 5 V held reads high. Files it needs: core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master. It also asks for a choice not yet made (where the one answer for a pad lives, and the rule between the logic thresholds).

## Milestones

- [x] On the bare core, PINx and the ADC give one answer for a pad that is an output, pulled up, held at a level, held at a voltage, or open; the test fails without the change
- [x] A voltage between the input levels has a written rule, and a test holds both sides to it
- [x] The new core calls refuse what they cannot mean: an unmapped port, an address 0x10000 off, a ninth pin
- [x] A compiled sketch's `analogRead(A0)` with the pull-up on and nothing held prints 1023, and its `digitalRead(A0)` with 5 V held prints 1
- [x] `tests/avr`, the full suite and `tools/checkall.py` show nothing new, and a reviewer who did not write it approves

**Note 2026-12-24:** The change is written and tested, and waits for OH-440,
whose ADC is not on master. It is the patch below, and the local branch
oh-458-pad-on-440, one commit on OH-440's own (3c7bdfbf).

**Note 2026-12-24:** Decided, and confirmed by an opus critic. The core resolves
the pad, because only it has DDRx and PORTx, and the board turns volts into codes
and levels, because only it has the volts. `Cpu::pin_levels` answers for PINx and
for the ADC. The first of these that applies decides:

1. DDRx set: the PORTx bit.
2. A voltage held with `hold_volts`: high from 3.0 V, low up to 1.5 V. Those are
   0.6 and 0.3 of VCC, from DS40002061B, Table 30-1, page 322. The ADC converts
   the voltage itself.
3. A level held with `drive_gpio`.
4. The pull-up.
5. Nothing: low, and 0.

**A voltage between the two input levels** converts to its own code, and reads
through PINx as an open pad does: its pull-up, or low. The datasheet promises
neither. This is what the page's bench already gives, since `readInputs` in
webui/static/circuit.js calls such a pad open.

**Note 2026-12-24:** What was run on the patch: the full suite and every checker
of `tools/checkall.py` that can run without a PICSimLab source checkout, with no
failure. A compiled sketch prints 1023 for `analogRead(A0)` with the pull-up on,
and 1 for `digitalRead(A0)` with 5 V held. Without the change every test of
tests/avr/test_pad_level.py fails but one,
`test_the_page_s_two_statements_agree_in_either_order`, which guards an order
that already worked.

**Note 2026-12-24:** An opus architect agent approved the change twice, first on
OH-440's older commit and then as carried onto the one with the EEPROM. Its small
wording points are in the patch.

**Note 2026-12-24:** For the tickets behind this one. OH-446's pin interrupts
have to look for an edge in `hold_port` as well as in `drive_port`, since a held
voltage now moves PINx. A resistor ladder that leans on the pull-up is still
wrong on the page: the bench solves the circuit without the pull-up in it, so it
posts the voltage the resistors alone give. That is OH-471.

**Note 2026-12-24:** Landing came back once. The claim check refused OH-471's
new file while OH-458 was the ticket named, because a ticket's own file belongs
to that ticket. OH-471 now lands first, in a push of its own, checked under its
own id.

## To land it

1. When OH-440 is done and no open ticket claims the files the patch names,
   `start` this ticket and claim them all in one `set --touch`.
2. Take the patch out of this file and `git apply --3way` it from the repository
   root.
3. Take the next free ABI version, in core/avr/abi.h, core/avr/abi.py and both
   assertions of tests/avr/test_ports.py. The patch says 11. If another change
   has taken 11 by then, git merges the two bumps without a conflict, so look.
4. Run `python tools/build_core.py`, then the suite with avr-g++ and the Arduino
   core on the path so that the compiled sketch does not skip, then
   `python tools/checkall.py`.

## The patch

```diff
diff --git a/core/avr/abi.cc b/core/avr/abi.cc
index 66ad8202..d28c50f6 100644
--- a/core/avr/abi.cc
+++ b/core/avr/abi.cc
@@ -196,6 +196,11 @@ int avr_map_eeprom(AvrCpu* cpu, uint16_t control, uint16_t data,
     return as_handle(cpu)->cpu.map_eeprom(eeprom, bytes) ? 1 : 0;
 }
 
+int avr_hold_port(AvrCpu* cpu, uint16_t pin, uint8_t held, uint8_t high,
+                  uint8_t low) {
+    return as_handle(cpu)->cpu.hold_port(pin, held, high, low) ? 1 : 0;
+}
+
 int avr_map_adc(AvrCpu* cpu, uint16_t data, uint16_t control, uint16_t mux,
                 uint32_t vector) {
     avr::Adc adc;
@@ -210,6 +215,10 @@ int avr_hold_adc(AvrCpu* cpu, const uint16_t* codes) {
     return as_handle(cpu)->cpu.hold_adc(codes) ? 1 : 0;
 }
 
+int avr_map_adc_pad(AvrCpu* cpu, uint8_t channel, uint16_t pin, uint8_t bit) {
+    return as_handle(cpu)->cpu.map_adc_pad(channel, pin, bit) ? 1 : 0;
+}
+
 int avr_interrupt_inhibited(const AvrCpu* cpu) {
     return as_handle(cpu)->cpu.interrupt_inhibited() ? 1 : 0;
 }
diff --git a/core/avr/abi.h b/core/avr/abi.h
index e0a884d5..80adf429 100644
--- a/core/avr/abi.h
+++ b/core/avr/abi.h
@@ -23,7 +23,7 @@ extern "C" {
 #endif
 
 /// Bumped whenever this header's shape changes.
-#define AVR_ABI_VERSION 10
+#define AVR_ABI_VERSION 11
 
 typedef struct AvrCpu AvrCpu;
 
@@ -122,6 +122,14 @@ AVR_API int avr_map_port(AvrCpu* cpu, uint16_t pin, uint16_t direction,
 AVR_API int avr_drive_port(AvrCpu* cpu, uint16_t pin, uint8_t driven,
                            uint8_t levels);
 
+/// Say which pins of a port are held at a voltage, and which of those read
+/// `high` and which `low`; one in neither is between the input levels, and
+/// reads as an open pin does. Separate from `avr_drive_port`, and it wins where
+/// both name a pin. Survives `avr_reset`. Returns 0, changing nothing, if `pin`
+/// is not a mapped port's, a pin is in both, or one is not in `held`.
+AVR_API int avr_hold_port(AvrCpu* cpu, uint16_t pin, uint8_t held, uint8_t high,
+                          uint8_t low);
+
 /// Give the machine `bytes` of EEPROM, every cell 0xFF. Call AFTER
 /// `avr_configure`, which drops it. The cells survive `avr_reset`.
 ///
@@ -147,10 +155,19 @@ AVR_API int avr_map_adc(AvrCpu* cpu, uint16_t data, uint16_t control,
 /// Say what the ADC converts each selection to: 256 entries indexed by ADMUX
 /// with ADLAR and its reserved bit clear, each a ten-bit code or 0xFFFF for a
 /// selection with no answer. Starting a conversion on one of those is a refused
-/// access. Survives `avr_reset`. Returns 0, changing nothing, if no ADC is
-/// mapped or a code is neither.
+/// access. A channel given a pad by `avr_map_adc_pad` uses its code only as that
+/// says. Survives `avr_reset`. Returns 0, changing nothing, if no ADC is mapped
+/// or a code is neither.
 AVR_API int avr_hold_adc(AvrCpu* cpu, const uint16_t* codes);
 
+/// Say that ADC `channel`, 0 to 15, converts bit `bit` of the port mapped by
+/// `pin`. From then on it converts its `avr_hold_adc` code only while
+/// `avr_hold_port` holds that pin and the program does not drive it, and
+/// otherwise the level the pin reads. Call AFTER `avr_map_adc`, which drops
+/// every one. Returns 0 if there is no such ADC, channel, port or bit.
+AVR_API int avr_map_adc_pad(AvrCpu* cpu, uint8_t channel, uint16_t pin,
+                            uint8_t bit);
+
 /// 1 while an interrupt cannot be taken on the next step because `sei` or
 /// `reti` just ran. A property of the machine and not an implementation
 /// detail: it is the difference between the next step being an instruction
diff --git a/core/avr/abi.py b/core/avr/abi.py
index 862ae814..68c92438 100644
--- a/core/avr/abi.py
+++ b/core/avr/abi.py
@@ -36,7 +36,7 @@ except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
     from tools.build_core import BuildError, ensure_built, library_path
 
 #: Must match AVR_ABI_VERSION in abi.h.
-ABI_VERSION = 10
+ABI_VERSION = 11
 
 #: Must match avr::StepResult.
 OK = 0
@@ -163,6 +163,11 @@ _SIGNATURES = {
          ctypes.c_uint32],
         ctypes.c_int,
     ),
+    "avr_hold_port": (
+        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint8, ctypes.c_uint8,
+         ctypes.c_uint8],
+        ctypes.c_int,
+    ),
     "avr_map_adc": (
         [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
          ctypes.c_uint32],
@@ -171,6 +176,10 @@ _SIGNATURES = {
     "avr_hold_adc": (
         [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint16)], ctypes.c_int
     ),
+    "avr_map_adc_pad": (
+        [ctypes.c_void_p, ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint8],
+        ctypes.c_int,
+    ),
     "avr_interrupt_inhibited": ([ctypes.c_void_p], ctypes.c_int),
     "avr_program_words": ([ctypes.c_void_p], ctypes.c_uint32),
     "avr_data_bytes": ([ctypes.c_void_p], ctypes.c_uint32),
@@ -528,6 +537,25 @@ class Cpu:
                 f"up to 65536"
             )
 
+    def hold_port(self, pin: int, *, held: int, high: int, low: int) -> None:
+        """Say the pins set in `held` are at a voltage, reading as given.
+
+        A held pin in neither `high` nor `low` is between the input levels, and
+        reads as an open pin does. `hold_adc` has what each converts to. A whole
+        statement that survives `reset`, apart from `drive_port`'s: a pin named
+        by both is at its voltage.
+        """
+        if not 0 <= held <= 0xFF or high & low or (high | low) & ~held:
+            raise AbiError(
+                f"a port is eight pins, and one held at a voltage reads high, "
+                f"low or neither: held=0x{held:x}, high=0x{high:x}, "
+                f"low=0x{low:x}"
+            )
+        # The bounds check is `map_port`'s, for the same reason.
+        if not 0 <= pin < self.data_bytes or not self._lib.avr_hold_port(
+                self._handle, pin, held, high, low):
+            raise AbiError(f"no port is mapped with pin=0x{pin:04x}")
+
     def map_adc(self, *, data: int, control: int, mux: int, vector: int) -> None:
         """Give the machine an ADC. Call after `configure`, which drops it.
 
@@ -554,7 +582,8 @@ class Cpu:
 
         Keyed by the REFS and MUX bits of ADMUX. Each call says everything: a
         selection left out has no answer, and starting a conversion on it raises
-        `MemoryFault` with the reason. It survives `reset`.
+        `MemoryFault` with the reason. It survives `reset`. A channel
+        `map_adc_pad` gave a pad uses its code only as that says.
         """
         table = (ctypes.c_uint16 * ADC_SELECTIONS)(
             *[ADC_NO_ANSWER] * ADC_SELECTIONS)
@@ -569,6 +598,24 @@ class Cpu:
         if not self._lib.avr_hold_adc(self._handle, table):
             raise AbiError("no ADC is mapped")
 
+    def map_adc_pad(self, channel: int, *, pin: int, bit: int) -> None:
+        """Say that `channel`, MUX3:0, converts this bit of the port at `pin`.
+
+        It then converts its `hold_adc` code only while `hold_port` holds the
+        pin and the program does not drive it, and otherwise the level the pin
+        reads. Call after `map_adc`, which drops every one.
+        """
+        # Checked here as well as in C, for the reason `map_port` gives.
+        inside = (0 <= channel <= 0x0F and 0 <= bit <= 7
+                  and 0 <= pin < self.data_bytes)
+        if not inside or not self._lib.avr_map_adc_pad(
+                self._handle, channel, pin, bit):
+            raise AbiError(
+                f"cannot give ADC channel {channel} bit {bit} of a port with "
+                f"pin=0x{pin:04x}: the ADC and the port must be mapped, the "
+                f"channel 0 to 15 and the bit 0 to 7"
+            )
+
     @property
     def timer_count(self) -> int:
         """What the counter register reads. 0 with no timer mapped.
diff --git a/core/avr/cpu.cc b/core/avr/cpu.cc
index 0b553aaa..98ed969f 100644
--- a/core/avr/cpu.cc
+++ b/core/avr/cpu.cc
@@ -179,12 +179,7 @@ bool Cpu::read_data(uint16_t address, uint8_t& out) const {
     }
     for (const Port& port : ports_) {
         if (address == port.pin) {
-            const uint8_t direction = data_[port.direction];
-            const uint8_t output = data_[port.output];
-            // What an input sees: the driven level, or its pull-up.
-            const uint8_t input = static_cast<uint8_t>(
-                (port.levels & port.driven) | (output & ~port.driven));
-            out = static_cast<uint8_t>((output & direction) | (input & ~direction));
+            out = pin_levels(port);
             return true;
         }
     }
@@ -785,6 +780,7 @@ bool Cpu::map_adc(const Adc& adc) {
     adc_ = adc;
     has_adc_ = true;
     adc_codes_.assign(kAdcSelections, kAdcNoAnswer);
+    adc_pads_.fill({});
     adc_warm_ = false;
     adc_result_ = 0;
     data_[adc.control] = 0;
@@ -802,6 +798,14 @@ bool Cpu::hold_adc(const uint16_t* codes) {
     return true;
 }
 
+bool Cpu::map_adc_pad(uint8_t channel, uint16_t pin, uint8_t bit) {
+    if (!has_adc_ || channel >= kAdcChannels || bit > 7 || !find_port(pin)) {
+        return false;
+    }
+    adc_pads_[channel] = {pin, static_cast<uint8_t>(1u << bit)};
+    return true;
+}
+
 void Cpu::refuse_adc(const std::string& why) const {
     note_fault(adc_.control, false);
     refusal_ = why;
@@ -835,13 +839,21 @@ bool Cpu::write_adc_control(uint8_t value) {
 /// conversion starts" (section 23.5).
 bool Cpu::start_conversion(uint8_t control) {
     const uint8_t mux = data_[adc_.mux];
-    const uint16_t code = adc_codes_[mux & kAdcSelection];
+    uint16_t code = adc_codes_[mux & kAdcSelection];
     if (code == kAdcNoAnswer) {
         refuse_adc("the ADC has no answer for channel " + std::to_string(mux & 0x0F) +
                    " with REFS1:0 at " + std::to_string(mux >> 6) +
                    ", because the board states no voltage for one of them");
         return false;
     }
+    const AdcPad& pad = adc_pads_[mux & 0x0F];
+    if (pad.mask != 0) {
+        const Port& port = *find_port(pad.pin);
+        if (pad.mask & (data_[port.direction] | ~port.held)) {
+            // No outside voltage decides this pad, so it is at VCC or ground.
+            code = pin_levels(port) & pad.mask ? kAdcMaxCode : 0;
+        }
+    }
     adc_sample_ = code;
     // Table 23-5, page 219: a division factor of 2 for ADPS at 0 and at 1, and
     // two to the power of ADPS after that.
@@ -982,25 +994,53 @@ bool Cpu::map_port(uint16_t pin, uint16_t direction, uint16_t output) {
     port.pin = pin;
     port.direction = direction;
     port.output = output;
-    for (Port& mapped : ports_) {
-        if (mapped.pin == pin) {
-            mapped = port;
-            return true;
-        }
+    if (Port* mapped = find_port(pin)) {
+        *mapped = port;
+    } else {
+        ports_.push_back(port);
     }
-    ports_.push_back(port);
     return true;
 }
 
-bool Cpu::drive_port(uint16_t pin, uint8_t driven, uint8_t levels) {
+Port* Cpu::find_port(uint16_t pin) {
     for (Port& port : ports_) {
         if (port.pin == pin) {
-            port.driven = driven;
-            port.levels = levels;
-            return true;
+            return &port;
         }
     }
-    return false;
+    return nullptr;
+}
+
+/// The byte PINx reads, by the rules `Port` lists.
+uint8_t Cpu::pin_levels(const Port& port) const {
+    const uint8_t direction = data_[port.direction];
+    const uint8_t output = data_[port.output];
+    const uint8_t driven = port.driven & ~port.held;
+    const uint8_t known = port.high | port.low | driven;
+    const uint8_t outside = port.high | (port.levels & driven);
+    const uint8_t input = static_cast<uint8_t>(outside | (output & ~known));
+    return static_cast<uint8_t>((output & direction) | (input & ~direction));
+}
+
+bool Cpu::drive_port(uint16_t pin, uint8_t driven, uint8_t levels) {
+    Port* port = find_port(pin);
+    if (!port) {
+        return false;
+    }
+    port->driven = driven;
+    port->levels = levels;
+    return true;
+}
+
+bool Cpu::hold_port(uint16_t pin, uint8_t held, uint8_t high, uint8_t low) {
+    Port* port = find_port(pin);
+    if (!port || (high & low) || ((high | low) & ~held)) {
+        return false;
+    }
+    port->held = held;
+    port->high = high;
+    port->low = low;
+    return true;
 }
 
 // --- the EEPROM --------------------------------------------------------------
diff --git a/core/avr/cpu.h b/core/avr/cpu.h
index c95a1639..f2278f87 100644
--- a/core/avr/cpu.h
+++ b/core/avr/cpu.h
@@ -42,6 +42,7 @@
 
 #include <stdint.h>
 
+#include <array>
 #include <string>
 #include <vector>
 
@@ -294,13 +295,27 @@ struct Usart {
 ///
 /// ## The level on the pin, not a byte of storage
 ///
-/// PINx is not a latch a program writes. It is what the pad is at: the port's
-/// own PORTx bit where DDRx makes it an output, and whatever is wired to the
-/// pin where it does not. An input with nothing wired to it reads high if its
-/// pull-up is on, which on this part is PORTx set while DDRx is clear.
+/// PINx is not a latch a program writes. It is what the pad is at, and the
+/// first of these that applies says so:
 ///
-/// **An input with neither reads low, and the silicon does not promise that.**
-/// A floating pin reads noise. Zero is this repository's answer because
+///     1. the port's own PORTx bit, where DDRx makes the pad an output
+///     2. a voltage held outside, `hold_port`
+///     3. a level held outside, `drive_port`
+///     4. the pull-up, which on this part is PORTx set while DDRx is clear
+///     5. nothing, which reads low
+///
+/// **The ADC asks the same question of the same pad** (OH-458), so a channel
+/// `map_adc_pad` gave a pad converts what PINx reads. Only rule 2 has more to
+/// say to it than high or low.
+///
+/// **A voltage between the input levels is not a level**, so for PINx rule 2
+/// is passed over with rule 3, and the pad reads as an open one does: its
+/// pull-up, or low. The part promises neither answer. This is the one the
+/// page's bench gives (`readInputs`, webui/static/circuit.js), which calls such
+/// a pad open.
+///
+/// **An open input with no pull-up reads low, and the silicon does not promise
+/// that.** A floating pin reads noise. Zero is this repository's answer because
 /// `rules/determinism.md` forbids the honest one, so a sketch that only works
 /// because a floating pin happened to read low works here too.
 ///
@@ -315,6 +330,8 @@ struct Usart {
 /// - The synchronizer, which makes a pin read one clock after it changed.
 /// - DIDR0 and DIDR1, which make the PINx bits of the analog pads they name
 ///   read zero.
+/// - Any resistance. A pull-up does not lift a voltage held through a weak
+///   source, and an output shorted to one reads its PORTx bit.
 /// - Which bits are bonded to a pin. PC7 does not exist on the part, and here
 ///   it reads its PORTC bit, or what a board drives it to.
 struct Port {
@@ -323,6 +340,9 @@ struct Port {
     uint16_t output = 0;      //< PORTx: the level driven, or the pull-up
     uint8_t driven = 0;       //< pins something outside is driving
     uint8_t levels = 0;       //< and what it drives them to
+    uint8_t held = 0;         //< pins something outside holds at a voltage
+    uint8_t high = 0;         //< of those, the ones that read high
+    uint8_t low = 0;          //< and low; one in neither is between the levels
 };
 
 /// The two-wire interface, as a master on a bus with nothing on it.
@@ -380,6 +400,12 @@ struct Twi {
 /// faults and `refusal` says which one. An invented number would read as a
 /// measurement.
 ///
+/// **A pad is one thing to the ADC and to its port**, so a channel with a pad
+/// uses that code only while a voltage is held on the pad and the sketch is not
+/// driving it. Otherwise it converts the level PINx reads. A high is VCC, which
+/// no reference can exceed, so it is full scale on every one of them and the
+/// core needs no volts to say it.
+///
 /// ## What is not modelled
 ///
 /// - The auto trigger, and with it free running: a write that sets ADATE is
@@ -429,6 +455,7 @@ constexpr uint32_t kAdcClocks = 13;
 constexpr uint32_t kAdcSelections = 256;
 constexpr uint16_t kAdcNoAnswer = 0xFFFF;
 constexpr uint16_t kAdcMaxCode = 0x3FF;
+constexpr uint8_t kAdcChannels = 16;       //< MUX3:0
 
 /// How a waveform mode moves the 16-bit count. Defined in cpu.cc.
 struct Waveform;
@@ -595,13 +622,23 @@ public:
     bool map_adc(const Adc& adc);
 
     /// What each selection converts to: `codes[ADMUX & kAdcSelection]`, or
-    /// `kAdcNoAnswer`. A whole statement of `kAdcSelections` entries, and like
-    /// `drive_port`'s it survives `reset`.
+    /// `kAdcNoAnswer`. For a channel `map_adc_pad` gave a pad, that is while a
+    /// voltage is held there and the program does not drive it. A whole
+    /// statement of `kAdcSelections` entries, and like `drive_port`'s it
+    /// survives `reset`.
     ///
     /// Returns false, keeping what was held, if no ADC is mapped or a code is
     /// more than ten bits.
     bool hold_adc(const uint16_t* codes);
 
+    /// Say which pad a channel converts: bit `bit` of the port whose PINx is
+    /// `pin`. A channel never given one converts its code and nothing else.
+    /// Call after `map_adc`, which drops them.
+    ///
+    /// Returns false if no ADC or no such port is mapped, or the channel or
+    /// the bit does not exist.
+    bool map_adc_pad(uint8_t channel, uint16_t pin, uint8_t bit);
+
     /// `sei` and `reti` protect exactly one following instruction from an
     /// interrupt. A datasheet rule, and the one that stops a handler which
     /// re-enables early from re-entering before it has made any progress.
@@ -663,6 +700,15 @@ public:
     /// Returns false if `pin` is not a mapped PINx.
     bool drive_port(uint16_t pin, uint8_t driven, uint8_t levels);
 
+    /// Say which pins of a mapped port are held at a voltage, and which of
+    /// those voltages read high and which low. `hold_adc` has what they convert
+    /// to. A whole statement that survives `reset`, as `drive_port`'s is, and
+    /// neither changes the other: a pin in both is at its voltage.
+    ///
+    /// Returns false, changing nothing, if `pin` is not a mapped PINx, or a pin
+    /// is both high and low, or either without being held.
+    bool hold_port(uint16_t pin, uint8_t held, uint8_t high, uint8_t low);
+
     // --- the EEPROM -------------------------------------------------------
 
     /// Give this machine `bytes` of erased EEPROM. Call after `configure`,
@@ -784,6 +830,8 @@ private:
     Twi twi_;
     bool has_twi_ = false;
 
+    Port* find_port(uint16_t pin);
+    uint8_t pin_levels(const Port& port) const;
     std::vector<Port> ports_;
 
     Eeprom eeprom_;
@@ -800,6 +848,11 @@ private:
     Adc adc_;
     bool has_adc_ = false;
     std::vector<uint16_t> adc_codes_;
+    struct AdcPad {
+        uint16_t pin = 0;     //< PINx of its port
+        uint8_t mask = 0;     //< its bit there, or 0 for a channel with no pad
+    };
+    std::array<AdcPad, kAdcChannels> adc_pads_{};
     bool adc_warm_ = false;      //< one has started since ADEN was set
     uint16_t adc_sample_ = 0;    //< what the running conversion will give
     uint16_t adc_result_ = 0;    //< what the data register holds
diff --git a/tests/avr/arduino/pad.cpp b/tests/avr/arduino/pad.cpp
new file mode 100644
index 00000000..33e3fa4c
--- /dev/null
+++ b/tests/avr/arduino/pad.cpp
@@ -0,0 +1,34 @@
+// OpenHardware — one pad, read by analogRead and by digitalRead.
+//
+// SPDX-License-Identifier: MIT
+// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+//
+// OH-458. A0 pulled up, then a plain input, then driven high by the sketch.
+// Each line is what the converter says and what the port says about it. The
+// test holds nothing on A0 in one run and 5 V in another.
+//
+// As with every sketch here the binary is not committed, for the licence
+// reason `blink.cpp` states.
+
+#include <Arduino.h>
+
+static void show() {
+    Serial.print(analogRead(A0));
+    Serial.print(' ');
+    Serial.println(digitalRead(A0));
+}
+
+void setup() {
+    pinMode(13, OUTPUT);
+    Serial.begin(9600);
+    pinMode(A0, INPUT_PULLUP);
+    show();
+    pinMode(A0, INPUT);
+    show();
+    pinMode(A0, OUTPUT);
+    digitalWrite(A0, HIGH);
+    show();
+    digitalWrite(13, HIGH);
+}
+
+void loop() {}
diff --git a/tests/avr/test_pad_level.py b/tests/avr/test_pad_level.py
new file mode 100644
index 00000000..bd0000a6
--- /dev/null
+++ b/tests/avr/test_pad_level.py
@@ -0,0 +1,262 @@
+# OpenHardware — one pad, seen by PINx and by the ADC, OH-458.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# The port and the converter used to be told about a pad separately, so a
+# pulled-up A0 read high and converted to 0. Each check here asks both. The
+# first half is the core, with codes it was handed; then the board, with volts;
+# then a compiled sketch.
+
+import pytest
+
+from core.avr import abi
+from tests.avr.test_adc import AVCC, INTERNAL, convert
+from tests.avr.test_arduino_sketch import BOARD, SERIAL_SOURCES, compile_sketch
+from tests.avr.test_arduino_sketch import HERE as SKETCHES
+from webui import api
+from webui.boards import atmega328p as board
+
+PINC, DDRC, PORTC = board.PORTS["C"]
+PINB = board.PORTS["B"][0]
+A0 = board.HEADER["A0"]
+A1 = board.HEADER["A1"]
+
+#: What channel 0 converts to while a voltage is held: neither end of the scale.
+CODE = 0x155
+FULL = 0x3FF
+
+
+def fill_with_nops(cpu) -> None:
+    for address in range(0x400):
+        cpu.write_program(address, 0)
+
+
+@pytest.fixture
+def pad(cpu):
+    """A port and an ADC whose channel 0 is bit 0 of it, and no board."""
+    cpu.map_port(pin=PINC, direction=DDRC, output=PORTC)
+    cpu.map_adc(data=board.ADCL, control=board.ADCSRA, mux=board.ADMUX,
+                vector=board.ADC_VECTOR)
+    cpu.hold_adc({AVCC | 0: CODE, AVCC | 1: CODE, INTERNAL | 0: CODE})
+    cpu.map_adc_pad(0, pin=PINC, bit=0)
+    fill_with_nops(cpu)
+    return cpu
+
+
+@pytest.fixture
+def uno(cpu):
+    board.install(cpu)
+    fill_with_nops(cpu)
+    return cpu
+
+
+def both(cpu, reference: int = AVCC) -> tuple[int, int]:
+    """What the pad converts to, and what PINC says of it."""
+    return convert(cpu, reference | 0), cpu.read_data(PINC) & 1
+
+
+# --- the core ---------------------------------------------------------------
+
+
+def test_the_port_and_the_adc_agree_on_every_kind_of_pad(pad):
+    """Every way the outside can be, against every way DDRx and PORTx can."""
+    outside = {
+        # name: drive_port, hold_port, then the answer for a plain input and
+        # for one with its pull-up on
+        "open": ((0, 0), (0, 0, 0), (0, 0), (FULL, 1)),
+        "driven high": ((1, 1), (0, 0, 0), (FULL, 1), (FULL, 1)),
+        "driven low": ((1, 0), (0, 0, 0), (0, 0), (0, 0)),
+        "held high": ((0, 0), (1, 1, 0), (CODE, 1), (CODE, 1)),
+        "held low": ((0, 0), (1, 0, 1), (CODE, 0), (CODE, 0)),
+        "held between": ((0, 0), (1, 0, 0), (CODE, 0), (CODE, 1)),
+        "held high, driven low": ((1, 0), (1, 1, 0), (CODE, 1), (CODE, 1)),
+        "held low, driven high": ((1, 1), (1, 0, 1), (CODE, 0), (CODE, 0)),
+        "held between, driven high": ((1, 1), (1, 0, 0), (CODE, 0), (CODE, 1)),
+        "held between, driven low": ((1, 0), (1, 0, 0), (CODE, 0), (CODE, 1)),
+    }
+    for name, (drive, hold, plain, pulled_up) in outside.items():
+        pad.drive_port(PINC, driven=drive[0], levels=drive[1])
+        pad.hold_port(PINC, held=hold[0], high=hold[1], low=hold[2])
+        for direction, output, expected in (
+            (0, 0, plain), (0, 1, pulled_up), (1, 0, (0, 0)), (1, 1, (FULL, 1)),
+        ):
+            pad.write_data(DDRC, direction)
+            pad.write_data(PORTC, output)
+            assert both(pad) == expected, (name, direction, output)
+
+
+def test_a_high_pad_is_full_scale_on_a_lower_reference_too(pad):
+    pad.write_data(PORTC, 1)
+    assert both(pad, INTERNAL) == (FULL, 1)
+
+
+def test_neither_statement_undoes_the_other(pad):
+    pad.hold_port(PINC, held=1, high=1, low=0)
+    pad.drive_port(PINC, driven=1, levels=0)
+    assert both(pad) == (CODE, 1)
+    pad.hold_port(PINC, held=0, high=0, low=0)
+    assert both(pad) == (0, 0), "the level is still there under the voltage"
+    pad.write_data(PORTC, 1)
+    assert both(pad) == (0, 0), "and beats the pull-up"
+
+
+def test_only_the_channel_s_own_pin_decides_it(pad):
+    pad.hold_port(PINC, held=0xFE, high=0xFE, low=0)
+    assert both(pad) == (0, 0)
+    assert convert(pad, AVCC | 1) == CODE, "channel 1 was given no pad"
+    pad.map_adc_pad(1, pin=PINC, bit=7)
+    pad.write_data(DDRC, 0x80)
+    assert convert(pad, AVCC | 1) == 0
+
+
+def test_a_channel_with_no_code_is_refused_whatever_its_pad_does(pad):
+    """0 on REFS is AREF, which nothing states a voltage for."""
+    pad.write_data(PORTC, 1)
+    with pytest.raises(abi.MemoryFault, match="channel 0 with REFS1:0 at 0"):
+        convert(pad, 0)
+
+
+def test_the_pad_is_sampled_when_the_conversion_starts(pad):
+    pad.write_data(PORTC, 1)
+    pad.write_data(board.ADMUX, AVCC)
+    pad.write_data(board.ADCSRA, 0xC0)
+    pad.write_data(PORTC, 0)
+    while pad.read_data(board.ADCSRA) & 0x40:
+        pad.step()
+    assert pad.read_data(board.ADCL) | pad.read_data(board.ADCL + 1) << 8 == FULL
+
+
+def test_a_held_voltage_and_the_pads_survive_a_reset(pad):
+    pad.hold_port(PINC, held=1, high=1, low=0)
+    pad.reset()
+    fill_with_nops(pad)
+    assert both(pad) == (CODE, 1)
+    pad.hold_port(PINC, held=0, high=0, low=0)
+    assert both(pad) == (0, 0)
+
+
+def test_mapping_again_forgets_them(pad):
+    pad.hold_port(PINC, held=1, high=1, low=0)
+    pad.map_port(pin=PINC, direction=DDRC, output=PORTC)
+    assert both(pad) == (0, 0)
+    pad.map_adc(data=board.ADCL, control=board.ADCSRA, mux=board.ADMUX,
+                vector=board.ADC_VECTOR)
+    pad.hold_adc({AVCC | 0: CODE})
+    assert both(pad) == (CODE, 0), "and the channel has no pad any more"
+
+
+def test_a_port_that_cannot_be_held_is_refused_and_nothing_changes(pad):
+    pad.hold_port(PINC, held=1, high=1, low=0)
+    for address in (PINB, DDRC, PINC + 0x10000, PINC - 0x10000):
+        with pytest.raises(abi.AbiError):
+            pad.hold_port(address, held=0, high=0, low=0)
+    for held, high, low in ((0x100, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1),
+                            (1, 1, 1), (1, 0x100, 0), (1, 0, 0x100),
+                            (1, -1, 0), (1, 0, -1)):
+        with pytest.raises(abi.AbiError):
+            pad.hold_port(PINC, held=held, high=high, low=low)
+    # C on its own, for a caller that is not this binding.
+    for held, high, low in ((0, 1, 0), (0, 0, 1), (1, 1, 1)):
+        assert not pad._lib.avr_hold_port(pad._handle, PINC, held, high, low)
+    assert both(pad) == (CODE, 1)
+
+
+def test_a_pad_that_does_not_exist_is_refused_and_nothing_changes(pad):
+    pad.write_data(PORTC, 1)
+    for channel, pin, bit in ((16, PINC, 0), (-1, PINC, 0), (256, PINC, 0),
+                              (0, PINB, 0), (0, PINC + 0x10000, 1),
+                              (0, PINC - 0x10000, 1), (0, PINC, 8),
+                              (0, PINC, -1), (0, PINC, 256)):
+        with pytest.raises(abi.AbiError):
+            pad.map_adc_pad(channel, pin=pin, bit=bit)
+    for channel, pin, bit in ((16, PINC, 0), (0, PINB, 0), (0, PINC, 8)):
+        assert not pad._lib.avr_map_adc_pad(pad._handle, channel, pin, bit)
+    assert both(pad) == (FULL, 1)
+
+
+def test_a_pad_needs_an_adc(cpu):
+    cpu.map_port(pin=PINC, direction=DDRC, output=PORTC)
+    with pytest.raises(abi.AbiError):
+        cpu.map_adc_pad(0, pin=PINC, bit=0)
+
+
+# --- the board, in volts ----------------------------------------------------
+
+
+def test_a_voltage_is_a_level_too(uno):
+    board.hold_volts(uno, {A0: 5.0})
+    assert both(uno) == (FULL, 1)
+    board.hold_volts(uno, {})
+    assert both(uno) == (0, 0)
+    uno.write_data(PORTC, 1)
+    board.hold_volts(uno, {A0: 0.0})
+    assert both(uno) == (0, 0)
+
+
+def test_a_level_is_a_voltage_too(uno):
+    board.drive_gpio(uno, {A0: True})
+    assert both(uno) == (FULL, 1)
+    uno.write_data(PORTC, 1)
+    board.drive_gpio(uno, {A0: False})
+    assert both(uno) == (0, 0)
+
+
+def test_the_input_levels_are_where_a_voltage_becomes_one(uno):
+    """At each limit, just inside it, and with the pull-up off and on."""
+    for volts, plain, pulled_up in (
+        (3.0, 1, 1), (2.999, 0, 1), (1.501, 0, 1), (1.5, 0, 0),
+    ):
+        board.hold_volts(uno, {A0: volts})
+        code = int(volts * 1024 / 5)
+        uno.write_data(PORTC, 0)
+        assert both(uno) == (code, plain), volts
+        uno.write_data(PORTC, 1)
+        assert both(uno) == (code, pulled_up), volts
+
+
+def test_the_page_s_two_statements_agree_in_either_order(uno):
+    """The page posts every voltage, and a level for each that is one."""
+    volts, levels = {A0: 2.0, A1: 4.0}, {A1: True}
+    for first, second in (
+        (lambda: board.hold_volts(uno, volts), lambda: board.drive_gpio(uno, levels)),
+        (lambda: board.drive_gpio(uno, levels), lambda: board.hold_volts(uno, volts)),
+    ):
+        first()
+        second()
+        assert uno.read_data(PINC) == 0b10
+        assert convert(uno, AVCC | 0) == int(2.0 * 1024 / 5)
+        assert convert(uno, AVCC | 1) == int(4.0 * 1024 / 5)
+
+
+def test_every_analog_pin_is_its_own_pad(uno):
+    for channel in range(6):
+        port, bit = board.HEADER[f"A{channel}"]
+        uno.write_data(board.PORTS[port][2], 1 << bit)
+        assert [convert(uno, AVCC | other) for other in range(6)] == [
+            FULL if other == channel else 0 for other in range(6)]
+
+
+def test_a_voltage_on_a_digital_pin_reads_there_too(uno):
+    board.hold_volts(uno, {board.HEADER["8"]: 5.0})
+    assert uno.read_data(PINB) == 1
+    assert uno.read_data(PINC) == 0
+
+
+# --- a compiled sketch ------------------------------------------------------
+
+
+def test_a_compiled_sketch_reads_one_pad_both_ways():
+    image, _ = compile_sketch(SKETCHES / "arduino" / "pad.cpp",
+                              (*SERIAL_SOURCES, "wiring_analog.c"))
+    for volts, expected in (
+        ({}, b"1023 1\r\n0 0\r\n1023 1\r\n"),
+        ({A0: 5.0}, b"1023 1\r\n1023 1\r\n1023 1\r\n"),
+        ({A0: 2.0}, b"409 1\r\n409 0\r\n1023 1\r\n"),
+    ):
+        with api.load_firmware(BOARD, image, base=0) as session:
+            board.hold_volts(session.cpu, volts)
+            for _ in range(60_000):
+                session.step()
+            assert board.uart0_output(session.cpu) == expected, volts
+            assert session.cpu.read_data(PINB) & 0x20, "pin 13, at the end"
diff --git a/tests/avr/test_ports.py b/tests/avr/test_ports.py
index cb401397..888021ef 100644
--- a/tests/avr/test_ports.py
+++ b/tests/avr/test_ports.py
@@ -158,5 +158,5 @@ def test_mapping_again_or_resizing_forgets_what_was_wired(port):
 
 
 def test_the_binding_and_the_library_agree_on_the_version(cpu):
-    assert abi.ABI_VERSION == 10
-    assert cpu._lib.avr_abi_version() == 10
+    assert abi.ABI_VERSION == 11
+    assert cpu._lib.avr_abi_version() == 11
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 55250ffd..08d506b0 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -120,10 +120,13 @@ sensor stopped there. `hold_volts` below says what is on `A0` to `A5`, and
 `ADC_REFERENCE_VOLTS` which references this board can put a number to. A
 conversion against any other is refused where it starts.
 
-**The ADC and the ports do not see each other.** On the part both look at one
-pad. Here `drive_gpio` and `hold_volts` are separate statements, and a pad
-neither drives converts to 0 even with its pull-up on or while the sketch
-itself drives it high, where the part would read near 1023.
+**The ADC and the ports look at one pad**, since OH-458, as on the part. A pad
+the sketch drives high, or pulls up with nothing on it, converts to 1023, and
+5 V held on A0 with `hold_volts` reads high through `digitalRead`. The core
+decides which of them the pad is at, because only it has DDRx and PORTx
+(`Port` in core/avr/cpu.h lists the order). This module turns volts into codes
+and levels, because only it has the volts. `INPUT_HIGH_VOLTS` below says what a
+voltage that is neither level reads as.
 
 ## What is deliberately absent
 
@@ -716,6 +719,17 @@ ADC_PADS: dict[int, tuple[str, int]] = {
     channel: HEADER[f"A{channel}"] for channel in range(6)
 }
 
+#: The voltage from which an input is ensured to read high, and the one up to
+#: which it is ensured to read low: 0.6 and 0.3 of VCC. Datasheet DS40002061B,
+#: Table 30-1, page 322, VIH and VIL for VCC at 2.4 V to 5.5 V.
+#:
+#: **Between the two, a pad reads as an open one does: its pull-up, or low.**
+#: The part promises neither answer there. This one is the page bench's, which
+#: posts such a pad as open and still posts its voltage. The ADC converts the
+#: voltage either way.
+INPUT_HIGH_VOLTS = 3.0
+INPUT_LOW_VOLTS = 1.5
+
 #: MUX3:0 to volts, for the selections that reach no header pad. ADC6 and ADC7
 #: have no pin on the DIP-28 the Uno carries, and read 0 here as an open pad
 #: does. 14 and 15 are the table's own 1.1 V and 0 V. **8 is the temperature
@@ -817,12 +831,15 @@ class Cpu(typing.Protocol):
                 vector: int) -> None: ...
     def map_port(self, *, pin: int, direction: int, output: int) -> None: ...
     def drive_port(self, pin: int, *, driven: int, levels: int) -> None: ...
+    def hold_port(self, pin: int, *, held: int, high: int,
+                  low: int) -> None: ...
     def map_eeprom(self, *, control: int, data: int, address_low: int,
                    address_high: int, vector: int, write_steps: int,
                    split_steps: int, size: int) -> None: ...
     def map_adc(self, *, data: int, control: int, mux: int,
                 vector: int) -> None: ...
     def hold_adc(self, codes: typing.Mapping[int, int]) -> None: ...
+    def map_adc_pad(self, channel: int, *, pin: int, bit: int) -> None: ...
     def read_data(self, address: int) -> int: ...
 
 
@@ -894,6 +911,8 @@ def install(cpu: Cpu) -> None:
         size=EEPROM_BYTES,
     )
     cpu.map_adc(data=ADCL, control=ADCSRA, mux=ADMUX, vector=ADC_VECTOR)
+    for channel, (port, bit) in ADC_PADS.items():
+        cpu.map_adc_pad(channel, pin=PORTS[port][0], bit=bit)
     hold_volts(cpu, {})
 
 
@@ -908,7 +927,7 @@ def drive_gpio(
 
     A whole statement, not an edit: a pin left out of `levels` is no longer
     driven, and reads its pull-up or low. A pin that is not on the header is
-    refused.
+    refused. A pad `hold_volts` holds is at that voltage, whatever this says.
 
     Named `drive_gpio` and not `drive_pins` because `webui/api.py` offers a
     board's `drive_pins` to the page, and the page's bench needs more than
@@ -940,16 +959,17 @@ def adc_code(volts: float, reference: float) -> int:
 def hold_volts(
     cpu: Cpu, volts: typing.Mapping[tuple[str, int], float]
 ) -> None:
-    """Hold the pads in `volts` at those voltages, as the ADC converts them.
+    """Hold the pads in `volts` at those voltages, for the ADC and for PINx.
 
     Keyed as `drive_gpio` is, by `HEADER["A0"]`, and a whole statement as that
-    is too. **A pad left out converts to 0**, which is a decision and not a
+    is too. A pad left out is at whatever `drive_gpio` or the sketch puts on
+    it. **With neither, it converts to 0**, which is a decision and not a
     measurement: an open pad on the part floats and reads whatever it last saw.
     `webui/boards/esp32c3.py` makes the same one.
 
-    A voltage on a pad with no ADC channel is accepted and converts nowhere, as
-    on the part. A pin that is not on the header is refused, and so is a voltage
-    that is negative or not a finite number.
+    A voltage on a pad with no ADC channel converts nowhere, as on the part,
+    and still reads high or low. A pin that is not on the header is refused, and
+    so is a voltage that is negative or not a finite number.
     """
     unknown = set(volts) - set(HEADER.values())
     if unknown:
@@ -967,6 +987,14 @@ def hold_volts(
         for selection, reference in ADC_REFERENCE_VOLTS.items()
         for channel, value in on.items()
     })
+    for letter, (pin, _, _) in PORTS.items():
+        held = high = low = 0
+        for (port, bit), value in volts.items():
+            if port == letter:
+                held |= 1 << bit
+                high |= (value >= INPUT_HIGH_VOLTS) << bit
+                low |= (value <= INPUT_LOW_VOLTS) << bit
+        cpu.hold_port(pin, held=held, high=high, low=low)
 
 
 def uart0_output(cpu: Cpu) -> bytes:
```

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done, OH-440 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-452 holds core/avr and the board file and is about to land; the patch is carried onto its commit meanwhile, and OH-456 has been asked to come after.
