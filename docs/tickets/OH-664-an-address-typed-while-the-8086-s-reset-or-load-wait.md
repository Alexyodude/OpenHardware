---
id: OH-664
title: An address typed while the 8086's Reset or Load waits is overwritten or clears
  its refusal
status: open
priority: P2
owner: worker/oh-664
created: '2026-12-26'
---

Found by OH-658's critic by reading, and reproduced on 2026-12-26 with the probe of tests/webui/test_run_loops.py. Both happen with and without OH-658's patch, over OH-650's.

Since OH-650 the 8086's Reset and Load wait for every press before them. A change of the memory address (`#at` in webui/static/emulator.js) does not wait for a Reset or a Load that is out, and OH-658 left that so on purpose: its patch is for Step only. Two things follow.

1. Run, Load, then type an address while the run's burst is out. When the Load is answered, it writes its own sample's address over the one typed. Shown: 300 typed, 0200 in the box after the Load.
2. Run, Reset, the burst answered, then type an address while the run's last state is out. The Reset is refused and its reason written; then the address's own state is answered, drawn, and clears the reason. Shown: the detail line reads "reset refused", then nothing.

OH-663 is another way to lose a reason: there the Step or the address is what is refused, and an ended run's redraw clears it. One change may mend both.

Each takes both presses within one burst or one redraw, which is milliseconds on this server.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-658. No claim is made here, because the claim check allows a file one open ticket. Not tried: having the address wait for the last Reset or Load that is out, as Step does in OH-658's patch, but still drawn if that was refused, and without clearing the reason.

Done when a test plays both and finds the typed address kept and the refusal's reason still shown, and fails without the fix.

**Note 2026-12-26:** Skipped by batch-oh-661 and set open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). The address's change handler and the Reset and Load it races are in that file. No claim is made and nothing is written for it. It still goes in after OH-658, as the body says.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-658-owner, which holds the earlier patches waiting for the same file.

## Milestones

- [x] 1. A test presses Run and then Load, types an address while the burst is out, and finds that address in the box and asked for after the Load. It fails without the fix.
- [x] 2. A test presses Run and then Reset, types an address and has the Reset refused before the address's state is answered, and finds the reason still on the detail line. The same for a refused Load. Both fail without the fix.
- [x] 3. Tests find that a Load with no address typed since still shows its own sample's address, and that an address typed once the reason is shown clears it.
- [x] 4. In a real Chromium on the served page, both cases end right, and do not without the fix.
- [x] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 6. The other patches waiting for the same file still go on over it, or their conflicts are named in this ticket.
- [x] 7. An opus reviewer who did not write it approves the change.

## The fix

- A Load writes its sample's address only if no address was typed since it was pressed. The page's own first load counts from when the page opened, so an address typed before the programs arrive is kept too.
- A Reset or a Load that is refused counts as the page's next question, so the state of an address typed while it was out is drawn but leaves the reason on the detail line. An address typed after that clears it, as any press that is taken does.

The address does not wait for the Reset or the Load, which is what the body above suggests trying: it is still asked for and drawn at once.

### What was checked

All over OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650, OH-652 and OH-658.

- tests/webui/test_run_loops.py: 12 passed, 4 of them new. With the page as it was, the tests for each of the two faults fail. The test of an address typed before the programs arrive fails when only that part is taken out.
- Mutations: 12, all caught by test_run_loops.py.
- Real Chromium on the served page. Run, Load, 0300 typed: 0300 in the box and asked for, where it was 0200 without the fix. A plain Load after it shows 0200. A refused Reset, and a refused Load, keep their reason when the typed address is answered, where it went blank without the fix, and a later address clears it.
- The whole of tests/webui: 1162 passed, 353 skipped, 9 expected failures, none failed. OH-658 measured 1158, 353 and 9 without this commit. The skips are for tools and builds this copy does not have.
- check_deltas, check_banned_symbols, check_licenses, check_board_claims and check_facts pass. check_layering, check_board_contract and check_part_schemas skip, having no PICSimLab source here.
- An opus reviewer who did not write it approved 196bc523. They played 3000 random orders of presses: none wrong with the fix. Without it, 169 of the first 1500 were wrong, and 355 of the other 1500, in which the programs arrive late.

### What it does not cover

- An address still being typed, not yet entered, when a Load is answered: the Load writes over it, as before.
- Two faults found on the way, there without this change too, have their own tickets: OH-666 and OH-667.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650, OH-652 and OH-658. The branch holds all of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-664 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-664-owner`, 196bc523, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

How it goes with the other waiting patches, each put on after this one, with test_run_loops.py and test_refused_state_load.py passing:

- **OH-653** (`oh-658-over-653`), OH-653 with OH-661 (d52b5d77), OH-655 (`oh-655-over-650`), OH-657, OH-455's two commits, OH-471's emulator.js part and OH-591's patch go on without conflict.
- **OH-656** conflicts in the probe of test_run_loops.py only. The local branch `oh-656-over-664`, ca4d4e87, has it resolved by keeping both sides.
- **OH-659** conflicts in `loadSelected`. The local branch `oh-659-over-664`, 24f42b21, has it resolved: OH-659's choice of the sample after the wait, with this one's count of addresses before it.
- **OH-663** (2fe8e4b9 on 2026-12-26, still being worked), which stands on OH-657, conflicts in test_run_loops.py only. The local branch `oh-663-over-664`, f0857f94, has it resolved by keeping both sides, and three of OH-663's tests read the first two of the four values the probe now prints.
- **OH-651** conflicts in the same two files with and without this patch, and so does OH-662 (a370d69e, still being worked) over OH-656. Neither was resolved here, so OH-660 over OH-651 was not tried either.

## The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index 9c4d8d8c..21a8d7be 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -1,5 +1,6 @@
 # OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652), and
-# a Step pressed after Reset or Load goes after it (OH-658).
+# a Step pressed after Reset or Load goes after it (OH-658). An address typed while
+# either is out is kept, and leaves the reason it is refused for (OH-664).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -36,8 +37,10 @@ REPLACES = {"reset": "reset", "load": "load", "first load": "load"}
 #: that has been out longest. "hold" keeps the frames the page asks for from
 #: coming, and "frame" lets them come again. "first load" is the load the page does
 #: on its own when it opens. "refuse reset" and "refuse load" refuse the next one,
-#: and "hold load" has the next answered as a burst is. With ASKED it prints
-#: instead what each move had the page ask of the 8086, and the detail line.
+#: and "hold load" has the next answered as a burst is, as "hold state" has the next
+#: redraw's state. "at 300" types that address. With ASKED it prints instead what
+#: each move had the page ask of the 8086, the detail line, the address in the box,
+#: and the one last asked for.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
@@ -69,6 +72,8 @@ const out = [];
 let held = null;
 const refused = new Set();
 let holdLoad = false;
+let holdState = false;
+let askedAt = null;
 const unless = (name) => () => {
   if (refused.delete(name)) throw new Error(`${name} refused`);
   return {};
@@ -76,7 +81,8 @@ const unless = (name) => () => {
 let asked = [];
 const routes = {
   "/api/samples": () => ({ samples: [
-    { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
+    { name: "a sample", hex: "40", watch: 512, listing: [] },
+    { name: "another", hex: "41", watch: 1024, listing: [] }] }),
   "/api/load": () => {
     if (!holdLoad) return unless("load")();
     holdLoad = false;
@@ -86,9 +92,17 @@ const routes = {
   "/api/step": () => ({}),
   "/api/run": () => new Promise((answer, refuse) => out.push({
     answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
-  "/api/state": () => ({ status: "running", steps: 0, detail: "",
-    registers: { ...registers }, flags: {}, disassembly: [],
-    memory: { address: 512, bytes: [] } }),
+  "/api/state": (query) => {
+    const state = { status: "running", steps: 0, detail: "",
+      registers: { ...registers }, flags: {}, disassembly: [],
+      memory: { address: 512, bytes: [] } };
+    // A Step asks for one byte first, which draws nothing.
+    if (query.get("len") === "1") return state;
+    askedAt = Number(query.get("at")).toString(16);
+    if (!holdState) return state;
+    holdState = false;
+    return new Promise((answer) => out.push({ answer: () => answer(state) }));
+  },
 };
 
 const source = readFileSync(SCRIPT, "utf-8");
@@ -103,7 +117,7 @@ const page = vm.createContext({
     const work = /^\/api\/(load|reset|step|run)$/.exec(url);
     if (work) asked.push(work[1]);
     if (!route) return { ok: false, status: 404, json: async () => ({}) };
-    const body = await route();
+    const body = await route(new URLSearchParams(url.split("?")[1]));
     return { ok: true, status: 200, json: async () => body };
   },
 });
@@ -121,6 +135,9 @@ const move = (name) => {
   else if (["stop", "reset", "load", "step"].includes(name)) $(name).click();
   else if (name === "first load") vm.runInContext(source.trim().split("\n").at(-1), page);
   else if (name === "hold load") holdLoad = true;
+  else if (name === "hold state") holdState = true;
+  else if (name.startsWith("pick ")) $("sample").value = name.slice(5);
+  else if (name.startsWith("at ")) { $("at").value = name.slice(3); $("at").handlers.change(); }
   else if (name.startsWith("refuse ")) refused.add(name.slice(7));
   else if (name === "address") { $("at").value = "512"; $("at").handlers.change(); }
   else keydown({ key: name, target: element(), preventDefault() {} });
@@ -133,7 +150,7 @@ const seen = [];
 for (const step of JSON.parse(MOVES)) {
   step.forEach(move);
   await quiet();
-  if (ASKED) seen.push([asked.splice(0), $("detail").textContent]);
+  if (ASKED) seen.push([asked.splice(0), $("detail").textContent, $("at").value, askedAt]);
   else seen.push([out.length, !$("stop").disabled, $("registers").children
     .filter((cell) => cell.classes.includes("moved")).length]);
 }
@@ -143,7 +160,8 @@ console.log(JSON.stringify(seen));
 
 def play(tmp_path, *steps: list[str], asked: bool = False) -> list:
     """What `PROBE` prints for each step: [bursts out, running, registers marked],
-    or with `asked` [what was asked of the 8086, the detail line]."""
+    or with `asked` [what was asked of the 8086, the detail line, the address in
+    the box, the address last asked for]."""
     node = shutil.which("node")
     if node is None:
         pytest.skip("no node on PATH; the run loop is the page's own JS")
@@ -176,14 +194,14 @@ def test_a_step_pressed_after_reset_or_load_goes_after_it(tmp_path):
     the Reset or Load, waiting for the run's burst, undid it."""
     for button, work in REPLACES.items():
         seen = play(tmp_path, ["click"], [button], ["step"], ["answer"], asked=True)
-        assert [asked for asked, _ in seen] == [["run"], [], [], [work, "step"]], (
+        assert [asked for asked, *_ in seen] == [["run"], [], [], [work, "step"]], (
             button, seen)
 
 
 def test_a_step_waits_for_a_load_that_outlasts_the_reset_before_it(tmp_path):
     seen = play(tmp_path, ["click"], ["hold load", "reset", "load"], ["answer"],
                 ["step"], ["answer"], asked=True)
-    assert [asked for asked, _ in seen] == [["run"], [], ["reset", "load"], [], ["step"]], seen
+    assert [asked for asked, *_ in seen] == [["run"], [], ["reset", "load"], [], ["step"]], seen
 
 
 def test_a_step_behind_a_refused_reset_or_load_is_not_taken(tmp_path):
@@ -192,16 +210,53 @@ def test_a_step_behind_a_refused_reset_or_load_is_not_taken(tmp_path):
     for button, work in REPLACES.items():
         seen = play(tmp_path, ["click"], [f"refuse {work}", button], ["step"],
                     ["answer"], ["step"], asked=True)
-        assert [asked for asked, _ in seen] == [["run"], [], [], [work], ["step"]], (
+        assert [asked for asked, *_ in seen] == [["run"], [], [], [work], ["step"]], (
             button, seen)
-        assert [detail for _, detail in seen[3:]] == [f"{work} refused", ""], (
+        assert [detail for _, detail, *_ in seen[3:]] == [f"{work} refused", ""], (
             button, seen)
 
 
 def test_a_step_pressed_during_a_run_goes_at_once(tmp_path):
     """It waits for no burst, only for a Reset or a Load."""
     seen = play(tmp_path, ["click"], ["step"], asked=True)
-    assert [asked for asked, _ in seen] == [["run"], ["step"]], seen
+    assert [asked for asked, *_ in seen] == [["run"], ["step"]], seen
+
+
+def test_an_address_typed_while_a_load_is_out_is_kept(tmp_path):
+    """Typed while the Load waits for a run's burst, or while the server has it.
+    A Load pressed after that shows its own sample's address, 0200."""
+    for button in ("load", "first load"):
+        for waits in ([["click"], [button]], [["hold load", button]]):
+            seen = play(tmp_path, *waits, ["at 300"], ["answer"], ["load"], asked=True)
+            assert [at for *_, at, _ in seen[-3:]] == ["300", "300", "0200"], (button, seen)
+            assert [at for *_, at in seen[-3:]] == ["300", "300", "200"], (button, seen)
+
+
+def test_an_address_typed_before_the_samples_arrive_is_kept(tmp_path):
+    """The page's own first load comes before every press."""
+    seen = play(tmp_path, ["first load", "at 300"], asked=True)
+    assert seen == [[["load"], "", "300", "300"]], seen
+
+
+def test_each_of_two_loads_keeps_only_an_address_typed_since_it(tmp_path):
+    seen = play(tmp_path, ["click"], ["load", "at 300", "load"], ["answer"], asked=True)
+    assert seen[-1] == [["load", "load"], "", "0200", "200"], seen
+    seen = play(tmp_path, ["click"], ["pick 1", "load", "pick 0", "load"], ["answer"],
+                asked=True)
+    assert seen[-1] == [["load", "load"], "", "0200", "200"], seen
+
+
+def test_an_address_typed_while_a_reset_or_load_waits_leaves_its_reason(tmp_path):
+    """Typed while the state a run ends on is out, and answered once the reason is
+    shown. One typed after that clears it, as any press that is taken does."""
+    for button, work in REPLACES.items():
+        seen = play(tmp_path, ["click"], [f"refuse {work}", button],
+                    ["hold state", "answer"], ["hold state", "answer"],
+                    ["hold state", "at 300"],
+                    ["answer"], ["answer"], ["at 400"], asked=True)
+        assert seen[5:] == [[[work], f"{work} refused", "300", "300"],
+                            [[], f"{work} refused", "300", "300"],
+                            [[], "", "400", "400"]], (button, seen)
 
 
 def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 461bc923..74c0f716 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -209,6 +209,9 @@ let running = false;
  *  stopped, and Run pressed again, before it had noticed (OH-652). */
 let runs = 0;
 let watching = 0x0200;
+/** How many addresses have been typed. One typed since a Load was pressed is kept
+ *  when that Load is answered (OH-664). */
+let typed = 0;
 
 //: Which machine owns the shared panes -- "i8086", or a loaded board's name
 //: (OH-137). The registers, flags, disassembly and memory panes are ONE set
@@ -221,7 +224,8 @@ let panes = "i8086";
  *  order, and one asked for before what is drawn may be a state the 8086 has
  *  left, or of an address no longer watched (OH-626). `latest` is the state
  *  drawn, and `refused` the question refused last, whose error the detail line
- *  has (OH-642). */
+ *  has (OH-642). A refused Reset or Load counts as the next question, so what was
+ *  asked while it was out leaves its error there (OH-664). */
 let asked = 0;
 let drawn = 0;
 let latest = null;
@@ -326,9 +330,20 @@ async function runContinuously() {
   }
 }
 
+/** Ask for a Reset or a Load. If it is refused, no state asked for before then
+ *  clears the reason. */
+async function askReplace(url, body) {
+  try {
+    await api(url, body);
+  } catch (error) {
+    refused = asked + 1;
+    throw error;
+  }
+}
+
 async function resetSample() {
   await pressed8086;
-  await api("/api/reset", {});
+  await askReplace("/api/reset", {});
   previous = null;
   await refresh();
 }
@@ -1477,14 +1492,17 @@ async function fillSamples() {
  *  before them all. */
 async function loadSelected(press = 0) {
   const sample = SAMPLES[Number($("sample").value)];
+  const before = press ? typed : 0;
   running = false;
   await pressed8086;
   // No origin: the server decides, and it puts programs clear of the
   // interrupt vector table. Naming one here overrode that -- and did it
   // with the very address the server had just been corrected away from.
-  await api("/api/load", { hex: sample.hex });
-  watching = sample.watch;
-  $("at").value = hex(watching, 4);
+  await askReplace("/api/load", { hex: sample.hex });
+  if (typed === before) {
+    watching = sample.watch;
+    $("at").value = hex(watching, 4);
+  }
   previous = null;
   if (press >= lastLoaded) {
     lastLoaded = press;
@@ -1596,6 +1614,7 @@ function wire() {
       $("memnote").textContent = "not an address";
       return;
     }
+    typed += 1;
     $("memnote").textContent = "";
     watching = parsed;
     press8086(refresh(false));
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-664-owner`, commit 196bc523, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-658. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.
