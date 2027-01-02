---
id: OH-546
title: A part with three legs and one wired is told wiper and b is in mid-air
status: blocked
priority: P2
owner: worker/oh-546
created: '2026-12-25'
---

Found in OH-524. `analyse` in webui/static/circuit.js ends the reason of a part with one leg wired with "is in mid-air", however many legs it names. Run under node on master with a part whose terminals are a, wiper and b and only a wired: "only its a is wired, so no current can return — wiper and b is in mid-air". With two legs or more in mid-air it should say "are". Done when a test in tests/webui/test_circuit.py gives a part with three legs and one wired, reads "wiper and b are in mid-air", and fails on the code before, while a part with two legs still reads "is in mid-air". Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` told of a part with three legs and one wired says "wiper and lead B are in mid-air", in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A part with two legs and one wired still reads "is in mid-air", and a test holds it
- [x] On random benches solved by the code before and after, the only reports that differ are parts with two legs or more in mid-air, and only by "is" becoming "are"
- [x] The change applies over each end of the circuit.js queue, and tests/webui/test_circuit.py fails nothing there that it does not already fail
- [x] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where master does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 and OH-536 claim its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. OH-161 claims `webui/static/circuit.js` and OH-536 claims `tests/webui/test_circuit.py`, so this ticket is `blocked` and claims nothing.

- **What it does:** the sentence says "are in mid-air" where it names more than one leg, and "is" where it names one.
- **The tests:** the trimmer with one leg wired now reads "wiper and lead B are in mid-air", and fails on the code before. The LED with one leg wired is held to "cathode is in mid-air".
- **It needs none of the other waiting patches**, and can go in before or after any of them.

### What was run

- **Random benches:** 60,000, solved by the code before and after. 25,495 sentences changed, each only from "is" to "are" on a part with two legs or more in mid-air. Nothing else in any report changed.
- **Over the waiting patches:** it merges without conflict over all 129 different versions of the two files on the local branches. `test_circuit.py` was run on 69 of them, the later end of the queue (OH-481, 492, 493, 504, 510, 515, 518, 521, 522, 524, 527, 529, 531, 543 and 550), and passed on every one.
- **Every test suite** passes on the change over master at 48edec85: 2,646 tests. 438 more were skipped for tools, vendor files or a built site that the scratch clone does not have. The rows of `tools/checkall.py` were run one by one and pass, but for three SKIPPED for want of a PICSimLab source checkout (layering, the board contract, part schemas), and the claim check, which says only that OH-161 and OH-536 claim the two files.
- **A reviewer** who did not write the change (sonnet) approved it. It found no code in `webui/` that matches on this sentence.
- **Not run:** the page was not looked at in a browser.

### To land it

1. Check that OH-161 and OH-536 no longer claim the files, then `python tools/tickets.py set OH-546 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. `git cherry-pick oh-546-owner` (b1b72f62, a local branch). If the branch is gone, take the patch out of this file and `git apply --3way` it.
3. Run `tests/webui/test_circuit.py`, the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..71c3625d 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -250,8 +250,7 @@ def test_an_led_with_one_leg_in_mid_air_does_not_light(tmp_path):
     """)
     assert got["drive"] == "off"
     assert got["amps"] is None
-    assert "mid-air" in got["reason"]
-    assert "cathode" in got["reason"]
+    assert got["reason"].endswith("cathode is in mid-air")
 
 
 def test_an_led_wired_to_ground_conducts(tmp_path):
@@ -1673,15 +1672,15 @@ def test_a_pot_wired_to_the_wiper_and_one_end_uses_that_half_alone(tmp_path):
 
 
 def test_a_potentiometer_with_one_leg_wired_names_the_two_in_mid_air(tmp_path):
-    """The mid-air sentence was already N-terminal-shaped -- it lists every
-    unwired name -- and this is the test that keeps it so."""
+    """The mid-air sentence lists every unwired name, and says "are" of more
+    than one (OH-546)."""
     got = run(tmp_path, bench("""[
         {pad: "13", part: 0, terminal: "lead A"},
     ]""", parts="[POT]") + """
         console.log(JSON.stringify({part: report.parts[0]}));
     """)
     assert got["part"]["drive"] == "off"
-    assert "wiper and lead B is in mid-air" in got["part"]["reason"]
+    assert got["part"]["reason"].endswith("wiper and lead B are in mid-air")
 
 
 # --- a wire whose ends are both part terminals (OH-116) ----------------------
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..06b06daa 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -710,9 +710,10 @@ export function analyse(bench) {
     }
     if (reaching.length < 2) {
       entry.drive = "off";
+      const loose = names.filter((n) => n !== reaching[0]);
       entry.reason = `only its ${reaching[0]} is wired, so no current can ` +
-                     `return — ${names.filter((n) => n !== reaching[0]).join(" and ")} ` +
-                     `is in mid-air`;
+                     `return — ${loose.join(" and ")} ` +
+                     `${loose.length > 1 ? "are" : "is"} in mid-air`;
       // Counted for `JUNCTION_NOTE` below: a part with one leg wired beside
       // another part is what somebody trying to build a series circuit has in
       // front of them. See OH-84.
```

**Note 2026-12-25:** Skipped in a batch of small tickets (2026-12-25) and set P2: the fix needs webui/static/circuit.js, which OH-161 (in progress) claims, and its test needs tests/webui/test_circuit.py, which OH-536 (in progress) claims. Nothing was changed. It waits for both to be done.

**Note 2026-12-25:** The fix changes an assertion that already exists: tests/webui/test_circuit.py:1684 expects "wiper and lead B is in mid-air".

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Waits for OH-161 to give back webui/static/circuit.js and for OH-536 to give back tests/webui/test_circuit.py, and for nothing else. The local branch is oh-546-owner at b1b72f62, on master.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
