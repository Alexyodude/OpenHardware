---
id: OH-401
title: One dropped download fails the whole build in the tab
status: done
priority: P2
owner: site-models
created: '2026-12-24'
touches:
- tests/webui/test_compiler_page.py
---

webui/static/compiler/worker.js, fetchBytes: a compiler file whose fetch rejects ends the build with 'the compiler in this tab failed: Failed to fetch', though the file is there and pressing Build again succeeds. Seen twice on 2026-12-24 in local runs of the SAMD21 browser tests, over loopback; a visitor fetching tens of megabytes over a real network can meet it too. Wanted: try a fetch that rejects once more before failing, and name the file in the error if both fail; an HTTP error status is still reported at once. Waits for OH-244, which holds the file, so this claims no path yet.

## Milestones

- [x] 1. In Chromium, a build in which one compiler file's fetch is dropped once ends in "bytes on Arduino Uno": the test fails on master's worker.js and passes with the fix.
- [x] 2. A file whose fetch is dropped twice fails the build with an error naming that file, and is asked for twice and no more.
- [x] 3. A connection that closes partway through a file's body is tried again too, against a real loopback server.
- [x] 4. An HTTP error status is still reported at once: that file is asked for once.
- [x] 5. The rest of tests/webui/test_compiler_page.py and every row of tools/checkall.py are as on master with the fix, but for the claim check on the files OH-244 holds.
- [x] 6. The change is on origin/master, once OH-244 lets go of worker.js and test_compiler_page.py, and the tests pass there. Until then the ticket carries it as a patch that applies to origin/master.

**Note 2026-12-24:** Taken. OH-244 (in progress) still claims webui/static/compiler/** and tests/webui/test_compiler_page.py, so neither is claimed or edited here. The fix is built and tested in a scratch clone and goes into this ticket as a patch.

**Note 2026-12-24:** Milestones 1 to 4, in Chromium against a built site: with the
patch the four new tests pass. On master's `worker.js` three fail with "the
compiler in this tab failed: Failed to fetch", and the HTTP-status one passes, as
it should. Trying an HTTP error again fails that test alone, and leaving the body's
read outside the retry fails the partway test alone.

**Note 2026-12-24:** Milestone 5: `tests/webui/test_compiler_page.py` passes whole
with the patch, 43 passed and none skipped. The rows of `checkall` were run one by
one in a clone: none failed. The three that need PICSimLab's source skipped there,
and so did the pytest cases that need a built site, a browser or that source.

**Note 2026-12-24:** Landing came back: the fix is in `webui/static/compiler/worker.js`
and its tests are in `tests/webui/test_compiler_page.py`, and OH-244 (in progress)
claims both, so the claim check refuses them under this ticket. The commit is below
as a patch, and applying it to master ca92294b gave exactly the tested files.

## To land it

1. When OH-244 no longer claims `webui/static/compiler/**` and
   `tests/webui/test_compiler_page.py`, `start` this ticket, which leaves it
   `blocked`, and then run `python tools/tickets.py set OH-401 --status
   in-progress --touch webui/static/compiler/worker.js
   tests/webui/test_compiler_page.py`.
2. Apply the patch below from the repository root with `git apply -3`.
3. Run `python tools/build_core.py` and `python tools/build_site.py`. The page
   tests read the built copy of `worker.js` in `build/site`, not the source.
4. Run `pytest -rs tests/webui/test_compiler_page.py` and check that nothing is
   skipped: without the built site, or the Chromium that Playwright wants, these
   tests skip rather than fail. Then run `python tools/checkall.py`.
5. Commit and push, tick milestone 6, and set the ticket done.

## The patch

```diff
diff --git a/tests/webui/test_compiler_page.py b/tests/webui/test_compiler_page.py
index 45028dad..03dc730a 100644
--- a/tests/webui/test_compiler_page.py
+++ b/tests/webui/test_compiler_page.py
@@ -25,6 +25,7 @@ site: `python tools/build_site.py`, which builds the compiler into it.
 
 from __future__ import annotations
 
+import contextlib
 import functools
 import hashlib
 import http.server
@@ -108,18 +109,27 @@ class _Server(http.server.ThreadingHTTPServer):
     request_queue_size = 64
 
 
+@contextlib.contextmanager
+def _serving(handler):
+    """The site's URL on a loopback port of its own, answered by `handler`."""
+    server = _Server(("127.0.0.1", 0), functools.partial(handler, directory=str(SITE.parent)))
+    thread = threading.Thread(target=server.serve_forever, daemon=True)
+    thread.start()
+    try:
+        yield f"http://127.0.0.1:{server.server_address[1]}/{SITE.name}/"
+    finally:
+        server.shutdown()
+        server.server_close()
+
+
 @pytest.fixture(scope="module")
 def served() -> str:
     """The site on a loopback port, as files and nothing else, from a folder
     as GitHub Pages serves it (OH-240)."""
     if not (SITE / "compiler" / "manifest.json").is_file():
         pytest.skip(f"no site with a compiler at {SITE}: python tools/build_site.py")
-    server = _Server(("127.0.0.1", 0), functools.partial(_Quiet, directory=str(SITE.parent)))
-    thread = threading.Thread(target=server.serve_forever, daemon=True)
-    thread.start()
-    yield f"http://127.0.0.1:{server.server_address[1]}/{SITE.name}/"
-    server.shutdown()
-    server.server_close()
+    with _serving(_Quiet) as url:
+        yield url
 
 
 #: Headless Chromium draws WebGL in software unless told it may use the GPU,
@@ -524,6 +534,74 @@ def test_a_failed_manifest_fetch_is_tried_again_on_the_next_press(fresh, served)
     assert _press(fresh, BUILT).endswith("bytes on Arduino Uno, entered at 0x00000000. Press Run.")
 
 
+def _asked_for(page, path: str) -> int:
+    return sum(url.endswith(f"/compiler/{path}") for url in page.asked)
+
+
+def test_a_compiler_file_whose_fetch_is_dropped_once_is_fetched_again(fresh, served):
+    answers: list[str] = []
+
+    # Not `times=1`: that takes the route away while the second fetch is on its
+    # way, and Playwright may then never report it.
+    def drops_the_first(route) -> None:
+        answers.append("whole" if answers else "dropped")
+        if answers == ["dropped"]:
+            route.abort()
+        else:
+            route.continue_()
+
+    fresh.context.route("**/compiler/avr/tools/avr-as.mjs", drops_the_first)
+    _open(fresh, served)
+    assert "bytes on" in _press(fresh, ENDED)
+    assert answers == ["dropped", "whole"]
+
+
+def test_a_compiler_file_whose_fetch_is_dropped_twice_fails_the_build_by_name(fresh, served):
+    path = "avr/tools/avr-as.mjs"
+    fresh.context.route(f"**/compiler/{path}", lambda route: route.abort())
+    _open(fresh, served)
+    assert _press(fresh, ENDED) == (f"the compiler in this tab failed: compiler/{path} could "
+                                    "not be fetched, tried twice: Failed to fetch")
+    assert _asked_for(fresh, path) == 2
+
+
+def test_a_compiler_file_answered_with_an_http_error_is_not_asked_for_again(fresh, served):
+    path = "avr/tools/avr-as.mjs"
+    fresh.context.route(f"**/compiler/{path}",
+                        lambda route: route.fulfill(status=503, body="busy"))
+    _open(fresh, served)
+    assert _press(fresh, ENDED) == (
+        f"the compiler in this tab failed: compiler/{path} answered HTTP 503")
+    assert _asked_for(fresh, path) == 1
+
+
+def test_a_connection_that_closes_partway_through_a_compiler_file_is_tried_again(fresh, served):
+    """Through a server of its own: no route handler can break off a body."""
+    path = "avr/tools/avr-as.mjs"
+    answers: list[str] = []
+
+    class Closes(_Quiet):
+        def do_GET(self) -> None:
+            if not self.path.endswith(f"/compiler/{path}"):
+                super().do_GET()
+                return
+            answers.append("cut" if not answers else "whole")
+            if answers[-1] == "whole":
+                super().do_GET()
+                return
+            body = (SITE / "compiler" / path).read_bytes()
+            self.send_response(200)
+            self.send_header("Content-Type", "text/javascript")
+            self.send_header("Content-Length", str(len(body)))
+            self.end_headers()
+            self.wfile.write(body[:len(body) // 2])
+
+    with _serving(Closes) as url:
+        _open(fresh, url)
+        assert "bytes on" in _press(fresh, ENDED)
+    assert answers == ["cut", "whole"]
+
+
 def test_a_plan_from_another_build_than_the_manifest_is_refused(fresh, served):
     other = (SITE / "compiler" / "plan.json").read_bytes() + b"\n"
     fresh.context.route("**/compiler/plan.json", lambda route: route.fulfill(
diff --git a/webui/static/compiler/worker.js b/webui/static/compiler/worker.js
index 31712c2c..349eec03 100644
--- a/webui/static/compiler/worker.js
+++ b/webui/static/compiler/worker.js
@@ -55,10 +55,23 @@ async function sha256(bytes) {
   return Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("");
 }
 
-async function fetchBytes(path) {
-  const response = await fetch(new URL(path, HERE), { cache: "no-cache" });
+/**
+ * The bytes of compiler/`path`, asked for once more if the connection drops,
+ * before the answer or partway through it. An HTTP error status is an answer,
+ * and is reported at once.
+ */
+async function fetchBytes(path, retry = true) {
+  let response;
+  let bytes;
+  try {
+    response = await fetch(new URL(path, HERE), { cache: "no-cache" });
+    if (response.ok) bytes = await response.arrayBuffer();
+  } catch (error) {
+    if (retry) return fetchBytes(path, false);
+    throw new Error(`compiler/${path} could not be fetched, tried twice: ${error.message}`);
+  }
   if (!response.ok) throw new Error(`compiler/${path} answered HTTP ${response.status}`);
-  return new Uint8Array(await response.arrayBuffer());
+  return new Uint8Array(bytes);
 }
 
 /** Whether `bytes` are the file manifest.json says `path` is; and if not, why not. */
```

**Note 2026-12-24:** Landed as f3d9ce1 on 2026-12-24 with the site built from it on Linux: test_compiler_page.py 43 passed, nothing skipped; the other hosted-page files 74 passed, 3 skipped for want of 3D models. It reaches visitors with the release after 0.1.1.
