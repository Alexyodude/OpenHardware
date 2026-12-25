---
id: OH-668
title: 'rules checks a corpus slice with files missing and can pass: the fetch tries
  each file once, hides why it failed, and only fails when it got none'
status: in-progress
priority: P2
owner: worker/oh-668
created: '2026-12-25'
touches:
- tools/get_8088_tests.sh
- .github/workflows/rules.yml
- tests/rules/test_get_8088_tests.py
---

From MOI-2730. The rules run on master at ed6db7a (51620488075, 2026-12-24) failed one test, `test_timing.py`'s check that at least a tenth of the slice's cases are tight: 35,574 of 360,000 were. The commit only files a ticket. Nothing in the timing model was wrong.

## Milestones

Two halves, because this worker's push has no `workflow` scope. The first half needs no workflow edit and lands now; the second is the owner's push.

- [ ] A corpus file refused once is asked for again, and arrives (`test_get_8088_tests.py`, red on the old script).
- [ ] A file that never arrives for any reason but a 404 fails the fetch, is named with curl's own reason, and the files that did arrive are kept (same file, red on the old script).
- [ ] A rules run on master with the new script passes its fetch step, and its log shows curl's reason for `83`.
- [ ] `test_timing.py` and `test_conformance.py` pass on the slice the new list names, 83.5 in place of 83.
- [ ] The second half, a 404 failing too and `rules.yml` asking for 83.5, is a patch here that applies to the landed first half and passes its tests.

THE CAUSE. The step "Fetch the conformance corpus slice" lost four of its 43 files and passed. Its log says "no corpus file for opcode" for D0.4, 83, B8 and D6. Three of those exist in the corpus. The local corpus without D0.4, B8 and D6 gives exactly CI's numbers, 35,574 of 360,000; with them the slice is above the tenth. `tools/get_8088_tests.sh --opcodes` asks for each file once, hides curl's reason (`-s`), and fails only when it fetched nothing at all.

- Why the three downloads failed is not known, because the reason was hidden. In run 51747774837 failures came 40 ms apart, which looks like the server refusing rather than a slow network. That is a guess.
- `83` never arrives. 83 is a group opcode, whose files are 83.0 to 83.7, so every run has asked for a file the corpus does not have.

IT ALSO PASSES GREEN. Of 13 green rules runs of 2026-12-25, 8 logs could be read: 7 lacked only 83, and run 51747774837 lacked ten more (21 29 74 D4 A4 F6.4 C7 E2 C4 C0) and still passed. The conformance tests loop over whatever files they find, so those opcodes were simply not checked.

THE CHANGE, in one commit, because the new script with the old list fails every run on `83`:
- `tools/get_8088_tests.sh --opcodes` asks up to six times, shows curl's own reason, keeps what arrived, and exits 1 naming every file it did not get.
- `rules.yml` asks for 83.5, the file test_timing.py's register-form row reads, where it asked for 83.
- `tests/rules/test_get_8088_tests.py` is new. It runs the real script and a real curl against a local server.

CHECKED, on f9c0196a (none of the three files changed up to 17bc6b56):
- The new tests: 3 pass. On the old script the retry test and the lasting-404 test fail. With only `--retry-all-errors` taken out, the retry test fails.
- `tests/i8086/test_timing.py` and `test_conformance.py` on the 43 files the new list names: 42 pass and 2 skip, for 0C and 9F. Those two skip in CI today as well.
- That slice is 47,968 tight cases of 400,000, 12.0%. Losing any one file leaves at least 11.0%, so the ratio test cannot notice a lost file; the exit code has to.
- check_licenses, check_ticket_claims and check_banned_symbols pass.
- An Opus critic approved the change. The test it asked for, a 403 then a 200, is in the patch.

NOT CHECKED: a run on GitHub. A file that never arrives costs about 31 seconds of waiting between tries.

TURNED DOWN: lowering or skipping the ratio test, and rerunning the job. The failure was right: the slice was not the one asked for.

LEFT ALONE: `corpus_file` in tests/i8086/test_timing.py prints the same wrong name in its skip message, `--opcodes 83` for 83.5, because it cuts the stem at the dot. OH-8 claims that file, so it has a note about it.

AFTER THIS: OH-669 makes a test that skips in CI for want of something CI has fail. It edits the same slice, so it waits for this one.

TO LAND IT: save the patch below to a file, `git apply` it from the repository root, run `python -m pytest -q tests/rules/test_get_8088_tests.py`, and push. It changes a workflow file, so the push needs a login with the `workflow` scope. MOI's Linux workers have none (OH-375); the gh login on the owner's Windows PC has it (checked 2026-12-25), so a worker there can land it.

```diff
diff --git a/.github/workflows/rules.yml b/.github/workflows/rules.yml
index c8e9bfed..d90ffe3c 100644
--- a/.github/workflows/rules.yml
+++ b/.github/workflows/rules.yml
@@ -119,8 +119,10 @@ jobs:
       #                       while 54 was 0.00% for two tickets, because AX,
       #                       CX and DX cannot show the order of the decrement
       #                       and SP can.
-      #   83 B8 C7 81.0       the immediate forms, including 83's sign-extended
-      #                       8-bit immediate on 16-bit operands
+      #   83.5 B8 C7 81.0     the immediate forms, including 83's sign-extended
+      #                       8-bit immediate on 16-bit operands. 83 is a
+      #                       group: its files are 83.0 to 83.7, and 83.5 is
+      #                       the one test_timing.py's register-form row reads
       #   40 48 FE.0 FF.2     INC/DEC, and the indirect CALL
       #   E2 CD CF 9A         LOOP, INT n, IRET, far CALL
       #   8D 8E C4 06         LEA, segment moves, LES, PUSH ES
@@ -135,7 +137,7 @@ jobs:
           bash tools/get_8088_tests.sh --opcodes
           00 09 21 29 31 39 50 58 74 8B
           D0.4 D2.2 27 D4 A4 A6 E4 FC F6.4 F6.5 F6.7
-          54 FF.6 83 B8 C7 81.0 40 48 FE.0 FF.2
+          54 FF.6 83.5 B8 C7 81.0 40 48 FE.0 FF.2
           E2 CD CF 9A 8D 8E C4 06 60 D6 D8 C0
 
 
diff --git a/tests/rules/test_get_8088_tests.py b/tests/rules/test_get_8088_tests.py
new file mode 100644
index 00000000..699cc172
--- /dev/null
+++ b/tests/rules/test_get_8088_tests.py
@@ -0,0 +1,104 @@
+# OpenHardware — tests for the SST8088 corpus fetch.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+"""`tools/get_8088_tests.sh --opcodes`, asked for files by a real curl against
+a local server.
+
+The suite checks whatever corpus files it finds, so a slice that arrives with a
+hole in it has to stop here: on 2026-12-25 a green CI run had lost ten of its
+opcodes, each reported as "no corpus file".
+"""
+
+from __future__ import annotations
+
+import collections
+import contextlib
+import http.server
+import pathlib
+import re
+import shutil
+import subprocess
+import threading
+
+import pytest
+
+SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "tools" / "get_8088_tests.sh"
+
+#: By full path: `bash` alone is WSL's launcher to Windows, whatever PATH says.
+BASH = shutil.which("bash")
+
+pytestmark = pytest.mark.skipif(
+    not (BASH and shutil.which("curl")) or "system32" in BASH.lower(),
+    reason="no bash and curl on PATH (Git Bash has both)",
+)
+
+
+@contextlib.contextmanager
+def _corpus(answers: dict[str, list[int]]):
+    """A server that answers each file with its statuses in turn, the last one
+    for good. Yields its address and the count of requests for each file."""
+    asked: collections.Counter = collections.Counter()
+
+    class Handler(http.server.BaseHTTPRequestHandler):
+        def do_GET(self):
+            name = self.path.rsplit("/", 1)[-1].removesuffix(".json.gz")
+            statuses = answers[name]
+            status = statuses[min(asked[name], len(statuses) - 1)]
+            asked[name] += 1
+            body = f"{name} {status}".encode()
+            self.send_response(status)
+            self.send_header("Content-Length", str(len(body)))
+            self.end_headers()
+            self.wfile.write(body)
+
+        def log_message(self, *args):
+            pass
+
+    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
+        threading.Thread(target=server.serve_forever, daemon=True).start()
+        try:
+            yield f"http://127.0.0.1:{server.server_port}", asked
+        finally:
+            server.shutdown()
+
+
+def _fetch(tmp_path: pathlib.Path, address: str, *opcodes: str):
+    """The script, with the corpus's address and the wait between tries
+    changed. It writes under the directory it is run in."""
+    text, addressed = re.subn(r'(?m)^RAW=.*$', f'RAW="{address}"', SCRIPT.read_text(encoding="utf-8"))
+    assert addressed == 1, "the script no longer sets RAW on a line of its own"
+    script = tmp_path / "get.sh"
+    script.write_text(text.replace("--retry 5 ", "--retry 5 --retry-delay 1 "), encoding="utf-8", newline="\n")
+    done = subprocess.run(
+        [BASH, script.name, "--opcodes", *opcodes],
+        cwd=tmp_path, capture_output=True, text=True, timeout=180, check=False,
+    )
+    held = {p.name.removesuffix(".json.gz"): p.read_text() for p in tmp_path.rglob("*.json.gz")}
+    return done, held
+
+
+def test_a_whole_slice_is_fetched(tmp_path):
+    with _corpus({"00": [200], "D0.4": [200]}) as (address, _):
+        done, held = _fetch(tmp_path, address, "00", "d0.4")
+    assert done.returncode == 0, done.stderr
+    assert held == {"00": "00 200", "D0.4": "D0.4 200"}
+    assert "2 opcode file(s)" in done.stdout
+
+
+def test_a_download_refused_once_is_asked_for_again(tmp_path):
+    with _corpus({"00": [200], "B8": [403, 200]}) as (address, asked):
+        done, held = _fetch(tmp_path, address, "00", "B8")
+    assert done.returncode == 0, done.stderr
+    assert held["B8"] == "B8 200"
+    assert asked["B8"] == 2
+
+
+def test_one_file_that_never_arrives_fails_the_fetch_and_is_named(tmp_path):
+    with _corpus({"00": [200], "83": [404], "D6": [200]}) as (address, _):
+        done, held = _fetch(tmp_path, address, "00", "83", "D6")
+    assert done.returncode == 1, done.stdout
+    assert "2 of 3 opcode file(s) fetched. Not fetched: 83\n" in done.stderr
+    assert "404" in done.stderr, "curl's own reason is hidden"
+    # What did arrive is kept, so a second run asks only for the rest.
+    assert set(held) == {"00", "D6"}
diff --git a/tools/get_8088_tests.sh b/tools/get_8088_tests.sh
index 85360105..f848fb06 100755
--- a/tools/get_8088_tests.sh
+++ b/tools/get_8088_tests.sh
@@ -41,6 +41,7 @@ if [ "${1:-}" = "--opcodes" ]; then
   fi
   mkdir -p "$DEST/$SET"
   fetched=0
+  missing=""
   for op in "$@"; do
     upper=$(printf '%s' "$op" | tr '[:lower:]' '[:upper:]')
     out="$DEST/$SET/${upper}.json.gz"
@@ -48,16 +49,22 @@ if [ "${1:-}" = "--opcodes" ]; then
       fetched=$((fetched + 1))
       continue
     fi
-    if curl -sfL "$RAW/$SET/${upper}.json.gz" -o "$out"; then
+    # -S prints curl's own reason, so a file the corpus does not have (404)
+    # and a download that failed read differently in the log.
+    if curl -fsSL --retry 5 --retry-all-errors \
+        "$RAW/$SET/${upper}.json.gz" -o "$out"; then
       fetched=$((fetched + 1))
     else
       rm -f "$out"
-      echo "no corpus file for opcode ${upper}" >&2
+      missing="$missing $upper"
     fi
   done
-  if [ "$fetched" -eq 0 ]; then
-    echo "ERROR: fetched nothing. A conformance run over zero cases reports" >&2
-    echo "zero failures, which is indistinguishable from a pass." >&2
+  # A slice with a hole in it is not the slice that was asked for, and nothing
+  # after this can tell: the tests check whatever files they find, and a run
+  # over zero cases reports zero failures, which looks like a pass.
+  if [ -n "$missing" ]; then
+    echo "ERROR: $fetched of $# opcode file(s) fetched. Not fetched:$missing" >&2
+    echo "A group opcode has one file per reg field: 83.0 to 83.7, never 83." >&2
     exit 1
   fi
   echo "$fetched opcode file(s) in $DEST/$SET"
```

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
