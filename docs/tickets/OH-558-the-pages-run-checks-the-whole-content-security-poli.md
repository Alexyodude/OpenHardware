---
id: OH-558
title: The Pages run checks the whole Content-Security-Policy the domain sends, on
  the page and on both Workers
status: in-review
priority: P2
owner: owner
created: '2026-12-25'
touches:
- .github/workflows/pages.yml
- tests/webui/test_pages_workflow.py
---

Found in OH-246's review. The step "The domain answers with this site" in .github/workflows/pages.yml greps the policy sent with `/` for `frame-ancestors 'none'`. The policy before OH-246 passes that too, so a release that went out with the old `_headers`, or whose rule for compiler/worker.js Cloudflare read otherwise than the tests' server does, would pass. Compare the whole header instead, on `/`, `inpage/worker.js` and `compiler/worker.js` (which has a rule of its own, since it starts from blobs). In place of the `get -I ... | grep` lines:

```bash
          sent() { get -I -o /dev/null -w '%header{content-security-policy}' "$at/$1"; }
          policy() { sed -n 's/^  Content-Security-Policy: //p' _headers | sed -n "$1p"; }
          test "$(sent "")" = "$(policy 1)"
          test "$(sent inpage/worker.js)" = "$(policy 1)"
          test "$(sent compiler/worker.js)" = "$(policy 2)"
```

Tried 2026-12-25 against the live site, which still sent the old policy: it fails with the `_headers` OH-246 builds, and passes with the old one (`policy 1` for all three). Not tried in the workflow. tests/webui/test_pages_workflow.py runs the step against a stub that answers with the old header, so it changes too.

The push credential workers have lacks the workflow scope, so the push is the owner's.

**Note 2026-12-25:** Written, tested and reviewed; it waits for the owner's push, since the push credential workers have lacks the workflow scope and .github/workflows/pages.yml cannot be left out (the new tests fail against the old step). The commit is c04dd2b8 on the local branch `oh-558-owner` of the main checkout's repository, and the whole patch is below: `git cherry-pick oh-558-owner`, or `git apply` the block. It differs from the lines above in that a failure names its path, and an empty expected policy cannot match a domain that sends none. tests/webui/test_pages_workflow.py: 21 passed. Not run in the workflow. Seen by HEAD requests on 2026-12-25: the live site still sends the policy from before OH-246 on all three paths.

One thing the reviewer could not settle without a deploy: the two worker.js files go through the zone's edge cache (`cf-cache-status: REVALIDATED`), and `/` does not. If Cloudflare keeps a cached file's old headers when the origin answers 304, the step fails on a release that changes the policy and not the Worker, with visitors at that edge really getting the old header. Purging the two URLs and running the job again would clear it.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index d880f5ac..81a938eb 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -304,10 +304,21 @@ jobs:
             sleep 10
           done
           get "$at/" | release | grep -xF "$(release index.html)"
-          # `_headers` is read by Cloudflare and not served: check its effect.
+          # `_headers` is read by Cloudflare and not served: check its effect,
+          # the whole policy, on the page and on both Workers. Its first rule
+          # covers all of them but compiler/worker.js, which the second is for.
           # `-w` tells the last answer's header, not a failed try's.
-          get -I -o /dev/null -w '%header{content-security-policy}' "$at/" \
-            | grep "frame-ancestors 'none'"
+          policy() { sed -n 's/^  Content-Security-Policy: //p' _headers | sed -n "$1p"; }
+          sends() {
+            local got
+            got=$(get -I -o /dev/null -w '%header{content-security-policy}' "$at$1") \
+              || { echo "::error::$1 did not answer"; exit 1; }
+            [[ -n $2 && $got == "$2" ]] \
+              || { echo "::error::$1 has not the policy built for it, but: $got"; exit 1; }
+          }
+          sends / "$(policy 1)"
+          sends /inpage/worker.js "$(policy 1)"
+          sends /compiler/worker.js "$(policy 2)"
           # Every other file, compared with the one that was tested. It goes to a
           # file, which curl empties before it asks again; a pipe would keep the
           # first half of a reply that was cut off.
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index 088041e7..5506ebae 100644
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -272,20 +272,35 @@ def test_a_download_that_fails_once_does_not_stop_the_deploy(tmp_path):
         assert _publish_source(at, on_release=None, served=b"source", first=first)[0] == 0, first
 
 
+PAGE = b"<p>This is OpenHardware 0.1.0, built from 2e4d01f1b746.</p>"
+
+
+def _built_policies() -> list[str]:
+    """The page's Content-Security-Policy and the compiler Worker's, as the
+    `_headers` of a built site states them."""
+    return re.findall(r"^  Content-Security-Policy: (.+)$",
+                      build_site.headers(PAGE.decode()), re.MULTILINE)
+
+
 def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
                   answers: dict[str, tuple[int, bytes]] | None = None,
-                  policies: tuple[str, str] = ("frame-ancestors 'none'",) * 2,
+                  sent: dict[str, str] | None = None, headers: str | None = None,
                   ) -> subprocess.CompletedProcess[str]:
     """Run the workflow's own check of the live site, with the real curl,
     against a local server that has the built site.
 
     `passing` is what goes wrong with every other request for a path: "522",
     Cloudflare's, or "cut", a reply that ends half way. `answers` is what a path
-    always answers instead of its file, and `policies` the
-    Content-Security-Policy of a 522 and of every other answer."""
-    page = b"<p>This is OpenHardware 0.1.0, built from 2e4d01f1b746.</p>"
-    files = {"/index.html": page, "/_headers": b"", "/app.js": b"app",
-             "/compiler/cc1.wasm": b"\0asm"}
+    always answers instead of its file. A path is sent the policy built for it,
+    or what `sent` names for it, except with a 522, which has the built one.
+    `headers` is the built site's `_headers` where it is not the real one."""
+    page = PAGE
+    page_policy, compiler_policy = _built_policies()
+    if headers is None:
+        headers = build_site.headers(page.decode())
+    files = {"/index.html": page, "/_headers": headers.encode(), "/app.js": b"app",
+             "/compiler/cc1.wasm": b"\0asm", "/compiler/worker.js": b"compiler",
+             "/inpage/worker.js": b"inpage"}
     for path, content in files.items():
         file = tmp_path / "build" / "site" / path[1:]
         file.parent.mkdir(parents=True, exist_ok=True)
@@ -302,7 +317,11 @@ def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
             if fails == "522":
                 status, content = 522, b""
             self.send_response(status)
-            self.send_header("Content-Security-Policy", policies[status != 522])
+            policy = compiler_policy if self.path == "/compiler/worker.js" else page_policy
+            if status != 522:
+                policy = (sent or {}).get(self.path, policy)
+            if policy:  # none at all, where a path is given an empty one
+                self.send_header("Content-Security-Policy", policy)
             self.send_header("Content-Length", str(len(content)))
             self.end_headers()
             if self.command != "HEAD":
@@ -343,12 +362,35 @@ def test_a_domain_that_does_not_serve_this_site_fails_the_deploy(tmp_path):
         assert done.returncode != 0, (path, answer)
 
 
-def test_a_page_without_its_header_fails_the_deploy(tmp_path):
-    """Also when a 522 before it had the header."""
-    for passing in ("", "522"):
-        done = _check_domain(tmp_path / f"passing{passing}", passing=passing,
-                             policies=("frame-ancestors 'none'", ""))
-        assert done.returncode != 0, passing
+def test_a_domain_that_sends_another_policy_fails_the_deploy(tmp_path):
+    """OH-558. The check once asked only for `frame-ancestors`, which the policy
+    before OH-246 had too. Also when a 522 before it had the right one."""
+    page_policy, compiler_policy = _built_policies()
+    for case, (path, policy) in enumerate([
+        ("/", ""),
+        ("/", "frame-ancestors 'none'"),
+        ("/", f"{page_policy}, frame-ancestors 'none'"),  # another added to it
+        ("/inpage/worker.js", "frame-ancestors 'none'"),
+        ("/compiler/worker.js", page_policy),  # its own rule not applied
+        ("/compiler/worker.js", f"{page_policy}, {compiler_policy}"),  # both, joined
+    ]):
+        for passing in ("", "522"):
+            done = _check_domain(tmp_path / f"{case}{passing}", passing=passing,
+                                 sent={path: policy})
+            assert done.returncode != 0, (path, policy, passing)
+            assert f"::error::{path} has not the policy" in done.stdout, done.stdout
+
+
+def test_a_policy_that_cannot_be_asked_for_is_named(tmp_path):
+    done = _check_domain(tmp_path, answers={"/inpage/worker.js": (404, b"")})
+    assert done.returncode != 0
+    assert "::error::/inpage/worker.js did not answer" in done.stdout, done.stdout
+
+
+def test_a_site_whose_headers_state_no_policy_fails_the_deploy(tmp_path):
+    """Else a domain that sends none would match it."""
+    nothing = dict.fromkeys(("/", "/inpage/worker.js", "/compiler/worker.js"), "")
+    assert _check_domain(tmp_path, headers="", sent=nothing).returncode != 0
 
 
 def test_a_file_that_differs_is_named(tmp_path):
```

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] The patch in this ticket applies to current origin/master, and equals commit c04dd2b8 on `oh-558-owner`
- [x] With it, tests/webui/test_pages_workflow.py passes; with the old step, its new tests fail
- [x] The new step's lines, run against the live site, tell the policy it sends from another one
- [x] The ticket is in-review with the owner, so no worker is handed it again before the push
- [ ] .github/workflows/pages.yml on origin/master compares the whole policy on all three paths (needs the owner's push)

**Note 2026-12-25:** Landing came back at refusal: not attempted again. The workers' token still has only the scopes gist, read:org and repo, and GitHub refuses a push of .github/workflows/ without `workflow`. What the owner does, from a checkout with a credential that has it: `git cherry-pick oh-558-owner`, push, tick the last milestone, set this done. It is in-review under `owner` meanwhile, since `open` had it handed out a second time.

Rechecked on origin/master 829aad38, whose two files are the ones the patch was made on: the patch above applies, and has the patch-id of c04dd2b8. tests/webui/test_pages_workflow.py: 21 passed with it; with master's old step under the new tests, 2 failed and 19 passed. The new lines alone, run against https://sim.haas-lab.com with curl 8.5.0, pass where `_headers` holds the policy the site sends today (the one from before OH-246) and fail on `/` where it holds the one master builds. So v0.1.1, the latest release, still sends the old policy, and the first release after OH-246 is the first real use of the step.

One limit: where a reply has two Content-Security-Policy header lines, this curl's `%header{}` gives the first only, so a second line would go unseen. Cloudflare's documentation says it joins the values of two matching rules with a comma, in one line, and the step does refuse that.
