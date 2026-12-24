---
id: OH-387
title: 'A step that runs only on a release tag first runs while releasing: each one
  needs a test in which its requests fail once'
status: in-review
priority: P2
owner: owner
created: '2026-12-24'
---

Filed from MOI-2554. Some steps of `.github/workflows/pages.yml` run only on a v* tag: all of the `release` and `deploy` jobs, and two in `build` with their own `if: github.ref_type == 'tag'`. Each first runs while a release is being made. `tests/webui/test_pages_workflow.py` runs the release step with stand-ins, but nothing ran "The domain answers with this site" before v0.1.0. Its author had planned for a passing error with `curl --retry 3`. Nobody tried that against the error this host gives, a 522, which that curl does not retry, and run 51412199538 failed on a good site (OH-386). haas-lab twice had the related gap, a single network try failing a deploy (HAAS-1513, HAAS-1624).

The change, in `tests/webui/test_pages_workflow.py` and `pages.yml`:

1. A test lists every `run:` step that needs a tag, by its job's `if:` or its own, and fails unless each is one that a test here runs, or is a named exception with its reason. A step that fetches with curl is run against a server that fails once. Today that is four steps, and a new one cannot land untested:
   - the domain step: OH-386 adds its test;
   - the release step: part 2 for its download. Its `gh` calls keep their stand-ins, and whether they should be tried again is not part of this;
   - "The tag names the version pyproject.toml states", in `build`: it makes no request and has no test yet, so run it with a tag that matches and one that does not;
   - the wrangler upload: the one exception, because it needs Cloudflare's token.
2. The release step's last line, `curl -fsSL --retry 5 "$url" | sha256sum --check`, has the same gap. Adding `--retry-all-errors` is not enough there: when a transfer is cut off half way, the retry sends the whole file into a pipe that already holds a part, and the checksum fails (measured with curl 8.5.0). Download to a file with both flags, then check the file. Test it with the real curl against a local server that fails once, as OH-386's `_check_domain` does; the stand-in curl cannot show this.
3. The Blender download in the `build` job already writes to a file, so it only needs `--retry-all-errors`.

Not a rule that greps the workflows for curl flags: `pages.yml` is the only workflow that fetches with curl, such a rule cannot see gh, pip, npx or the fetches in `tools/`, and it would pass the piped form in part 2. An Opus critic rejected that form and proposed this one. The build job's passing errors are left to OH-379 (every pin, daily) and OH-383 (the whole Pages build, weekly). Neither runs a step that needs a tag.

It waits on OH-386, whose test it builds on. `pages.yml` is claimed by OH-245 and `test_pages_workflow.py` by OH-383, so they are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers lack.

Done when: the test fails when a new `run:` step that needs a tag is added, in `deploy` or in `build`, and when the release step's download loses its retry; and it passes on master.

## Milestones

- [x] 1. A test lists every `run:` step of pages.yml that needs a tag, and fails when one is added to `build`, `release` or `deploy` that no test there runs and no named exception covers.
- [x] 2. "The tag names the version pyproject.toml states" is run by a test: it passes on the tag that matches and fails on one that does not.
- [x] 3. The release step's download is run with the real curl against a local server: one 522 and one transfer cut off half way both recover, and each fails the test on master's `curl | sha256sum`.
- [ ] 4. The Blender download is asked for again when it fails for a moment: OH-416, milestone 2, since OH-388 replaced curl there with `build_site.fetch_pinned`.
- [x] 5. `python tools/checkall.py` passes with the change, but for the claims of OH-245 and OH-383 on the two files.
- [ ] 6. The change is on origin/master (after OH-386's patch, by a push with `workflow` scope).

**Note 2026-12-24:** Taken. OH-386 is still a patch in its ticket, `pages.yml` is still OH-245's and `test_pages_workflow.py` OH-383's, so nothing is claimed here. The work is done in a scratch clone with OH-386's patch applied.

**Note 2026-12-24:** Written as one commit, 0adc3e14, on top of a copy of OH-386's 4713a396 on master 7ff4148a. Milestones 1 to 5 were checked there, with curl 8.5.0. The new tests are `test_every_step_that_needs_a_tag_is_run_here` (with one that shows it notices a new step), `test_a_tag_that_is_not_the_stated_version_stops_the_build` and `test_a_download_that_fails_once_does_not_stop_the_deploy`. Each of these broke the test meant for it: a new step in `deploy`, a new one in `build`, a second step named like the exception, the version step no longer failing, master's `curl | sha256sum`, that pipe with `--retry-all-errors`, and the file without it. The suites pass; check_layering, check_board_contract and check_part_schemas were SKIPPED for want of PICSimLab's source; check_ticket_claims refuses only OH-245's and OH-383's files. An Opus critic and an architect review approved it.

**Note 2026-12-24:** What no test holds: the Blender download's flag, which is in `build` and runs on every push. OH-388 replaces that whole step with `tools/get_blender.py`; if it lands first, drop the Blender hunk from this patch.

**Note 2026-12-24:** Landing came back: not attempted, for two reasons, the same as OH-386's. OH-245 holds pages.yml and OH-383 the test file, and this machine's GitHub token lacks the workflow scope, without which GitHub refuses a push that edits .github/workflows/. So the change is the owner's to push. It is commit 0adc3e14 on the local branch oh-387-owner in the Linux worker's OpenHardware clone, and the patch below. To land it once OH-245 and OH-383 are done: apply OH-386's patch first, then `git apply` this one (OH-383's goes before or after both), run `python -m pytest -q tests/webui/test_pages_workflow.py`, commit it with (OH-387), run check_ticket_claims, and `git push origin HEAD:master` with a credential that has the workflow scope. Both halves must land together. Then tick M6 and set this done.

## The patch

Made with `git diff 0adc3e14~1 0adc3e14 -- .github tests`. It needs OH-386's patch under it. Apply it from the repository root.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index afb1c00b..5d84ca8e 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -132,7 +132,7 @@ jobs:
       - name: Blender, for the part nobody publishes
         run: |
           name=blender-4.5.18-linux-x64
-          curl -fsSL --retry 5 -o "$RUNNER_TEMP/$name.tar.xz" \
+          curl -fsSL --retry 5 --retry-all-errors -o "$RUNNER_TEMP/$name.tar.xz" \
             "https://download.blender.org/release/Blender4.5/$name.tar.xz"
           echo "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad  $RUNNER_TEMP/$name.tar.xz" \
             | sha256sum --check
@@ -221,7 +221,9 @@ jobs:
       # A draft until the source is on it. Source already there is left alone,
       # because a site may be pointing at it: if it is not this build's, the
       # step fails before a draft is made public, and nothing deploys. The
-      # last line has no token, so it sees what a visitor would.
+      # download has no token, so it sees what a visitor would. It goes to a
+      # file, because a pipe would keep the first part of a transfer that was
+      # cut off and tried again.
       - name: Put the source on the release
         shell: bash
         env:
@@ -244,7 +246,8 @@ jobs:
           notice=build/site/compiler/NOTICE.txt
           url=$(grep -o 'https://.*-compiler-source\.tar$' "$notice")
           sha256=$(sed -n 's/^ *sha256 //p' "$notice")
-          curl -fsSL --retry 5 "$url" | sha256sum --check <(echo "$sha256  -")
+          curl -fsSL --retry 5 --retry-all-errors -o "$RUNNER_TEMP/source.tar" "$url"
+          echo "$sha256  $RUNNER_TEMP/source.tar" | sha256sum --check
 
   deploy:
     needs: release
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index 233ed3b0..d75a60f9 100644
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -3,21 +3,27 @@
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 
-"""`.github/workflows/pages.yml`, read as YAML, and its release step run with
-stand-ins for `gh` and `curl`: the site is published only after the source of
-the compiler in it. Its check of the live site runs against a local server.
-What the site itself holds is `test_site_build.py`'s."""
+"""`.github/workflows/pages.yml`, read as YAML, and each step of it that needs a
+release tag, run here because it otherwise first runs while releasing. `gh` is
+a stand-in; `curl` is the real one, asking a local server. What the site itself
+holds is `test_site_build.py`'s."""
 
 from __future__ import annotations
 
+import ast
 import collections
+import contextlib
+import copy
 import hashlib
 import http.server
 import os
 import pathlib
 import re
+import shutil
 import subprocess
+import sys
 import threading
+import tomllib
 
 import pytest
 import yaml
@@ -32,7 +38,107 @@ def _jobs() -> dict[str, dict]:
 
 
 def _step(job: str, name: str) -> dict:
-    return next(step for step in _jobs()[job]["steps"] if step.get("name") == name)
+    [step] = [step for step in _jobs()[job]["steps"] if step.get("name") == name]
+    return step
+
+
+#: Steps that need a tag and that no test here can run, and why.
+NOT_RUN_HERE = {
+    ("deploy", "Deploy to Cloudflare Pages"): "it needs Cloudflare's token",
+}
+
+
+def _run(job: str, name: str, tmp_path: pathlib.Path, *, cwd: pathlib.Path | None = None,
+         **env: str) -> subprocess.CompletedProcess[str]:
+    """Run a step's script in the shell the runner gives it, with the stand-ins
+    in `tmp_path`. Write `job` and `name` out in the call:
+    `test_every_step_that_needs_a_tag_is_run_here` reads them there."""
+    if os.name == "nt":
+        pytest.skip("the step is a bash script for the Linux runner")
+    step = _step(job, name)
+    strict = ["--noprofile", "--norc", "-eo", "pipefail"]
+    return subprocess.run(
+        ["bash", *(strict if step.get("shell") == "bash" else ["-e"]), "-c", step["run"]],
+        cwd=cwd or tmp_path, capture_output=True, text=True, check=False, timeout=120,
+        env={"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
+             "CURL_HOME": str(tmp_path), "RUNNER_TEMP": str(tmp_path), **env})
+
+
+def _stand_in(tmp_path: pathlib.Path, tool: str, script: str) -> None:
+    path = tmp_path / "bin" / tool
+    path.parent.mkdir(exist_ok=True)
+    path.write_text(f"#!/bin/bash\n{script}\n", encoding="utf-8")
+    path.chmod(0o755)
+
+
+@contextlib.contextmanager
+def _served(tmp_path: pathlib.Path, origin: str,
+            handler: type[http.server.BaseHTTPRequestHandler]):
+    """While this is open, the real curl asks `handler`, on this machine, for
+    whatever a step asks of `origin`. A URL anywhere else is refused."""
+    # curl waits 1, 2, 4... s between retries; no test waits for all of them.
+    (tmp_path / ".curlrc").write_text("retry-max-time = 3\n", encoding="utf-8")
+    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
+        _stand_in(tmp_path, "curl", f"""\
+origin={origin} here=http://127.0.0.1:{server.server_port}
+set -- "${{@/#"$origin"/$here}}"
+for arg; do [[ $arg != *://* || $arg == "$here"* ]] || exit 3; done
+exec {shutil.which("curl")} "$@" """)
+        threading.Thread(target=server.serve_forever, daemon=True).start()
+        try:
+            yield
+        finally:
+            server.shutdown()
+
+
+def _steps_that_need_a_tag(jobs: dict[str, dict]) -> set[tuple[str, str]]:
+    """The `run:` steps an ordinary run of the workflow leaves out. Any `if:`
+    counts, the step's, its job's or that of a job it waits for: each one here
+    asks for a tag, and one that asked for something else would run as seldom."""
+    def conditional(job: str) -> bool:
+        needs = jobs[job].get("needs", [])
+        return "if" in jobs[job] or any(
+            map(conditional, [needs] if isinstance(needs, str) else needs))
+
+    return {(job, step.get("name", step["run"]))
+            for job in jobs for step in jobs[job].get("steps", [])
+            if "run" in step and ("if" in step or conditional(job))}
+
+
+def test_every_step_that_needs_a_tag_is_run_here():
+    calls = [node for node in ast.walk(ast.parse(pathlib.Path(__file__).read_text("utf-8")))
+             if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_run"]
+    run_here = {tuple(arg.value for arg in call.args[:2]) for call in calls}
+    need_a_tag = _steps_that_need_a_tag(_jobs())
+    assert need_a_tag - run_here - NOT_RUN_HERE.keys() == set(), (
+        "these first run while releasing. Run each in a test here, with a server that "
+        "fails once if it fetches, or say in NOT_RUN_HERE why it cannot be")
+    assert NOT_RUN_HERE.keys() <= need_a_tag - run_here, "an exception nothing needs"
+    for key in NOT_RUN_HERE:
+        _step(*key)  # fails if a second step has the exception's name
+
+
+def test_a_new_step_that_needs_a_tag_is_noticed():
+    tag, new = "github.ref_type == 'tag'", {"name": "New", "run": "true"}
+    for job, step, noticed in (
+            ("build", new | {"if": tag}, True), ("build", {"run": "true", "if": tag}, True),
+            ("build", new, False), ("release", new, True), ("deploy", new, True)):
+        jobs = copy.deepcopy(_jobs())
+        jobs[job]["steps"].append(step)
+        found = _steps_that_need_a_tag(jobs) - _steps_that_need_a_tag(_jobs())
+        assert found == ({(job, step.get("name", "true"))} if noticed else set())
+    after = _jobs() | {"after": {"needs": ["deploy"], "steps": [new]}}
+    assert ("after", "New") in _steps_that_need_a_tag(after)
+
+
+def test_a_tag_that_is_not_the_stated_version_stops_the_build(tmp_path):
+    stated = tomllib.loads((build_site.REPO / "pyproject.toml").read_text("utf-8"))
+    version = stated["project"]["version"]
+    _stand_in(tmp_path, "python", f'exec "{sys.executable}" "$@"')
+    for tag, matches in ((f"v{version}", True), (version, False), (f"v{version}.1", False)):
+        done = _run("build", "The tag names the version pyproject.toml states", tmp_path,
+                    cwd=build_site.REPO, GITHUB_REF_NAME=tag)
+        assert (done.returncode == 0) == matches, (tag, done.stdout, done.stderr)
 
 
 def test_the_site_is_deployed_only_from_a_tag_and_after_its_source_is_released():
@@ -60,14 +166,13 @@ def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
 
 
 def _publish_source(tmp_path: pathlib.Path, *, on_release: bytes | None,
-                    served: bytes | None) -> tuple[int, list[str]]:
-    """Run the workflow's own release step with stand-ins for `gh` and `curl`.
+                    served: bytes | None, first: str = "") -> tuple[int, list[str]]:
+    """Run the workflow's own release step, with a stand-in for `gh`.
 
     `on_release` is the archive the release already has, None for no release;
-    `served` is what its address answers, None for a failure. Returns the
+    `served` is what its address answers, None for a failure, and `first` how
+    the first request for it goes wrong: "522" or "cut". Returns the
     step's exit status and the `gh` commands it ran."""
-    if os.name == "nt":
-        pytest.skip("the step is a bash script for the Linux runner")
     name = "openhardware-0.1.0-compiler-source.tar"
     url = f"{build_site.RELEASES}/download/v0.1.0/{name}"
     (tmp_path / "build" / "release").mkdir(parents=True)
@@ -76,29 +181,31 @@ def _publish_source(tmp_path: pathlib.Path, *, on_release: bytes | None,
     (tmp_path / "build" / "site" / "compiler" / "NOTICE.txt").write_text(
         build_site.SOURCE_ON_RELEASE.format(
             url=url, sha256=hashlib.sha256(b"source").hexdigest()), encoding="utf-8")
-    stand_ins = tmp_path / "bin"
-    stand_ins.mkdir()
-    (stand_ins / "served").write_bytes(served or b"")
-    (stand_ins / "on_release").write_bytes(on_release or b"")
-    (stand_ins / "gh").write_text(f"""#!/bin/bash
-echo "$*" >> "{tmp_path}/gh.log"
+    (tmp_path / "on_release").write_bytes(on_release or b"")
+    _stand_in(tmp_path, "gh", f"""echo "$*" >> "{tmp_path}/gh.log"
 if [ "$2" = view ]; then
   {"exit 1" if on_release is None else f"case $* in *assets*) echo {name};; esac"}
 elif [ "$2" = download ]; then
-  cat "{stand_ins}/on_release"
-fi
-""", encoding="utf-8")
-    (stand_ins / "curl").write_text(f"""#!/bin/bash
-[[ "$*" == *"{url}"* ]] || exit 3
-{"exit 22" if served is None else f'cat "{stand_ins}/served"'}
-""", encoding="utf-8")
-    for tool in ("gh", "curl"):
-        (stand_ins / tool).chmod(0o755)
-    done = subprocess.run(
-        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
-         _step("release", "Put the source on the release")["run"]],
-        cwd=tmp_path, capture_output=True, text=True, check=False,
-        env={"PATH": f"{stand_ins}:{os.environ['PATH']}", "TAG": "v0.1.0"})
+  cat "{tmp_path}/on_release"
+fi""")
+    asked = []
+
+    class Release(http.server.BaseHTTPRequestHandler):
+        def do_GET(self):
+            asked.append(self.path)
+            wrong = first if len(asked) == 1 else ""
+            content = served or b""
+            self.send_response(522 if served is None or wrong == "522" else 200)
+            self.send_header("Content-Length", str(len(content)))
+            self.end_headers()
+            self.wfile.write(content[:3] if wrong == "cut" else content)
+
+        def log_message(self, *_args):
+            pass
+
+    with _served(tmp_path, "https://github.com", Release):
+        done = _run("release", "Put the source on the release", tmp_path, TAG="v0.1.0")
+    assert set(asked) <= {url.removeprefix("https://github.com")}
     return done.returncode, (tmp_path / "gh.log").read_text(encoding="utf-8").splitlines()
 
 
@@ -130,6 +237,13 @@ def test_source_nobody_can_download_stops_the_deploy(tmp_path):
     assert _publish_source(tmp_path, on_release=None, served=None)[0] != 0
 
 
+def test_a_download_that_fails_once_does_not_stop_the_deploy(tmp_path):
+    for first in ("522", "cut"):
+        at = tmp_path / first
+        at.mkdir()
+        assert _publish_source(at, on_release=None, served=b"source", first=first)[0] == 0, first
+
+
 def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
                   answers: dict[str, tuple[int, bytes]] | None = None,
                   policies: tuple[str, str] = ("frame-ancestors 'none'",) * 2,
@@ -141,8 +255,6 @@ def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
     Cloudflare's, or "cut", a reply that ends half way. `answers` is what a path
     always answers instead of its file, and `policies` the
     Content-Security-Policy of a 522 and of every other answer."""
-    if os.name == "nt":
-        pytest.skip("the step is a bash script for the Linux runner")
     page = b"<p>This is OpenHardware 0.1.0, built from 2e4d01f1b746.</p>"
     files = {"/index.html": page, "/_headers": b"", "/app.js": b"app",
              "/compiler/cc1.wasm": b"\0asm"}
@@ -173,26 +285,9 @@ def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
         def log_message(self, *_args):
             pass
 
-    script = _step("deploy", "The domain answers with this site")["run"]
-    assert script.count("at=https://sim.haas-lab.com\n") == 1
-    stand_ins = tmp_path / "bin"
-    stand_ins.mkdir()
-    (stand_ins / "sleep").write_text("#!/bin/bash\n", encoding="utf-8")
-    (stand_ins / "sleep").chmod(0o755)
-    # curl waits 1, 2, 4... s between retries; no test waits for all of them.
-    (tmp_path / ".curlrc").write_text("retry-max-time = 3\n", encoding="utf-8")
-    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Domain) as server:
-        threading.Thread(target=server.serve_forever, daemon=True).start()
-        try:
-            return subprocess.run(
-                ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
-                 script.replace("https://sim.haas-lab.com",
-                                f"http://127.0.0.1:{server.server_port}")],
-                cwd=tmp_path, capture_output=True, text=True, check=False, timeout=120,
-                env={"PATH": f"{stand_ins}:{os.environ['PATH']}",
-                     "CURL_HOME": str(tmp_path)})
-        finally:
-            server.shutdown()
+    _stand_in(tmp_path, "sleep", "")
+    with _served(tmp_path, "https://sim.haas-lab.com", Domain):
+        return _run("deploy", "The domain answers with this site", tmp_path)
 
 
 def test_requests_that_fail_once_with_522_do_not_fail_the_deploy(tmp_path):
```

**Note 2026-12-24:** The patch is applied on the local branch workflow-tickets on top of 3e7396f, without its Blender hunk: OH-388 replaced that step. The rest went on unchanged, at offsets of 4 and 11 lines. Milestone 4 is reworded and unticked: the retry is now OH-416's. actionlint, which it also named, was not run on the edited file here. On Ubuntu 24.04 with curl 8.5.0, tests/webui/test_pages_workflow.py gives 18 passed; taking --retry-all-errors off the release step's download fails test_a_download_that_fails_once_does_not_stop_the_deploy, and a new step in deploy fails test_every_step_that_needs_a_tag_is_run_here.

**Note 2026-12-24:** Lets go of .github/workflows/pages.yml and tests/webui/test_pages_workflow.py, which OH-416 edits next: this ticket's change to both is committed. Left: milestone 4, OH-416's, and milestone 6, the push.
