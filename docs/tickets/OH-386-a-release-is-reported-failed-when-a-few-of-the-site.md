---
id: OH-386
title: 'A release is reported failed when a few of the site''s files answer Cloudflare''s
  522 once: the domain check does not ask again'
status: in-progress
priority: P2
owner: oh-386-worktree
created: '2026-12-24'
---

Filed from MOI-2554. Pages run 51412199538 (tag v0.1.0, 2e4d01f) was reported failed though the site it deployed was right. In attempt 1 the deployment was complete at 19:50:27.6; between 0.7 and 6.6 seconds later eight of the 2315 files answered Cloudflare's 522 once each, and "The domain answers with this site" exited 123. OH-376 records that every file matched afterwards. Attempt 2, a rerun, passed by meeting no 522. Nothing was changed, so the next release can fail the same way.

The cause: the step asks with `curl --retry 3`. The runner's curl 8.5.0 (ubuntu24 image 20261129.29.1) retries only 408, 429, 500, 502, 503, 504 and timeouts. Measured with curl 8.5.0 against a local server that fails once per path: 503 recovers; 520, 522 and 524 exit 22 with no second try. With `--retry-all-errors` all four recover.

The patch below asks again on any error, and still compares every byte:

- Wrong bytes answered with 200 are not asked for again and fail. So do a missing file, a 522 that lasts, the page of another release, a page without its Content-Security-Policy and a missing path that answers 200. Each has a test.
- The header check reads the last answer only. With a plain retry, the headers of a failed 522 could have satisfied it.
- A failure names its file; the log of the failed run does not say which eight they were.
- The step gets a limit of 20 minutes. It takes about one; if every file failed, 2315 of them at 31 seconds of retries, eight at a time, would take over two hours.
- What does change: the step now checks what the domain serves, not how often a request fails. A domain that fails every other request passes, with each file's failed tries in the log. A reply cut off half way still fails, because the comparison reads a pipe.

Run on a scratch copy of master 03438e6 with curl 8.5.0, Python 3.14 and pytest 9.0.2: `python -m pytest -q tests/webui/test_pages_workflow.py` gives 18 passed. Without the workflow half, 2 fail: every path answering 522 once, and naming the file. The other new cases pass both ways; they hold the check to its strictness. Taking out the new flag, the release line, the header check, the last-answer rule or the repeat of the 404 probe fails a test each time. An Opus critic reviewed the shape, and its edits are in.

To land it: both files are claimed by other open tickets, and `tools/check_ticket_claims.py` refuses the push until both let go: `.github/workflows/pages.yml` by OH-245 and `tests/webui/test_pages_workflow.py` by OH-383, which waits on the owner to push its own patch. So they are named here and not in `touches`. Once they are free, claim both, `git apply` the patch, run that test file, and push with a credential that has GitHub's workflow scope, which MOI's Linux workers lack. The patch also applies on top of OH-383's, so the order does not matter and the owner can push the two together.

Done when: the patch is on master and `tests/webui/test_pages_workflow.py` passes there. A tag's run uses the tag's own workflow, so rerunning v0.1.0 does not use this; the first real use is the next v* tag, and closing does not wait for it. No rerun or deploy is needed: 0.1.0 is live and right.

## Milestones

- [ ] 1. The patch below applies to today's master and on top of OH-383's branch, `oh-383-owner`.
- [ ] 2. With both halves, tests/webui/test_pages_workflow.py passes under the runner's curl 8.5.0; with the test half alone, the two tests of the 522 and of naming the file fail.
- [ ] 3. `python tools/checkall.py` passes on master with the patch, but for the claim check on files other open tickets hold.
- [ ] 4. The change is on origin/master (a push with `workflow` scope, once OH-245 and OH-383 let go of the two files), and the test file passes there.

**Note 2026-12-24:** Taken. tools/tickets.py has no milestone command, so the milestones are the list above. OH-245 (in progress) still claims .github/workflows/pages.yml and OH-383 (with the owner) tests/webui/test_pages_workflow.py, so this ticket claims neither and the patch is tried on a scratch clone.

## The patch

```diff
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -277,11 +277,19 @@
       # The domain can keep the last release for a while after a deploy, so the
       # first check waits up to five minutes. The page itself is held to the
       # line that names its release; Cloudflare may add to a page's HTML.
+      #
+      # This checks what the domain serves, not how often a request fails: right
+      # after a deploy a few answer Cloudflare's 522, which --retry alone does not
+      # cover in the runner's curl 8.5.0. A file's failed tries are in the log,
+      # and content that differs is not asked for again.
       - name: The domain answers with this site
         shell: bash
+        timeout-minutes: 20  # it takes about one; if every file failed, hours
         run: |
           at=https://sim.haas-lab.com
           cd build/site
+          get() { curl -fsS --retry 5 --retry-all-errors "$@"; }
+          export -f get
           release() { grep -o 'This is OpenHardware [^<]*' "$@"; }
           for _ in {1..30}; do
             if curl -fsS "$at/" | release | grep -xF "$(release index.html)"; then
@@ -289,14 +297,21 @@
             fi
             sleep 10
           done
-          curl -fsS "$at/" | release | grep -xF "$(release index.html)"
+          get "$at/" | release | grep -xF "$(release index.html)"
           # `_headers` is read by Cloudflare and not served: check its effect.
-          curl -fsSI "$at/" | grep -i "^content-security-policy:.*frame-ancestors 'none'"
+          # `-w` tells the last answer's header, not a failed try's.
+          get -I -o /dev/null -w '%header{content-security-policy}' "$at/" \
+            | grep "frame-ancestors 'none'"
           # Every other file, compared with the one that was tested.
           find . -type f ! -name '*.html' ! -path ./_headers -printf '%P\0' \
             | xargs -0 -P 8 -I {} bash -o pipefail -c \
-                'curl -fsS --retry 3 "$0/$1" | cmp - "$1"' "$at" {}
-          status=$(curl -s -o /dev/null -w '%{http_code}' "$at/compiler/not-there")
+                'get "$0/$1" | cmp - "$1" || { echo "::error::$1 is not what was built"; exit 1; }' \
+                "$at" {}
+          for _ in {1..6}; do
+            status=$(curl -s -o /dev/null -w '%{http_code}' "$at/compiler/not-there") || true
+            [[ $status == [05]* ]] || break
+            sleep 5
+          done
           if [ "$status" != 404 ]; then
             echo "::error::a path that is not there answers $status, not 404"
             exit 1
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -5,15 +5,19 @@
 
 """`.github/workflows/pages.yml`, read as YAML, and its release step run with
 stand-ins for `gh` and `curl`: the site is published only after the source of
-the compiler in it. What the site itself holds is `test_site_build.py`'s."""
+the compiler in it. Its check of the live site runs against a local server.
+What the site itself holds is `test_site_build.py`'s."""
 
 from __future__ import annotations
 
+import collections
 import hashlib
+import http.server
 import os
 import pathlib
 import re
 import subprocess
+import threading
 
 import pytest
 import yaml
@@ -124,3 +128,98 @@
 
 def test_source_nobody_can_download_stops_the_deploy(tmp_path):
     assert _publish_source(tmp_path, on_release=None, served=None)[0] != 0
+
+
+def _check_domain(tmp_path: pathlib.Path, *, passing_522: bool = False,
+                  answers: dict[str, tuple[int, bytes]] | None = None,
+                  policies: tuple[str, str] = ("frame-ancestors 'none'",) * 2,
+                  ) -> subprocess.CompletedProcess[str]:
+    """Run the workflow's own check of the live site, with the real curl,
+    against a local server that has the built site.
+
+    `passing_522` answers every other request for a path with Cloudflare's 522;
+    `answers` is what a path always answers instead of its file, and `policies`
+    the Content-Security-Policy of a 522 and of every other answer."""
+    if os.name == "nt":
+        pytest.skip("the step is a bash script for the Linux runner")
+    page = b"<p>This is OpenHardware 0.1.0, built from 2e4d01f1b746.</p>"
+    files = {"/index.html": page, "/_headers": b"", "/app.js": b"app",
+             "/compiler/cc1.wasm": b"\0asm"}
+    for path, content in files.items():
+        file = tmp_path / "build" / "site" / path[1:]
+        file.parent.mkdir(parents=True, exist_ok=True)
+        file.write_bytes(content)
+    served = {path: (200, content) for path, content in files.items()}
+    served |= {"/": (200, page)} | (answers or {})
+    asked = collections.Counter()
+
+    class Domain(http.server.BaseHTTPRequestHandler):
+        def do_GET(self):
+            asked[self.command, self.path] += 1
+            status, content = served.get(self.path, (404, b""))
+            if passing_522 and asked[self.command, self.path] % 2:
+                status, content = 522, b""
+            self.send_response(status)
+            self.send_header("Content-Security-Policy", policies[status != 522])
+            self.send_header("Content-Length", str(len(content)))
+            self.end_headers()
+            if self.command != "HEAD":
+                self.wfile.write(content)
+
+        do_HEAD = do_GET
+
+        def log_message(self, *_args):
+            pass
+
+    script = _step("deploy", "The domain answers with this site")["run"]
+    assert script.count("at=https://sim.haas-lab.com\n") == 1
+    stand_ins = tmp_path / "bin"
+    stand_ins.mkdir()
+    (stand_ins / "sleep").write_text("#!/bin/bash\n", encoding="utf-8")
+    (stand_ins / "sleep").chmod(0o755)
+    # curl waits 1, 2, 4... s between retries; no test waits for all of them.
+    (tmp_path / ".curlrc").write_text("retry-max-time = 3\n", encoding="utf-8")
+    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Domain) as server:
+        threading.Thread(target=server.serve_forever, daemon=True).start()
+        try:
+            return subprocess.run(
+                ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
+                 script.replace("https://sim.haas-lab.com",
+                                f"http://127.0.0.1:{server.server_port}")],
+                cwd=tmp_path, capture_output=True, text=True, check=False, timeout=120,
+                env={"PATH": f"{stand_ins}:{os.environ['PATH']}",
+                     "CURL_HOME": str(tmp_path)})
+        finally:
+            server.shutdown()
+
+
+def test_requests_that_fail_once_with_522_do_not_fail_the_deploy(tmp_path):
+    """Run 51412199538: the site was right, eight files answered 522 once in the
+    first seconds, and the release was reported failed. Here every path does."""
+    done = _check_domain(tmp_path, passing_522=True)
+    assert done.returncode == 0, done.stderr
+
+
+@pytest.mark.parametrize("path, answer", [
+    ("/", (200, b"<p>This is OpenHardware 0.0.9, built from 0123456789ab.</p>")),
+    ("/app.js", (200, b"other")),
+    ("/app.js", (404, b"")),
+    ("/compiler/cc1.wasm", (522, b"")),
+    ("/compiler/not-there", (200, b"")),
+    ("/compiler/not-there", (522, b"")),
+])
+def test_a_domain_that_does_not_serve_this_site_fails_the_deploy(tmp_path, path, answer):
+    assert _check_domain(tmp_path, answers={path: answer}).returncode != 0
+
+
+@pytest.mark.parametrize("passing_522", [False, True])
+def test_a_page_without_its_header_fails_the_deploy(tmp_path, passing_522):
+    """Also when a 522 before it had the header."""
+    done = _check_domain(tmp_path, passing_522=passing_522,
+                         policies=("frame-ancestors 'none'", ""))
+    assert done.returncode != 0
+
+
+def test_a_file_that_differs_is_named(tmp_path):
+    done = _check_domain(tmp_path, answers={"/app.js": (200, b"other")})
+    assert "app.js is not what was built" in done.stdout
```
