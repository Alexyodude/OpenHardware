---
id: OH-386
title: 'A release is reported failed when a few of the site''s files answer Cloudflare''s
  522 once: the domain check does not ask again'
status: done
priority: P2
owner: owner
created: '2026-12-24'
touches:
- tests/webui/test_pages_workflow.py
---

Filed from MOI-2554. Pages run 51412199538 (tag v0.1.0, 2e4d01f) was reported failed though the site it deployed was right. In attempt 1 the deployment was complete at 19:50:27.6; between 0.7 and 6.6 seconds later eight of the 2315 files answered Cloudflare's 522 once each, and "The domain answers with this site" exited 123. OH-376 records that every file matched afterwards. Attempt 2, a rerun, passed by meeting no 522. Nothing was changed, so the next release can fail the same way.

The cause: the step asks with `curl --retry 3`. The runner's curl 8.5.0 (ubuntu24 image 20261129.29.1) retries only 408, 429, 500, 502, 503, 504 and timeouts. Measured with curl 8.5.0 against a local server that fails once per path: 503 recovers; 520, 522 and 524 exit 22 with no second try. With `--retry-all-errors` all four recover.

The patch below asks again on any error, and still compares every byte:

- Wrong bytes answered with 200 are not asked for again and fail. So do a missing file, a 522 that lasts, the page of another release, a page without its Content-Security-Policy and a missing path that answers 200. A test holds each of these to failing.
- The header check reads the last answer only. With a plain retry, the headers of a failed 522 could have satisfied it.
- A failure names its file; the log of the failed run does not say which eight they were.
- The step gets a limit of 20 minutes. It takes about one; if every file failed, 2315 of them at 31 seconds of retries, eight at a time, would take over two hours.
- What does change: the step now checks what the domain serves, not how often a request fails. A domain that fails every other request passes, with each file's failed tries in the log. A reply cut off half way is asked for again too: each file is downloaded to a temporary file, which curl empties before a retry, and then compared.

Run on a scratch clone of master 6e2ddd08 with curl 8.5.0, Python 3.14 and pytest 9.0.2: `python -m pytest -q tests/webui/test_pages_workflow.py` gives 13 passed. Without the workflow half, 3 fail: every path answering 522 once, every reply cut off once, and naming the file. The other new cases pass both ways; they hold the check to its strictness. An Opus review approved it after breaking the step eight ways, each of which failed a test. Not tried: HTTP/2, or the live domain.

To land it: both files are claimed by other open tickets, and `tools/check_ticket_claims.py` refuses the push until both let go: `.github/workflows/pages.yml` by OH-245 and `tests/webui/test_pages_workflow.py` by OH-383, which waits on the owner to push its own patch. So they are named here and not in `touches`. Once they are free, claim both, `git apply` the patch, run that test file, and push with a credential that has GitHub's workflow scope, which MOI's Linux workers lack. The patch also applies on top of OH-383's, so the order does not matter and the owner can push the two together.

Done when: the patch is on master and `tests/webui/test_pages_workflow.py` passes there. A tag's run uses the tag's own workflow, so rerunning v0.1.0 does not use this; the first real use is the next v* tag, and closing does not wait for it. No rerun or deploy is needed: 0.1.0 is live and right.

## Milestones

- [x] 1. The patch below applies to today's master and on top of OH-383's branch, `oh-383-owner`.
- [x] 2. With both halves, tests/webui/test_pages_workflow.py passes under the runner's curl 8.5.0; with the test half alone, the tests of the 522, of the cut reply and of naming the file fail.
- [x] 3. `python tools/checkall.py` passes on master with the patch, but for the claim check on files other open tickets hold.
- [x] 4. The change is on origin/master (a push with `workflow` scope, once OH-245 and OH-383 let go of the two files), and the test file passes there.

**Note 2026-12-24:** Taken. tools/tickets.py has no milestone command, so the milestones are the list above. OH-245 (in progress) still claims .github/workflows/pages.yml and OH-383 (with the owner) tests/webui/test_pages_workflow.py, so this ticket claims neither and the patch is tried on a scratch clone.

**Note 2026-12-24:** The first version of the patch, filed with this ticket, piped each download into cmp. The review showed two faults in that: a reply cut off once still failed the step, because the retry's bytes followed the partial ones, and a wrong 3 MB file was asked for six times in 31 s, because cmp stopped reading. It now goes through a temporary file, with a test for the cut reply. The cases are loops and not `parametrize`, as CLAUDE.md asks.

**Note 2026-12-24:** Landing came back: not attempted, for two reasons. OH-245 holds pages.yml and OH-383 holds the test file, and this machine's GitHub token lacks the workflow scope, without which GitHub refuses a push that edits .github/workflows/ (OH-346, OH-375, OH-383). So the change is the owner's to push. It is commit 4713a396 on the local branch oh-386-owner in the Linux worker's OpenHardware clone, and the patch below. To land it once OH-245 and OH-383 are done: `git apply` the patch, commit it with (OH-386), run check_ticket_claims, and `git push origin HEAD:master` with a credential that has the workflow scope. It applies before or after OH-383's patch, and both together give 14 passed. Both halves must land together. Then tick M4 and set this done.

## The patch

Made with `git diff 4713a396~1 4713a396 -- .github tests`. Apply it from the repository root.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index 1ba47135..afb1c00b 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -277,11 +277,19 @@ jobs:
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
@@ -289,14 +297,25 @@ jobs:
             fi
             sleep 10
           done
-          curl -fsS "$at/" | release | grep -xF "$(release index.html)"
+          get "$at/" | release | grep -xF "$(release index.html)"
           # `_headers` is read by Cloudflare and not served: check its effect.
-          curl -fsSI "$at/" | grep -i "^content-security-policy:.*frame-ancestors 'none'"
-          # Every other file, compared with the one that was tested.
+          # `-w` tells the last answer's header, not a failed try's.
+          get -I -o /dev/null -w '%header{content-security-policy}' "$at/" \
+            | grep "frame-ancestors 'none'"
+          # Every other file, compared with the one that was tested. It goes to a
+          # file, which curl empties before it asks again; a pipe would keep the
+          # first half of a reply that was cut off.
           find . -type f ! -name '*.html' ! -path ./_headers -printf '%P\0' \
             | xargs -0 -P 8 -I {} bash -o pipefail -c \
-                'curl -fsS --retry 3 "$0/$1" | cmp - "$1"' "$at" {}
-          status=$(curl -s -o /dev/null -w '%{http_code}' "$at/compiler/not-there")
+                't=$(mktemp); trap "rm -f $t" EXIT
+                 get -o "$t" "$0/$1" && cmp "$t" "$1" \
+                   || { echo "::error::$1 is not what was built"; exit 1; }' \
+                "$at" {}
+          for _ in {1..6}; do
+            status=$(curl -s -o /dev/null -w '%{http_code}' "$at/compiler/not-there") || true
+            [[ $status == [05]* ]] || break
+            sleep 5
+          done
           if [ "$status" != 404 ]; then
             echo "::error::a path that is not there answers $status, not 404"
             exit 1
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index 1095fdcd..233ed3b0 100644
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
@@ -124,3 +128,106 @@ def test_a_draft_holding_other_source_is_not_made_public(tmp_path):
 
 def test_source_nobody_can_download_stops_the_deploy(tmp_path):
     assert _publish_source(tmp_path, on_release=None, served=None)[0] != 0
+
+
+def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
+                  answers: dict[str, tuple[int, bytes]] | None = None,
+                  policies: tuple[str, str] = ("frame-ancestors 'none'",) * 2,
+                  ) -> subprocess.CompletedProcess[str]:
+    """Run the workflow's own check of the live site, with the real curl,
+    against a local server that has the built site.
+
+    `passing` is what goes wrong with every other request for a path: "522",
+    Cloudflare's, or "cut", a reply that ends half way. `answers` is what a path
+    always answers instead of its file, and `policies` the
+    Content-Security-Policy of a 522 and of every other answer."""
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
+            fails = passing if asked[self.command, self.path] % 2 else ""
+            if fails == "522":
+                status, content = 522, b""
+            self.send_response(status)
+            self.send_header("Content-Security-Policy", policies[status != 522])
+            self.send_header("Content-Length", str(len(content)))
+            self.end_headers()
+            if self.command != "HEAD":
+                self.wfile.write(content[:len(content) // 2] if fails == "cut" else content)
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
+    done = _check_domain(tmp_path, passing="522")
+    assert done.returncode == 0, done.stderr
+
+
+def test_replies_cut_off_once_do_not_fail_the_deploy(tmp_path):
+    done = _check_domain(tmp_path, passing="cut")
+    assert done.returncode == 0, done.stderr
+
+
+def test_a_domain_that_does_not_serve_this_site_fails_the_deploy(tmp_path):
+    for case, (path, answer) in enumerate([
+        ("/", (200, b"<p>This is OpenHardware 0.0.9, built from 0123456789ab.</p>")),
+        ("/app.js", (200, b"other")),
+        ("/app.js", (404, b"")),
+        ("/compiler/cc1.wasm", (522, b"")),
+        ("/compiler/not-there", (200, b"")),
+        ("/compiler/not-there", (522, b"")),
+    ]):
+        done = _check_domain(tmp_path / str(case), answers={path: answer})
+        assert done.returncode != 0, (path, answer)
+
+
+def test_a_page_without_its_header_fails_the_deploy(tmp_path):
+    """Also when a 522 before it had the header."""
+    for passing in ("", "522"):
+        done = _check_domain(tmp_path / f"passing{passing}", passing=passing,
+                             policies=("frame-ancestors 'none'", ""))
+        assert done.returncode != 0, passing
+
+
+def test_a_file_that_differs_is_named(tmp_path):
+    done = _check_domain(tmp_path, answers={"/app.js": (200, b"other")})
+    assert "app.js is not what was built" in done.stdout
```

**Note 2026-12-24:** Applied on the local branch workflow-tickets, on top of OH-383's change; the patch went on unchanged, eleven lines further down. On Ubuntu 24.04 with curl 8.5.0, tests/webui/test_pages_workflow.py gives 14 passed and no skip. This ticket now claims that test file. The commit also edits .github/workflows/pages.yml, which OH-388 claims next on the branch, so it is not claimed here. M4 waits for the push.

**Note 2026-12-24:** On master as 5f3bc1c. Rules run 51525598666 on that commit passed, 3233 passed, with no test of tests/webui/test_pages_workflow.py among its skips, so that file passes on master. Milestone 4 ticked, done. The first real use is the next v* tag.
