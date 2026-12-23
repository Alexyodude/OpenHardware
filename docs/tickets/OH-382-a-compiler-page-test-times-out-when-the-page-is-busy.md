---
id: OH-382
title: 'A compiler page test times out when the page is busy: its zero-budget build
  can finish before the budget''s timer runs'
status: done
priority: P1
created: '2026-12-24'
---

Filed from MOI-2551. Pages run 51378007260 (master 471804a, started by hand on 2026-12-23) got through 'Build the site' and stopped in 'Check the built site' with 105 passed, 1 error and 1 failed. The error is OH-380's. The failure is this ticket: `tests/webui/test_compiler_page.py::test_after_a_build_runs_out_of_time_the_next_press_builds_in_a_new_compiler` waited 300 s for "Did not compile" and timed out on its first press.

The fault is in the test, not the page. It serves a plan with `budget_seconds` 0 and expects the build to run out of time, but `compile.js` starts that timer only when the page handles the Worker's `running` message. If the page is busy until the Worker has finished, about 0.2 s for this sketch, `built` is handled first and clears the timer. The page then says "bytes on Arduino Uno", which is right, and "Did not compile" never comes.

Measured on 2026-12-24 with a built site, Playwright 1.64.0 and Chromium 1248, the page's thread held in 700 ms stretches from the press on:

- The zero-budget build ended "2402 bytes on Arduino Uno" 10 times of 10. With the thread left alone it ended "Did not compile" 30 times of 30.
- The two zero-budget tests as they are: in three runs of the pair, this one timed out twice as in CI. In the third it was `test_a_build_past_its_time_budget_fails_in_the_servers_words` that failed, naming avr-ld and not cc1plus as the late tool. So both have the fault.
- That CI's page was busy is inferred: its log does not say what the page showed. The comment on LAUNCH_ARGS says software WebGL starves the tab.

The change: serve a cc1plus that never ends, so only the budget can end the build. It blocks the Worker as the real tool does, so the page still has to terminate it. This patch was run on a scratch copy of master and is not landed, because OH-244 claims the file:

```diff
diff --git a/tests/webui/test_compiler_page.py b/tests/webui/test_compiler_page.py
index f3ca82a..08a0800 100644
--- a/tests/webui/test_compiler_page.py
+++ b/tests/webui/test_compiler_page.py
@@ -469,10 +469,11 @@ def _when_the_compiler_fetches_settle(page) -> None:
     page.wait_for_timeout(1000)
 
 
-def _serve_plan(page, change) -> None:
-    """plan.json as `change` leaves it, with manifest.json's record of it
-    changed to match, so it passes the check that it is the plan the manifest
-    names and reaches build.js."""
+def _serve_plan(page, change, cc1plus: bytes | None = None) -> None:
+    """plan.json as `change` leaves it, and `cc1plus` as the AVR compiler's
+    script if given, with manifest.json's record of each changed to match, so
+    they pass the check that they are the files the manifest names and reach
+    build.js."""
     plan = json.loads((SITE / "compiler" / "plan.json").read_text(encoding="utf-8"))
     change(plan)
     body = json.dumps(plan).encode()
@@ -480,10 +481,23 @@ def _serve_plan(page, change) -> None:
     manifest["files"]["plan.json"] = [len(body), hashlib.sha256(body).hexdigest()]
     page.context.route("**/compiler/plan.json", lambda route: route.fulfill(
         body=body, content_type="application/json"))
+    if cc1plus is not None:
+        path = "avr/tools/cc1plus.mjs"
+        manifest["files"][path] = [len(cc1plus), hashlib.sha256(cc1plus).hexdigest()]
+        page.context.route(f"**/compiler/{path}", lambda route: route.fulfill(
+            body=cc1plus, content_type="text/javascript"))
     page.context.route("**/compiler/manifest.json", lambda route: route.fulfill(
         body=json.dumps(manifest), content_type="application/json"))
 
 
+def _serve_a_build_that_runs_out_of_time(page) -> None:
+    """A plan with no time in it, and a cc1plus that never ends. With the real
+    one the Worker can finish the whole build before a busy page's timer runs,
+    and the page then rightly shows it built."""
+    _serve_plan(page, lambda plan: plan.update(budget_seconds=0),
+                cc1plus=b"export default () => { for (;;); };")
+
+
 def test_a_compiler_file_altered_on_the_way_is_refused_naming_both_hashes(fresh, served):
     path = "avr/tools/avr-as.mjs"
     altered = (SITE / "compiler" / path).read_bytes() + b"//"
@@ -547,7 +561,7 @@ def test_a_manifest_of_another_format_is_refused_before_its_shape_is_read(fresh,
 
 
 def test_a_build_past_its_time_budget_fails_in_the_servers_words(fresh, served):
-    _serve_plan(fresh, lambda plan: plan.update(budget_seconds=0))
+    _serve_a_build_that_runs_out_of_time(fresh)
     _open(fresh, served)
     _press(fresh, FAILED)
     assert "the build ran out of its 0 s budget while running cc1plus" in fresh.text_content(
@@ -557,11 +571,10 @@ def test_a_build_past_its_time_budget_fails_in_the_servers_words(fresh, served):
 def test_after_a_build_runs_out_of_time_the_next_press_builds_in_a_new_compiler(fresh, served):
     # The compiler that ran out holds the plan with no time in it; only a new
     # one, which asks for the plan again, can build.
-    _serve_plan(fresh, lambda plan: plan.update(budget_seconds=0))
+    _serve_a_build_that_runs_out_of_time(fresh)
     _open(fresh, served)
     _press(fresh, FAILED)
-    fresh.context.unroute("**/compiler/plan.json")
-    fresh.context.unroute("**/compiler/manifest.json")
+    fresh.context.unroute_all()
     assert _press(fresh, BUILT).endswith("bytes on Arduino Uno, entered at 0x00000000. Press Run.")
 
 
```

With it, both tests pass with the page left alone and with it held. Both fail when `compile.js` never starts its timer, and the next-press test fails when the old Worker is kept after a timeout.

This waits on OH-244, which is open and claims `tests/webui/test_compiler_page.py`. The file is named here and not in `touches`, because two open tickets may not claim one file: OH-244 lends it, or takes the patch itself. OH-380 is one line in the same file, so land the two together. The v0.1.0 tag waits for this as it does for OH-380: the release runs this test before it publishes.

Done when: both tests pass with the page's thread held and without, and both fail with the budget timer taken out of `compile.js`.

**Note 2026-12-24:** Fixed under OH-244 with a cc1plus that never ends, as proposed here; found separately the same day. Checked: both tests pass with the page's thread held for 15 s and without, and both fail with the budget timer taken out of the built compile.js.
