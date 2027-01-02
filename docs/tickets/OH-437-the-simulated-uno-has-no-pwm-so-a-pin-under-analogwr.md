---
id: OH-437
title: The simulated Uno has no PWM, so a pin under analogWrite says nothing about
  its duty
status: blocked
priority: P2
owner: worker/oh-437
created: '2026-12-24'
touches:
- tests/avr/test_pwm.py
---

Split out of OH-435. analogWrite(pin, value) for a value of 1 to 254 hands the pad to a timer's compare output (OC0A/B, OC1A/B, OC2A/B; TIMER_PINS in webui/boards/atmega328p.py names the six pins). core/avr models no compare output, so pin_states answers `unknown` for that pad, on purpose (OH-71), and a dimmed LED cannot be drawn. analogWrite of 0 and 255 already work, because Arduino turns those into digitalWrite. Decide first whether the page wants a duty cycle or the waveform: a duty read from OCRnx and the mode bits needs no compare unit at all, and may be the thinnest slice. Pins 5 and 6 are timer 0, which is modelled; 9 and 10 need timer 1 and 3 and 11 need timer 2, each its own ticket split out of OH-435. PINx on such a pad reads its PORTx bit since OH-435, and that must follow the compare output here. Done when analogWrite(6, 128) reports a duty of 129/256 for pin 6, which is fast PWM on timer 0, and the panel shows something better than `unknown`. Files it needs: webui/boards/atmega328p.py, core/avr, webui/api.py's pin view and the page's pin panel.

## Milestones

- [x] On the simulated Uno, the registers analogWrite(6, 128) writes report a duty of 129/256 for pin 6, and the inverting mode, a stopped clock and the modes that are not PWM each give their own answer: tests/avr/test_pwm.py passes, and fails on the board as it was.
- [x] A compiled Arduino sketch calling analogWrite(6, 128) reports 129/256 for pin 6: its test passes where a compiler is, and says SKIPPED where none is.
- [x] The pin panel writes the duty in the row of a pad that has one, and keeps its present words for every other pad: a test in tests/webui/test_board3d.py runs the panel and passes, and fails on the panel as it was.
- [ ] The duty reaches the panel from a running board, through the state poll and the pin view: a test over webui/api.py passes, and fails without the change.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change rebased onto origin/master.

**Note 2026-12-24:** The plan, confirmed by an opus critic with changes. The page wants a duty and not a waveform: a duty needs only TCCR0A, TCCR0B, OCR0x and the DDR bit, and no compare unit. It is a separate board export, `pin_duties(cpu) -> {label: (high, period)}` in timer counts, and not a fifth pin state, because `circuit.js` takes a state for a level. `pin_states` goes on answering `unknown` for the pad. The datasheet (7810D, 14.7.3 and 14.7.4) gives fast PWM (OCR0x + 1) / 256 and phase-correct PWM OCR0x / 255, and COM 3 inverts either. A pad with no duty that can be stated has no entry: an input, COM 0 and 1, the other modes, a stopped clock (CS 0, PRR's PRTIM0, GTCCR's TSM with PSRSYNC) and a clock from the T0 pin.

**Note 2026-12-24:** (What this says of the files, the touches and the patch is out of date; the section with the patch has what holds now.) The board half and the panel half land now. **Until the join below lands, `pin_duties` has no caller and the page never hands the panel a duty, so a user still sees `unknown`.** The join edits webui/api.py and webui/static/emulator.js, which OH-161 claims, and the owner ruled on 2026-12-03 (OH-302) that its claim on emulator.js is not to be freed. So once both halves are on master this ticket is `blocked` on OH-161, with milestone 4 open, and keeps only tests/avr/test_pwm.py. Whoever takes it next: check that OH-161 is done or claims neither file, `tickets.py set OH-437 --touch tests/avr/test_pwm.py tests/webui/test_board3d.py webui/api.py webui/static/emulator.js`, and apply the patch. In a copy with it applied to OH-435's branch, on 2026-12-24, the whole suite passed (3250 passed, 766 skipped, 6 xfailed), and with its tests but not its webui/ changes two failed: the new one in tests/avr/test_pwm.py and test_the_page_hands_the_devices_of_the_state_to_the_panel in tests/webui/test_board3d.py.

**Note 2026-12-24:** The sentence above about PINx is left to a ticket of its own. TCNT0 here counts one sawtooth whatever the mode and the prescaler say, so comparing it with OCR0x cannot give a phase-correct waveform; the compare unit has to come first.

### The join, as a patch

`webui/api.py` never calls `pin_duties`, and that is all that is left: the panel reads `state.duties` and a pad's `duty` by itself since OH-485, so `webui/static/emulator.js` and `tests/webui/test_board3d.py` need no change. The patch changes `webui/api.py` and `tests/avr/test_pwm.py` only. It is also the commit 9373023a on the local branch `oh-437-owner`.

**It waits for OH-161 to be done or to give back `webui/api.py`, or for the owner to lend that file.** Then:

1. `python3 tools/tickets.py owner webui/api.py` names no other ticket.
2. `python3 tools/tickets.py set OH-437 --touch tests/avr/test_pwm.py webui/api.py`
3. Take the patch out of this file and `git apply --3way` it, build the cores (`python3 tools/build_core.py`), and run `tests/avr/test_pwm.py`, `tests/webui/test_pin_view.py` and `tests/webui/test_board_state_fault.py`, then the whole suite.
4. Tick milestone 4, take the patch out of this file and land.

The waiting branches of OH-444, OH-455 and OH-459 merge with it as text without a conflict (their tests were not run with it). OH-471's conflicts in `webui/api.py`, each time as two additions side by side, and both stay. If OH-471 lands first, take 2c6ead40 on the local branch `oh-437-over-471` in place of the patch.

```diff
diff --git a/tests/avr/test_pwm.py b/tests/avr/test_pwm.py
index 935e94c7..19329332 100644
--- a/tests/avr/test_pwm.py
+++ b/tests/avr/test_pwm.py
@@ -104,6 +104,19 @@ def test_every_running_clock_gives_the_same_duty(cpu):
     )
 
 
+def test_the_duty_reaches_the_state_poll_and_the_pin_view():
+    pytest.importorskip("core.avr.abi")
+    image = (HERE / "blink" / "blink.bin").read_bytes()
+    with api.load_firmware("Arduino Uno", image, base=0) as session:
+        assert session.state()["duties"] == {}
+        write_pwm(session.cpu)
+        state = session.state()
+        view = api.pin_view(session.runtime, session.cpu, session.board)
+    assert (state["pins"]["6"], state["duties"]) == ("unknown", {"6": (129, 256)})
+    assert {pad["pin"]: pad["duty"] for pad in view["pads"] if pad["duty"]} == {
+        "6": (129, 256)}
+
+
 def test_a_compiled_sketch_reports_the_duty_it_asked_for():
     """SKIPPED where no AVR compiler is. The build is `test_arduino_sketch.py`'s,
     loaded by path because `tests/` is not a package."""
diff --git a/webui/api.py b/webui/api.py
index b5894f82..e6e52872 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -870,6 +870,17 @@ def pin_levels(runtime: Runtime, cpu: Core) -> dict[str, str] | None:
     return None if reader is None else reader(cpu)
 
 
+def pin_duties(runtime: Runtime, cpu: Core) -> dict[str, tuple[int, int]]:
+    """The PWM pads of a running board: name -> (high, period), in counts.
+
+    Keyed as `pin_levels` keys its states and beside them, not among them: a
+    duty is not a level, and `circuit.js` takes a state for one. Empty where
+    the module reads none.
+    """
+    reader = getattr(runtime.description, "pin_duties", None)
+    return {} if reader is None or is_row(runtime.board) else reader(cpu)
+
+
 def is_row(board: str) -> bool:
     """A board from `tools/board_manifest.py`, whose chip module's pin table
     is keyed by another board's labels (rules/board-claims.md §6)."""
@@ -1060,14 +1071,17 @@ def supply_view(board: str, description: types.ModuleType | None,
 
 
 def pad_view(board: str, description: types.ModuleType | None,
-             live: dict[str, str] | None) -> dict[str, object]:
+             live: dict[str, str] | None,
+             duties: typing.Mapping[str, tuple[int, int]] = types.MappingProxyType({}),
+             ) -> dict[str, object]:
     """Where a board's pads are, and what each one is doing if anything is.
 
     Two sources joined on the pad label, and neither of them is this function's
     own opinion. **Position** comes from `webui/pinmap.py`, which reads
     `webui/boards/<board>.json` -- coordinates the vendor's own KiCad footprint
     produced, exact to three decimals. **State** comes from the board module's
-    `pin_states`, read by `pin_levels` for a caller that has a session.
+    `pin_states`, read by `pin_levels` for a caller that has a session, and a
+    PWM pad's `duty` from its `pin_duties` in the same way.
 
     **`live` is None when nothing is running, and that is now a picture rather
     than a refusal.** It used to mean `present: False` -- draw nothing -- and
@@ -1160,6 +1174,7 @@ def pad_view(board: str, description: types.ModuleType | None,
                 "y": pad.y,
                 "group": pad.group,
                 "state": live.get(name, "unknown"),
+                "duty": duties.get(name),
             })
     # Pins the board can answer for that the pad map has nowhere to put. Listed
     # after the placed ones so a caller can render them in order and stop.
@@ -1171,6 +1186,7 @@ def pad_view(board: str, description: types.ModuleType | None,
                 "modelled": True,
                 "x": None, "y": None,
                 "group": "on-board", "state": live[name],
+                "duty": duties.get(name),
             })
 
     return {
@@ -1253,7 +1269,8 @@ def pin_view(runtime: Runtime, cpu: Core, board: str) -> dict[str, object]:
     # nothing more -- the answer a board with no module gets. So the coalesce
     # changes no word on the page. What it keeps is `read_levels` true for a
     # board that is running, which is the fact that field states.
-    return pad_view(board, runtime.description, pin_levels(runtime, cpu) or {})
+    return pad_view(board, runtime.description, pin_levels(runtime, cpu) or {},
+                    pin_duties(runtime, cpu))
 
 
 #: How many instructions a listing carries. Enough to fill the pane without
@@ -1953,8 +1970,9 @@ class BoardSession:
                     "note": faulted("uart", "reading the UART's output", error)}
         try:
             pins = pin_levels(self.runtime, self.cpu)
+            duties = pin_duties(self.runtime, self.cpu)
         except host as error:
-            pins = None
+            pins, duties = None, {}
             faulted("pins", "reading the pin levels", error)
         if view is None:
             listing = {"present": False, "lines": [],
@@ -1999,6 +2017,7 @@ class BoardSession:
             # geometry comes once from `/api/board/pins`; see `pin_levels` for
             # why the two are not one call.
             "pins": pins,
+            "duties": duties,
             # Around the program counter rather than the load address: what a
             # debugger shows is where execution *is*, and after a run that is
             # nowhere near where the image started.
```

**Note 2026-12-24:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket's blocker is not named. The only unchecked milestone (the state-poll test) now has a matching test and code in the diff, but the diff has no commit sha, and the text is cut off at the rebase milestone ([…]), so it can't be confirmed whether the change has landed or what it is waiting on. The sweep rechecks it on 2026-12-31; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2026-12-25:** OH-485 landed (f6c20709) and changes what this ticket's waiting patch meets: levels() in webui/static/board3d-panel.js takes no arguments now and reads /api/board/state itself, painting only when state.board is the drawn board. So passing state.duties to it from emulator.js has no effect; the panel takes duties from the state it reads, and the patch only needs the server to send them. A test that asserts levels(pins, devices, duties) must assert the new signature. Read in the patch, which was not run on this.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: it waits on a step MOI can take itself: Drop the emulator.js change, update the test_board3d.py assertion to levels() with no arguments as OH-485 defines it, and run python -m pytest tests/webui/test_board3d.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken after the sweep reopened it. The sweep's step does not finish it: the assertion in tests/webui/test_board3d.py is already right on master, and what is missing is in webui/api.py, which OH-161 (P1, in-progress) claims. So the old patch is replaced above by one without the emulator.js and test_board3d.py hunks. An opus architect approved it. Checked with it applied to 8d2f39dd: the whole suite passes (3598 passed, 825 skipped, 6 xfailed) and no row of tools/checkall.py fails; check_layering, check_board_contract and check_part_schemas say SKIPPED, having no PICSimLab source here. With master's webui/api.py the new test fails with KeyError 'duties'. In Chromium against a throwaway server, a compiled sketch's analogWrite(6, 128) gives the row `~6 PD6 PWM 129/256 (50.4%)`. On `oh-437-over-471`, the pin-view, state-fault, bench-drive and PWM tests pass except test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it, which fails on OH-471's branch without this change too, as that ticket says.

**Note 2026-12-25:** Waits for OH-161 to be done or to release webui/api.py, or for the owner to lend that file. Nothing else is left to write. The branch is `oh-437-owner` at 9373023a. Files: webui/api.py and tests/avr/test_pwm.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/api.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
