---
id: OH-492
title: A sensor powered below its datasheet minimum is still a device on the bench
status: blocked
priority: P2
created: '2026-12-24'
---

Found while fixing OH-481, and older than that change.

The bench (`readDevices` in `webui/static/circuit.js`) states a sensor as a device on the bus whatever its supply is. An MCP9808 with VDD on D1, and D1 driven low, is reported as "MCP9808 on the board's bus: SDA on D4, SCL on D5, 0 V supply", with no note. With VDD on the middle of a 100k/100k divider it is a device at 1.65 V, and the only note is about D1's digital input. The part's datasheet, Microchip DS25095A, gives an operating range of 2.7 V to 5.5 V (the edition and pages are cited in `tools/import_3d_model.py`, beside `input_high_ratio`).

Reproduced on 2026-12-24 on OH-481's branch `oh-481-owner` (05fc1728), with the `idles` helper of `tests/webui/test_circuit.py`.

What would be right: the part's catalogue entry carries its supply range with its citation, and the bench refuses a supply outside it with a sentence that names both voltages.

It will need `webui/static/circuit.js`, `webui/static/parts.js`, `tools/import_3d_model.py` and `tests/webui/test_circuit.py`. OH-161 claims all of them but `tools/import_3d_model.py` today, and OH-471, OH-476 and OH-481 have waiting patches on them, so this ticket names no touches. Take it after those land.

**Note 2026-12-25:** Skipped by the OH-490 batch, no code changed. The range belongs in the catalogue entry (webui/static/parts.js, fed by tools/import_3d_model.py) and the refusal in readDevices (webui/static/circuit.js, with tests in tests/webui/test_circuit.py). OH-161, in progress, claims all but tools/import_3d_model.py, and no unclaimed file can carry the fix. Still to take after OH-161 gives them back and the waiting patches of OH-471, OH-476 and OH-481 land.

**Note 2026-12-25:** The server's model already refuses part of this: webui/devices/mcp9808.py raises DeviceRefusal for VDD from VPOR up to the 2.7 V minimum and above 5.5 V (below VPOR it takes the part as unpowered). The open fault is the bench's own report in circuit.js; match the server's wording and bounds.

**Note 2026-12-25:** Taken. webui/static/circuit.js, webui/static/parts.js, tests/webui/test_circuit.py and tests/webui/test_bench_drive.py are still OH-161's, and tools/import_3d_model.py cannot land alone, because tests/webui/test_circuit.py holds the part's published numbers to an exact set. So nothing is claimed. The change is built and tested in a copy outside the repository, on origin/master and over the patches waiting for the same files.

## Milestones

- [x] The MCP9808's catalogue entry carries 2.7 V and 5.5 V with a DS25095A page beside each, and both reach the bench through `electricalOf`, in tests that fail on the code before
- [x] An MCP9808 with VDD on D1 driven low, and one on a 100k/100k divider at 1.65 V, are no device, and the reason and the note give the voltage and the range, in a test that fails on the code before
- [x] A supply above 5.5 V is refused the same way, exactly 2.7 V and exactly 5.5 V are accepted, and the bench's bounds equal those of webui/devices/mcp9808.py, in tests
- [x] The change applies over the patches waiting for the same files, or a branch holds the conflict resolved, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where this stands

Fixed and tested, not landed. Four of the six files belong to OH-161 (`webui/static/circuit.js`, `webui/static/parts.js`, `tests/webui/test_circuit.py`, `tests/webui/test_bench_drive.py`), and the other two (`tools/import_3d_model.py`, `tests/rules/test_import_3d_model.py`) cannot land without them.

**What it does.** The MCP9808's catalogue entry carries its operating range, 2.7 V to 5.5 V, each number cited to DS25095A p.3. `readDevices` states no device for a supply outside it, and says why: "its supply is 1.65 V, outside the 2.7 V to 5.5 V its datasheet specifies it over". Exactly 2.7 V and exactly 5.5 V are accepted. A test holds the bench's two numbers equal to those of `webui/devices/mcp9808.py`. A model that states no range, or one that is empty or backwards, is refused with a sentence, as one with bad input ratios already was.

**One difference from the server, on purpose.** Below VPOR (2.2 V) the server's model takes the part as unpowered and does not refuse. On the bench a part at 0 V is also no device, because there is nothing on the bus to state.

## Landing it, once OH-161 is done

1. Claim the six files, then cherry-pick `oh-492-owner`, or apply the patch below.
2. **If OH-483 landed first**, one expectation in its test `test_a_device_an_unknown_pad_reaches_through_a_diode_that_is_off_is_not_stated` changes too: a supply pulled to 2.267524 V was a device there and is now refused. Three branches hold the change with that done, each over a stack of the waiting patches; cherry-pick the last commit of the one that matches:

   | Branch | Commit | On top of |
   |---|---|---|
   | `oh-492-over-481-over-483` | e0a10e28 | `oh-481-over-483` |
   | `oh-492-over-491-over-481` | 1bf95e9f | `oh-491-over-481` |
   | `oh-492-over-491-over-488` | 11243ea6 | `oh-491-over-488` |

   OH-493 changes `readDevices` too. e0a10e28 also applies cleanly over `oh-493-over-481`, with no new failure in the four test files run there.

3. On any machine that has imported meshes, run `python tools/import_3d_model.py --parts` again. An MCP9808 imported before this states no range, so the bench gives it no device until then.
4. Run the suites and `python tools/checkall.py`.

**What was run.** The patch below, taken out of this file and applied to a fresh clone of origin/master at ae84242d, with its own cores built: every suite passes (core 1451 passed, rules 1042, webui 1056, none failed). The three test files it changes pass there, 192 tests. With the product files put back as they were, 5 tests fail. Each of six deliberate breaks of the two new conditions fails a test. On the three stacks above, the only failures are ones the stack has without this change, and they need a look before those stacks land: `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it`, and in `tests/webui/test_bench_board_change.py` `test_a_state_that_arrives_before_the_new_boards_pins_posts_nothing` and `test_an_answer_for_a_board_picked_before_is_not_drawn`. An opus reviewer who did not write the change approved it, with thirteen breaks of their own all caught.

**What was not run.** A real browser, and a fresh import of the MCP9808's mesh. The three checkers that need a PICSimLab source checkout skipped, since there is none here.

**Note 2026-12-25:** Waits for OH-161 to give back its files. The branches are `oh-492-owner` at 2f98ba28 and the three in the table, all local to this machine's repository; the patch below is the same change. OH-509 is the follow-up: the server's model cites the 6.0 V absolute maximum to p.2, and it is on p.3.

## The patch

```diff
diff --git a/tests/rules/test_import_3d_model.py b/tests/rules/test_import_3d_model.py
index 420ca23b..99f15bae 100644
--- a/tests/rules/test_import_3d_model.py
+++ b/tests/rules/test_import_3d_model.py
@@ -2335,8 +2335,10 @@ def test_the_mcp9808_row_names_its_leads_from_table_3_1_and_cites_its_numbers():
     assert extras["device"] == "MCP9808", extras
     assert (extras["supply_amps"], extras["input_high_ratio"],
             extras["input_low_ratio"]) == (200e-6, 0.7, 0.3), extras
+    assert (extras["supply_min_volts"], extras["supply_max_volts"]) == (2.7, 5.5), extras
     assert set(part.electrical.cited) == {
-        "supply_amps", "input_high_ratio", "input_low_ratio"}
+        "supply_amps", "supply_min_volts", "supply_max_volts",
+        "input_high_ratio", "input_low_ratio"}
     for name, why in extras["cited"].items():
         assert "DS25095A" in why and " p." in why, (name, why)
     # Absent, not null, for a part that is not a device -- the convention
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..176d476a 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -160,6 +160,7 @@ def mcp9808_glb(path: pathlib.Path) -> None:
                       for number, name in enumerate(MCP9808_PINS)],
         "electrical": {"kind": "i2c_device", "device": "MCP9808",
                        "supply_amps": 200e-6,
+                       "supply_min_volts": 2.7, "supply_max_volts": 5.5,
                        "input_high_ratio": 0.7, "input_low_ratio": 0.3,
                        "note": "", "cited": {}}})
 
@@ -647,6 +648,7 @@ def test_an_i2c_devices_model_reaches_the_bench_in_the_spelling_analyse_reads(tm
     """
     got = run_page(tmp_path, probe, {"layout": layout()})
     assert got == {"kind": "i2c_device", "device": "MCP9808", "supplyAmps": 200e-6,
+                   "supplyMinVolts": 2.7, "supplyMaxVolts": 5.5,
                    "inputHighRatio": 0.7, "inputLowRatio": 0.3, "note": "", "cited": {}}, got
 
 
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..6531d3b0 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -79,6 +79,8 @@ JS_NAME = {
     "absolute_amps": "absoluteAmps",
     "ohms": "ohms",
     "supply_amps": "supplyAmps",
+    "supply_min_volts": "supplyMinVolts",
+    "supply_max_volts": "supplyMaxVolts",
     "input_high_ratio": "inputHighRatio",
     "input_low_ratio": "inputLowRatio",
 }
@@ -156,12 +158,15 @@ XIAO = [
 #:
 #: - `supplyAmps` is IDD, typical: 200 uA (p.3, "Operating Current", 200 typ
 #:   and 400 max). Nothing in slice 4a reads it; the model carries it.
+#: - `supplyMinVolts` and `supplyMaxVolts` are its operating range, 2.7 V to
+#:   5.5 V (p.3), outside which the bench states no device (OH-492).
 #: - `inputHighRatio` and `inputLowRatio` are VIH and VIL for "Serial
 #:   Input/Output (SCL, SDA, A0, A1, A2)" (p.4): at least 0.7 VDD reads
 #:   high, at most 0.3 VDD reads low.
 MCP9808 = {
     "label": "MCP9808", "terminals": ["SDA", "SCL", "Alert", "GND", "A2", "A1", "A0", "VDD"],
     "model": {"kind": "i2c_device", "device": "MCP9808", "supplyAmps": 200e-6,
+              "supplyMinVolts": 2.7, "supplyMaxVolts": 5.5,
               "inputHighRatio": 0.7, "inputLowRatio": 0.3},
 }
 
@@ -2335,6 +2340,67 @@ def test_a_supply_nothing_holds_leaves_the_part_with_no_device_and_names_the_pin
         assert name in answer["reason"], (name, answer)
 
 
+def test_a_supply_outside_the_datasheets_range_leaves_the_part_with_no_device(tmp_path):
+    """**DS25095A specifies the part from 2.7 V to 5.5 V** (p.3), and the bench
+    stated it as a device whatever its supply was (OH-492). VDD on D1 driven
+    low is 0 V, the middle of a 100k/100k divider is 1.65 V, a pad driven at
+    5.6 V is past the top, and VDD and GND swapped is -3.3 V: each is no
+    device, and the reason and the bench note name the voltage and both
+    limits."""
+    got = run(tmp_path, """
+        const on = (pad) => MCP_WIRES.map((wire) =>
+          (wire.terminal === "VDD" ? {...wire, pad} : wire));
+        const driven = (state) => BUS.map((pad) =>
+          (pad.name === "D1" ? {...pad, state} : pad));
+        const half = {label: "100k", terminals: ["a", "b"],
+                      model: {kind: "resistor", ohms: 100000}};
+        const swapped = {VDD: "GND", GND: "3V3_OUT"};
+        const benches = {
+          "0 V": {pads: driven("low"), wires: on("D1")},
+          "1.65 V": {pads: BUS, wires: [...on("D1"),
+            {pad: "3V3_OUT", part: 1, terminal: "a"}, {pad: "D1", part: 1, terminal: "b"},
+            {pad: "D1", part: 2, terminal: "a"}, {pad: "GND", part: 2, terminal: "b"}]},
+          "5.6 V": {supply: {...C3, volts: 5.6}, pads: driven("high"), wires: on("D1")},
+          "-3.3 V": {pads: BUS, wires: MCP_WIRES.map((wire) =>
+            ({...wire, pad: swapped[wire.terminal] ?? wire.pad}))},
+        };
+        const found = {};
+        for (const [name, bench] of Object.entries(benches)) {
+          const report = analyse({supply: C3, parts: [MCP9808, half, half], ...bench});
+          found[name] = {device: report.parts[0].device, reason: report.parts[0].reason,
+                         note: report.note};
+        }
+        console.log(JSON.stringify(found));
+    """)
+    assert set(got) == {"0 V", "1.65 V", "5.6 V", "-3.3 V"}, got
+    for volts, answer in got.items():
+        assert answer["device"] is None, (volts, answer)
+        for said in (answer["reason"], answer["note"]):
+            assert f"its supply is {volts}, outside the 2.7 V to 5.5 V" in said, (volts, said)
+        assert "MCP9808" in answer["note"], answer["note"]
+
+
+def test_a_supply_at_either_end_of_the_range_is_a_device_as_the_server_says(tmp_path):
+    """**Both limits are in the range**, on the bench and in the server's model
+    of the part: exactly 2.7 V and 5.5 V are a device, and the bounds are the
+    ones `webui/devices/mcp9808.py` refuses by, so the bench posts no supply
+    the server turns away."""
+    from webui.devices.mcp9808 import VDD_MAX, VDD_MIN
+
+    model = MCP9808["model"]
+    assert (model["supplyMinVolts"], model["supplyMaxVolts"]) == (VDD_MIN, VDD_MAX)
+    got = run(tmp_path, """
+        const pads = BUS.map((pad) => (pad.name === "D1" ? {...pad, state: "high"} : pad));
+        const wires = MCP_WIRES.map((wire) =>
+          (wire.terminal === "VDD" ? {...wire, pad: "D1"} : wire));
+        const {supplyMinVolts, supplyMaxVolts} = MCP9808.model;
+        console.log(JSON.stringify([supplyMinVolts, supplyMaxVolts].map((volts) =>
+          analyse({supply: {...C3, volts}, pads, parts: [MCP9808], wires}).parts[0])));
+    """)
+    assert [entry["device"] and entry["device"]["vdd"] for entry in got] == [
+        VDD_MIN, VDD_MAX], got
+
+
 def test_an_i2c_device_stamps_nothing_so_an_input_on_its_pad_reads_the_same(tmp_path):
     """**The part's pins are high impedance.** A 220 ohm resistor from D4 to
     ground holds D4 low, 0 V. Put the MCP9808's SDA on D4 beside it and the
@@ -2518,14 +2584,19 @@ def test_a_node_a_stood_in_value_decides_is_said_to_be_blind_and_not_open(tmp_pa
 
 def test_an_i2c_model_with_ratios_out_of_order_or_range_or_no_device_is_refused(tmp_path):
     """0 < low < high <= 1 and a named part: inverted ratios (0.7 and 0.3), ones
-    that are percentages (7 and 3) and a missing `device` each leave the part
-    with no device and a reason that has the values it found."""
+    that are percentages (7 and 3), a missing `device`, and a supply range that
+    is missing, upside down, empty or from 0 V (OH-492) each leave the part with
+    no device and a reason that has the values it found."""
     got = run(tmp_path, """
         const cases = {
           inverted: {inputHighRatio: 0.3, inputLowRatio: 0.7},
           percent: {inputHighRatio: 7, inputLowRatio: 3},
           nameless: {device: undefined},
           unnamed: {device: ""},
+          unranged: {supplyMinVolts: undefined},
+          backwards: {supplyMinVolts: 5.5, supplyMaxVolts: 2.7},
+          grounded: {supplyMinVolts: 0},
+          empty: {supplyMinVolts: 3.3, supplyMaxVolts: 3.3},
         };
         const found = {};
         for (const [name, change] of Object.entries(cases)) {
@@ -2541,6 +2612,8 @@ def test_an_i2c_model_with_ratios_out_of_order_or_range_or_no_device_is_refused(
     assert "7" in got["percent"]["reason"] and "3" in got["percent"]["reason"]
     assert "device" in got["nameless"]["reason"] and "undefined" in got["nameless"]["reason"]
     assert "device" in got["unnamed"]["reason"], got["unnamed"]
+    assert "supplyMinVolts undefined" in got["unranged"]["reason"], got["unranged"]
+    assert "supplyMinVolts 5.5 and supplyMaxVolts 2.7" in got["backwards"]["reason"], got
 
 
 def test_a_part_that_is_not_an_i2c_device_reports_no_device(tmp_path):
@@ -2564,7 +2637,8 @@ def test_the_mcp9808_the_page_loads_carries_the_numbers_the_tests_use():
     assert part.electrical.kind == MCP9808["model"]["kind"]
     assert part.electrical.device == MCP9808["model"]["device"]
     assert set(part.electrical.cited) == {
-        "supply_amps", "input_high_ratio", "input_low_ratio"}
+        "supply_amps", "supply_min_volts", "supply_max_volts",
+        "input_high_ratio", "input_low_ratio"}
     for name, (value, _why) in part.electrical.cited.items():
         assert name in JS_NAME, f"{name} has no spelling on the JavaScript side"
         assert MCP9808["model"][JS_NAME[name]] == value, name
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index aa816a87..f94fc342 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2461,11 +2461,13 @@ POT_ELECTRICAL = Electrical(
 #: temperature sensor; what it does is on the wire, which the board's I2C
 #: controller answers, so `circuit.js` only reads what the bench states of it
 #: -- which pads its SDA and SCL are on, its supply, how its address pins are
-#: tied -- and the page posts that. Its three numbers are therefore the ones
+#: tied -- and the page posts that. Its five numbers are therefore the ones
 #: that reading needs, each from DS25095A (Rev. A, 2011), quoted:
 #:
 #: - the supply current, which nothing reads yet (the IDD load is deferred) but
 #:   which the model carries so the day something does, it is cited;
+#: - the supply range it is specified over, outside which it is no device
+#:   (OH-492). `webui/devices/mcp9808.py` refuses by the same two numbers;
 #: - VIH and VIL as fractions of the part's OWN supply, because the datasheet
 #:   states them that way (`0.7 VDD`, `0.3 VDD`) and a fraction survives a
 #:   different VDD where a voltage copied from a 3.3 V bench would not.
@@ -2482,6 +2484,14 @@ MCP9808_ELECTRICAL = Electrical(
             "in the feature list, 'Operating Current: 200 µA (typical)'. A "
             "typical and not a bound, so nothing may call it a worst case"
         )),
+        "supply_min_volts": (2.7, (
+            "VDD, minimum: DS25095A p.3, 'Operating Voltage Range VDD 2.7 — "
+            "5.5 V'. The limit itself is in the range"
+        )),
+        "supply_max_volts": (5.5, (
+            "VDD, maximum: DS25095A p.3, the same row. The 6.0 V absolute "
+            "maximum (p.3) is a stress rating and not a supply it works from"
+        )),
         "input_high_ratio": (0.7, (
             "VIH, minimum: DS25095A p.4, 'Serial Input/Output (SCL, SDA, A0, "
             "A1, A2)', 'High-Level Voltage VIH 0.7 VDD — VDD V'. A fraction "
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..eb200030 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -940,7 +940,8 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
  * `sda` and `scl` are the one board pad each line's net reaches (by wires
  * alone, a pad's state ignored -- `Wire.begin()` makes both `unknown`, and a
  * rail is no pad to post); `vdd` is the solved voltage of its VDD over its
- * GND; and each of A0 to A2 is "high" or "low" against the model's own VIH
+ * GND, inside the range the part's datasheet gives (OH-492); and each of A0
+ * to A2 is "high" or "low" against the model's own VIH
  * and VIL ratios of that supply. An address pin nothing holds, or one
  * between the two levels, leaves the part with no address and no device; so
  * does a node a stood-in value decides, as for any input (`readInputs`).
@@ -976,7 +977,8 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
     // Either `{why}`, the sentence that leaves the part with no device, or
     // `{device}`.
     const state = () => {
-      const { device: named, inputHighRatio: top, inputLowRatio: bottom } = model;
+      const { device: named, inputHighRatio: top, inputLowRatio: bottom,
+              supplyMinVolts: least, supplyMaxVolts: most } = model;
       if (!(typeof named === "string" && named !== ""
             && 0 < bottom && bottom < top && top <= 1)) {
         return { why: `its model states device ${JSON.stringify(named)}, ` +
@@ -984,6 +986,11 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
                       `device is named and 0 < inputLowRatio < inputHighRatio ` +
                       `<= 1` };
       }
+      if (!(0 < least && least < most)) {
+        return { why: `its model states supplyMinVolts ${least} and ` +
+                      `supplyMaxVolts ${most}; a range is ` +
+                      `0 < supplyMinVolts < supplyMaxVolts` };
+      }
       const lines = {};
       for (const line of ["SDA", "SCL"]) {
         const on = padsOn(line);
@@ -1006,6 +1013,10 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
       }
       const ground = volts("GND");
       const vdd = micro(volts("VDD") - ground);
+      if (vdd < least || vdd > most) {
+        return { why: `its supply is ${vdd} V, outside the ${least} V to ` +
+                      `${most} V its datasheet specifies it over` };
+      }
       // **Rounded on both sides** of every comparison: the bounds are
       // inclusive (VIH is at least 0.7 VDD, VIL at most 0.3 VDD, p.4) and
       // 0.7 * 3.3 is 2.3099999999999996, where a 3k/7k divider solves to 2.31.
diff --git a/webui/static/parts.js b/webui/static/parts.js
index 4cb194f6..069fdb15 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -256,12 +256,14 @@ function electricalOf(extras) {
     //: ever declare it dead however much current it carries.
     absoluteAmps: spec.absolute_amps,
     //: An I2C device (OH-161 step 5): the part it is, which the board's
-    //: bus names it by; the supply current, typical; and the two levels its
-    //: inputs read, as fractions of its own supply (a VIH and a VIL
-    //: stated as `0.7 VDD` and `0.3 VDD`). Named here or dropped in transit,
-    //: like `absoluteAmps` above.
+    //: bus names it by; the supply current, typical; the supply range it is
+    //: specified over (OH-492); and the two levels its inputs read, as
+    //: fractions of its own supply (a VIH and a VIL stated as `0.7 VDD` and
+    //: `0.3 VDD`). Named here or dropped in transit, like `absoluteAmps` above.
     device: spec.device,
     supplyAmps: spec.supply_amps,
+    supplyMinVolts: spec.supply_min_volts,
+    supplyMaxVolts: spec.supply_max_volts,
     inputHighRatio: spec.input_high_ratio,
     inputLowRatio: spec.input_low_ratio,
     note: spec.note,
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-471 to be done, OH-476 to be done, OH-481 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-161 to stop claiming webui/static/parts.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
