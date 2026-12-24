---
id: OH-379
title: 'A pinned download that stops answering is found only while releasing: fetch
  every pin daily into an empty cache'
status: in-review
priority: P2
owner: owner
created: '2026-12-23'
---

Filed from MOI-2547. The instance is the 403 on framework-cmsis-atmel that stopped Pages run 51273453969 (OH-378). The site build fetches about 1 GB from 41 pinned URLs on other people's servers, and nothing asks whether they still answer. fetch_pinned only goes to the network when third_party/compiler-cache lacks the file, so on a machine that has built once a dead URL is never asked for again. The rules workflow runs on every push but never fetches a pin. The one build that starts with an empty cache is Pages, which runs on a release tag or by hand, so a withdrawn download is found while releasing.

The change: a daily scheduled workflow of its own, .github/workflows/pinned-downloads.yml, that runs a new tools/check_pinned_downloads.py. The checker collects every pin from build_compiler.py, build_site.py and site_licences.py by reading those modules, not from a second list, so a new pin is covered the day it is added. It gets each one through the build's own fetch into an empty temporary cache, with no compiling, so the size and sha256 are checked and a pin with its own route (the PlatformIO one) is tested by that route. It goes on past a failure, prints every pin that failed with its error, and exits non-zero if any did. A schedule runs only from the default branch, so it has to be on master.

Land it after OH-378: before that it is red every day for a known reason. All three files it claims are new, so it needs no other ticket's claim. The push adds a file under .github/workflows/, which needs a credential with GitHub's workflow scope; MOI's Linux workers' gh token has none (OH-346, OH-375), so a worker without it hands the push to the owner.

Proof it is done: tests/rules/test_pinned_downloads.py, with no network, fails if a pin of any of the three modules is left out, and shows one refused and one wrong-content pin both named in one run with a non-zero exit; and a run of the workflow on master gets every pin.

## Milestones

- [x] 1. tools/check_pinned_downloads.py finds every pin of the three modules by reading them, and the test fails when one is left out
- [x] 2. With no network, one refused pin and one wrong-content pin are both named in one run that exits non-zero, and the pins after them are still asked for
- [x] 3. A server that accepts and then says nothing fails its own pin instead of hanging the run
- [x] 4. A real run from this machine, starting from an empty cache, gets every pin, the PlatformIO one by the build's own route (OH-378)
- [x] 5. The daily workflow is written, with a test that it runs daily and runs the checker
- [ ] 6. A run of the workflow on master gets every pin

**Note 2026-12-24:** Milestones 4 and 5 reworded: OH-378 puts the PlatformIO route in tools/compiler_pins.py, with a fetch(pin) that raises on failure, agreed with its worker today. The checker calls that, so the workflow needs no copy of Pages' PlatformIO step. The checker imports compiler_pins, so it cannot land before OH-378.

**Note 2026-12-24:** Milestones 1 to 3 checked: tests/rules/test_pinned_downloads.py passes, and fails when any one of the three modules, or pins kept in a dict, is left out, when a failure exits 0, when the build's real cache is used, and when the PlatformIO route is skipped. With the silence limit taken out the silent-server test hangs.

**Note 2026-12-24:** Milestone 4 checked: a run of the checker as committed, from an empty cache on this machine, got all 41 pins in the first round, PlatformIO's among them, in 3m42s. The first real run took 30 minutes and got 40; the other one failed on "Temporary failure in name resolution" and answered curl straight after. So the checker asks once more at the end for each pin that failed, in a new cache, and fails only for a pin that fails twice.

**Note 2026-12-24:** Milestone 5 checked on the branch oh-379-owner: the workflow's test passes there, and fails on a weekly cron and when the checker is not what runs. Not covered: PlatformIO's own client gets no silence limit from the checker, so a hang there would end at the job's 60 minutes, with the other pins' results already printed. OH-388 is filed for the two pinned downloads that are in none of the three modules, the Uno's CAD archive and Blender.

**Note 2026-12-24:** Landing came back: the workflow was not pushed. This machine's GitHub token has the scopes gist, read:org and repo but not workflow, without which GitHub refuses a push that adds a file under .github/workflows/ (OH-346, OH-375). The checker and its other tests land without it. The workflow and its test are the owner's to push: commit e9548df7 on the local branch oh-379-owner in the Linux worker's OpenHardware clone, and the patch below. To land it: git apply the patch, commit it with (OH-379), run check_ticket_claims, and git push origin HEAD:master with a credential that has the workflow scope. Then start it once by hand, gh workflow run "Pinned downloads", and when gh run list -w "Pinned downloads" shows that run passed, tick milestone 6 and set the ticket done.

## Patch for the owner

Made with `git diff e9548df7~1 e9548df7 -- .github tests`. Apply it from the repository root with `git apply`.

```diff
diff --git a/.github/workflows/pinned-downloads.yml b/.github/workflows/pinned-downloads.yml
new file mode 100644
index 00000000..1b458d49
--- /dev/null
+++ b/.github/workflows/pinned-downloads.yml
@@ -0,0 +1,34 @@
+# OpenHardware - every pinned download, asked for once a day (OH-379)
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# The site build fetches about 1 GB from other people's servers, and asks for
+# a file only when its cache lacks it. The one build that starts with an empty
+# cache is Pages, which is a release, so without this a withdrawn download is
+# found while releasing.
+
+name: Pinned downloads
+
+on:
+  schedule:
+    - cron: "17 3 * * *"
+  workflow_dispatch:
+
+permissions:
+  contents: read
+
+jobs:
+  check:
+    runs-on: ubuntu-24.04
+    timeout-minutes: 60
+    steps:
+      - uses: actions/checkout@v7
+        with:
+          persist-credentials: false
+
+      - uses: actions/setup-python@v7
+        with:
+          python-version: "3.14"
+
+      - run: python tools/check_pinned_downloads.py
diff --git a/tests/rules/test_pinned_downloads.py b/tests/rules/test_pinned_downloads.py
index 72d76ea1..4bbfbced 100644
--- a/tests/rules/test_pinned_downloads.py
+++ b/tests/rules/test_pinned_downloads.py
@@ -14,6 +14,7 @@ import socket
 import threading
 
 import pytest
+import yaml
 
 from tools import (
     build_compiler, build_site, check_pinned_downloads, compiler_pins, site_licences)
@@ -162,3 +163,16 @@ def test_a_server_that_never_answers_fails_its_own_pin(served, monkeypatch, caps
     assert "1 of 2 pinned downloads failed twice:" in out
     assert f"FAILED {silent_at}/silent" in out
     assert f"ok     {at}/good" in out
+
+
+def test_the_workflow_asks_every_day():
+    workflow = yaml.safe_load((build_site.REPO / ".github" / "workflows"
+                               / "pinned-downloads.yml").read_text(encoding="utf-8"))
+    [schedule] = workflow[True]["schedule"]  # YAML 1.1 reads the key `on` as true
+    minute, hour, *days = schedule["cron"].split()
+    assert minute.isdigit() and hour.isdigit() and days == ["*", "*", "*"]
+    assert workflow["permissions"] == {"contents": "read"}
+    [job] = workflow["jobs"].values()
+    assert not {"if", "continue-on-error", "permissions"} & set(job)
+    [check] = [step for step in job["steps"] if "run" in step]
+    assert check == {"run": "python tools/check_pinned_downloads.py"}
```

**Note 2026-12-24:** The workflow and its test are applied on the local branch workflow-tickets, from origin/master a6575c1; the patch went on unchanged. tests/rules/test_pinned_downloads.py gives 8 passed there. tools/check_pinned_downloads.py and its test go to OH-388, which adds two pins to them, so this ticket's claims on them end in this commit. M6 waits for the push and a run of the workflow.

**Note 2026-12-24:** The first run on master, 51525619100 on 3e7396f, failed: 42 of the 43 pins answered, PlatformIO's among them, and Blender's (OH-388) got HTTP 403 from download.blender.org both times, 12 seconds apart. Milestone 6 stays open until that is settled in OH-388 and a run passes. This ticket's claim on .github/workflows/pinned-downloads.yml ends here: the workflow is on master.
