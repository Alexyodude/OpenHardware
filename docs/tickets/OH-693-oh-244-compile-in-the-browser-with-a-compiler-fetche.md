---
id: OH-693
title: 'OH-244: compile in the browser with a compiler fetched and cached on first
  build'
status: done
priority: P2
owner: worker/oh-693
created: '2026-12-29'
touches:
- webui/static/compiler/worker.js
- tests/webui/test_compiler_page.py
- docs/research/web-compile/README.md
---

A proposal from MOI's inbox:

What to build: Extend OH-244 so the static build's 'Build and run' compiles the sketch in the browser, loading an open-source WebAssembly compiler only when first needed. Start with one emulated board and measure it before covering others. Nothing is copied from the linked repository, which states no licence.

Steps, as the inbox proposed them:
- Step 1: Check what OH-244 already decides, and pick one emulated board whose target an open-source compiler can build for in WebAssembly
- Step 2: Check the candidate compiler's licence, download size and what it executes, reading it in an empty sandbox folder first
- Step 3: Write our own loader: fetch on first Build, show progress, cache in the browser, run in a Web Worker
- Step 4: Connect the compiled output to the emulated board's run path and show compiler errors in the editor
- Step 5: Test in the static build with no server, and record download size and first and repeat build times

Size: M (S is an afternoon, M a few days, L more).

## Outside code

Outside code is never installed, copied or run as-is. A worker first reads it in a sandbox (a new, empty folder, nothing in it executed), checks its licence and what it would execute and write, then rewrites only the idea in our own code: MOI's own copy of the approach, none of its code. This holds for any code the link shows or points to (MOI-1180).

## Where it came from

The link the owner shared: https://lnkd.in/p/ddJgwh6Y

What it says: Sergey Lyubka announces an STM32 IDE that runs in a browser: edit, build, flash and debug bare-metal CMSIS C on a Nucleo board with nothing to install, with code written by hand or by AI. A commenter says the first build downloads a 28 MB compiler. The linked repository (cpq/cpq.github.io) is a personal site with an stm32 folder, no README, no stated licence and 12 stars, and the IDE page could not be read without a browser, so how it works is unverified. Read: the post and 2 of the 7 links it points to (repo on github.com; article on another site). Not read: article on another site (almost no text without a browser (0 characters)); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name); article on another site (no tool on Wikidata by that name). Scouts (Haiku, reading only): 2 of 2 wrote a note: cpq/cpq.github.io (A GitHub repository with no README, whose top level holds 14 folders (bits, ble, books, bugs, css, ecc, history, js, quotes, stars, stm32, summaries, timeline,…); article on another site (An open-source electronics platform with boards such as UNO and Nano, the Arduino IDE, Arduino Cloud and kits for building projects, from beginner to pro.).

Why it matters: It matters mostly to OpenHardware, whose open P1 ticket OH-244 wants sketches to compile in the browser in the static build, and this post presents a working case of in-browser compiling for a microcontroller. haas-lab gets a smaller product idea, and nothing here is STM32 work the owner already has.

What it teaches each area it touches:
- OpenHardware: A static web page is presented as compiling microcontroller C in the browser, with the compiler fetched on first build (28 MB according to a commenter). This covers STM32 with bare CMSIS only and does not show that the toolchains OpenHardware's boards need will work the same way. Improvement: In OH-244, load the compiler only on the first Build, show the download's progress, cache it for later builds, and record its size and the first and repeat build times for one board.
- haas-lab: The author pitches a no-install browser IDE for workshops, hackathons and sharing sketches, which is an audience close to that of remote boards flashed from a browser. Improvement: If haas-lab lacks it, add a share link that opens the editor with a given sketch and board type preselected, so a workshop host can hand out one URL.

Filed from MOI's inbox (item my87zvaz-0b566e) when the owner pressed Approve.

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] 1. For each of the five steps, this ticket names the code or test that already does it, or what was missing.
- [x] 2. The Uno's download size and its first, second and after-reload build times are recorded from the published site, from a run in which no request left the site.
- [x] 3. The progress line moves while a single large file arrives: a browser test holds `cc1plus.wasm` at half and passes with the fix and fails without it.
- [x] 4. A file cut off partway and fetched again is counted once: a browser test passes with the fix and fails with the take-back removed.
- [x] 5. A reviewer who did not write it approves the change.
- [x] 6. The fix is on origin/master, or is in this ticket as a patch that applies to it, with the ticket it waits for named.

## What OH-244 already does

OH-244 had built nearly all of this before it was proposed. Only the progress line fell short.

1. **The board.** The Arduino Uno came first; the XIAO SAMD21 and the ESP32-C3, C5 and C6 boards also build in the tab. `python tools/build_compiler.py` writes the list the page reads, `compiler/boards.json`; `test_blink_builds_and_loads_on_the_uno_in_the_tab` in `tests/webui/test_compiler_page.py` holds the Uno.
2. **The compiler.** GCC 7.3.0 with Arduino's patch, compiled to WebAssembly by this repository from pinned sources, GPL-3.0-or-later, its source published beside it (PROVENANCE.md section 4). It runs in the tab's Web Worker and needs no server. Nothing was taken from cpq/cpq.github.io, and its code was not read.
3. **The loader.** `webui/static/compiler/worker.js` fetches on the first Build and not before, checks each file's sha256, and keeps the files in Cache Storage. It showed progress, but counted a file only once all of it had arrived. That is what the patch below fixes.
4. **The run path and errors.** `webui/static/inpage/compile.js` loads the result on the board, and `renderDiagnostics` in `webui/static/emulator.js` lists each compiler error as a link to its line in the sketch.
5. **The test with no server.** `tests/webui/test_compiler_page.py` runs the static site from a plain file server.

## Measured

https://sim.haas-lab.com/ on 2026-12-29, Blink on the Uno, headless Chromium with `--enable-gpu` on a Linux machine busy with other work, one run. No request left the site.

```text
download                 21,116,034 bytes in 131 files, before the host's brotli
first build              9.96 s, of which 7.5 s is the fetch
second build             0.15 s, nothing fetched
first after a reload     1.07 s, the compiler read from Cache Storage
```

A local copy of the site slowed to 10 Mbit/s, one run each:

```text
                         longest the line stood still while fetching     fetch
before the patch         9.2 s (at 3.9 MB), then 3.7 s (at 9.9 MB)       17.2 s
with the patch           0.33 s                                          17.6 s
```

With every compiler file sent gzipped, as a compressing host does, the count still ends at 21.1 MB of 21.1 MB.

## The patch

**It waits for OH-244 alone**, which claims all three files it changes: `webui/static/compiler/worker.js`, `tests/webui/test_compiler_page.py` and `docs/research/web-compile/README.md`. It is commit 63b93d0c on the local branch `oh-693-owner`, and the same diff is below. All 45 tests of `test_compiler_page.py` pass with it, and those of `test_site_build.py` and `test_trace_seams.py`.

**Note 2026-12-29:** Reviewed by an architect agent that did not write it, and approved. Its two wording findings are in: the comment on the share of `cc1plus.wasm`, and the test named in step 1. Waits for OH-244 to be done or to lend its three files. OH-244 has no session holding it, and its last notes name no unlanded work.

To land it once OH-244 is done or lends the files: claim the three files, `git apply --3way` the diff, build the site with `python tools/build_site.py`, and run `tests/webui/test_compiler_page.py`.

```diff
diff --git a/docs/research/web-compile/README.md b/docs/research/web-compile/README.md
index 8b47c98d..fecc38b1 100644
--- a/docs/research/web-compile/README.md
+++ b/docs/research/web-compile/README.md
@@ -52,6 +52,16 @@ Over a network, the fetch is the size over the bandwidth: 21.1 MB is about
 3.4 s at 50 Mbit/s and 17 s at 10 Mbit/s, or a quarter of that where the host
 compresses.
 
+**From the published site** (OH-693): https://sim.haas-lab.com/ as it was on
+2026-12-29, in headless Chromium with `--enable-gpu` on a Linux machine busy
+with other work, one run. No request left the site:
+
+```text
+first build, Blink                   10.0 s   21.1 MB in 131 files, fetched in 7.5 s
+  a second build                      0.2 s   nothing fetched
+  after a reload                      1.1 s   the compiler read from Cache Storage
+```
+
 **Verified in the page** (`tests/webui/test_compiler_page.py` holds each):
 
 ```text
diff --git a/tests/webui/test_compiler_page.py b/tests/webui/test_compiler_page.py
index 03dc730a..3b71f927 100644
--- a/tests/webui/test_compiler_page.py
+++ b/tests/webui/test_compiler_page.py
@@ -29,6 +29,7 @@ import contextlib
 import functools
 import hashlib
 import http.server
+import itertools
 import json
 import pathlib
 import threading
@@ -575,11 +576,20 @@ def test_a_compiler_file_answered_with_an_http_error_is_not_asked_for_again(fres
     assert _asked_for(fresh, path) == 1
 
 
-def test_a_connection_that_closes_partway_through_a_compiler_file_is_tried_again(fresh, served):
-    """Through a server of its own: no route handler can break off a body."""
-    path = "avr/tools/avr-as.mjs"
-    answers: list[str] = []
+def _send_half(handler: _Quiet, path: str) -> bytes:
+    """Answer with the first half of compiler/`path`; the half still owed."""
+    body = (SITE / "compiler" / path).read_bytes()
+    handler.send_response(200)
+    handler.send_header("Content-Type", handler.guess_type(path))
+    handler.send_header("Content-Length", str(len(body)))
+    handler.end_headers()
+    handler.wfile.write(body[:len(body) // 2])
+    return body[len(body) // 2:]
 
+
+def _cuts_the_first(path: str, answers: list[str]) -> type[_Quiet]:
+    """A server that breaks off compiler/`path` halfway the first time. One of
+    its own, because no route handler can break off a body."""
     class Closes(_Quiet):
         def do_GET(self) -> None:
             if not self.path.endswith(f"/compiler/{path}"):
@@ -588,18 +598,74 @@ def test_a_connection_that_closes_partway_through_a_compiler_file_is_tried_again
             answers.append("cut" if not answers else "whole")
             if answers[-1] == "whole":
                 super().do_GET()
+            else:
+                _send_half(self, path)
+    return Closes
+
+
+def test_a_connection_that_closes_partway_through_a_compiler_file_is_tried_again(fresh, served):
+    answers: list[str] = []
+    with _serving(_cuts_the_first("avr/tools/avr-as.mjs", answers)) as url:
+        _open(fresh, url)
+        assert "bytes on" in _press(fresh, ENDED)
+    assert answers == ["cut", "whole"]
+
+
+#: The largest file of the Uno's compiler, over half of what it fetches.
+LARGEST = "avr/tools/cc1plus.wasm"
+#: What the progress line says has arrived, in MB; -1 where it is not counting.
+ARRIVED = ("Number(/once: ([0-9.]+) MB of/.exec("
+           "document.getElementById('sketch-report').textContent)?.[1] ?? -1)")
+
+
+def _uno_megabytes(*, without: str | None = None) -> float:
+    manifest = _manifest()
+    return sum(manifest["files"][path][0] for path in manifest["chips"]["ATmega328P"]
+               if path != without) / 1e6
+
+
+def test_the_progress_line_moves_while_a_large_file_is_still_arriving(fresh, served):
+    """OH-693: the line counted whole files, so at 10 Mbit/s it stood still for
+    9 s of a 19 s first build."""
+    rest = threading.Event()
+
+    class Holds(_Quiet):
+        def do_GET(self) -> None:
+            if not self.path.endswith(f"/compiler/{LARGEST}"):
+                super().do_GET()
                 return
-            body = (SITE / "compiler" / path).read_bytes()
-            self.send_response(200)
-            self.send_header("Content-Type", "text/javascript")
-            self.send_header("Content-Length", str(len(body)))
-            self.end_headers()
-            self.wfile.write(body[:len(body) // 2])
-
-    with _serving(Closes) as url:
+            owed = _send_half(self, LARGEST)
+            rest.wait(BUILD_MS / 1000)
+            self.wfile.write(owed)
+
+    with _serving(Holds) as url:
+        try:
+            _open(fresh, url)
+            fresh.click("#sketch-build")
+            # Every other file, and some of the one that is held.
+            others = _uno_megabytes(without=LARGEST)
+            fresh.wait_for_function(f"{ARRIVED} > {others + 1}", timeout=BOOT_MS)
+        finally:
+            rest.set()
+        fresh.wait_for_function(ENDED, timeout=BUILD_MS)
+        assert "bytes on" in fresh.text_content("#sketch-report")
+
+
+def test_bytes_fetched_again_after_a_cut_are_counted_once(fresh, served):
+    answers: list[str] = []
+    with _serving(_cuts_the_first(LARGEST, answers)) as url:
         _open(fresh, url)
+        fresh.evaluate(f"""() => {{
+          window.arrived = [];
+          new MutationObserver(() => window.arrived.push({ARRIVED})).observe(
+            document.getElementById('sketch-report'), {{childList: true}});
+        }}""")
         assert "bytes on" in _press(fresh, ENDED)
     assert answers == ["cut", "whole"]
+    arrived = [megabytes for megabytes in fresh.evaluate("window.arrived") if megabytes >= 0]
+    assert max(arrived) == arrived[-1] == round(_uno_megabytes(), 1)
+    assert all(before != after for before, after in itertools.pairwise(arrived)), (
+        "the line was written again without changing")
 
 
 def test_a_plan_from_another_build_than_the_manifest_is_refused(fresh, served):
diff --git a/webui/static/compiler/worker.js b/webui/static/compiler/worker.js
index 3f2a6843..fa8e91a3 100644
--- a/webui/static/compiler/worker.js
+++ b/webui/static/compiler/worker.js
@@ -64,15 +64,28 @@ async function sha256(bytes) {
  * The bytes of compiler/`path`, asked for once more if the connection drops,
  * before the answer or partway through it. An HTTP error status is an answer,
  * and is reported at once.
+ *
+ * `arrived` is told the length of each piece as it comes, for the progress
+ * line, and less than nothing for what a dropped connection makes it ask for
+ * again.
  */
-async function fetchBytes(path, retry = true) {
+async function fetchBytes(path, arrived = () => {}, retry = true) {
   let response;
   let bytes;
+  let got = 0;
+  const count = new TransformStream({
+    transform(piece, out) {
+      got += piece.length;
+      arrived(piece.length);
+      out.enqueue(piece);
+    },
+  });
   try {
     response = await fetch(new URL(path, HERE), { cache: "no-cache" });
-    if (response.ok) bytes = await response.arrayBuffer();
+    if (response.ok) bytes = await new Response(response.body.pipeThrough(count)).arrayBuffer();
   } catch (error) {
-    if (retry) return fetchBytes(path, false);
+    arrived(-got);
+    if (retry) return fetchBytes(path, arrived, false);
     throw new Error(`compiler/${path} could not be fetched, tried twice: ${error.message}`);
   }
   if (!response.ok) throw new Error(`compiler/${path} answered HTTP ${response.status}`);
@@ -171,6 +184,15 @@ async function files(manifest, paths) {
   const wanted = await kept(cache, manifest, paths, out);
   const total = wanted.reduce((sum, path) => sum + manifest.files[path][0], 0);
   let fetched = 0;
+  let last = null;
+  // As the bytes come and not as each file ends: cc1plus.wasm alone is a
+  // third to over half of what a chip fetches, and the line stood still for it.
+  const arrived = (length) => {
+    fetched += length;
+    const text = `Fetching the compiler, once: ${megabytes(fetched)} of ${megabytes(total)}…`;
+    if (text !== last) say(text);
+    last = text;
+  };
   const started = performance.now();
   // Six at a time: what a browser opens to one origin anyway.
   // The first failure answers the build "failed", and the page then stops
@@ -178,13 +200,11 @@ async function files(manifest, paths) {
   const queue = [...wanted];
   async function worker() {
     for (let path = queue.shift(); path !== undefined; path = queue.shift()) {
-      const bytes = await fetchBytes(path);
+      const bytes = await fetchBytes(path, arrived);
       const wrong = await mismatch(manifest, path, bytes);
       if (wrong !== null) throw new Error(`compiler/${path}: ${wrong}`);
       await keep(cache, new URL(path, HERE), bytes);
       out.set(path, bytes);
-      fetched += bytes.length;
-      say(`Fetching the compiler, once: ${megabytes(fetched)} of ${megabytes(total)}…`);
     }
   }
   await Promise.all(Array.from({ length: 6 }, worker));
```

**Note 2026-12-29:** Taken up again: OH-244 lends the three files (69f9537f), so the patch above is applied and landed under this ticket, and the files go back to OH-244 after.

**Note 2026-12-29:** Landed as 55588114: the compiler's progress line moves while a large file arrives. The patch above is that commit, kept for the record. Checked on a site built from it: all 45 tests of tests/webui/test_compiler_page.py pass, as do test_trace_seams.py and test_site_build.py (74 passed, 1 skipped for want of 3D models) and the licence, banned-symbol and board-claim checkers; check_layering.py skipped, there being no PICSimLab source here. There is no pnpm project in this repository, so there was no typecheck to run. Ralph's closeout record is missing: it cannot record the reviewer's approval under MOI, and it was not filled in by hand. The three files go back to OH-244.
