---
id: OH-466
title: No CI run builds the cores with MSVC, so what only that compiler gets wrong
  is found by hand
status: in-review
priority: P2
owner: owner
created: '2026-12-24'
touches:
- .github/workflows/windows-cores.yml
- tests/rules/test_windows_cores_workflow.py
---

Found in OH-461. Every workflow here runs on Ubuntu, so tools/build_core.py's Windows half and the cores as MSVC compiles them are only ever tried on somebody's own machine. MSVC's optimiser made fmuls and fmulsu unsigned in core/avr, and two tests that catch it fail on Windows for it, which came out only when OH-448 was worked there; the same sources pass under gcc. The core code nearest in shape, a conditional choice between a sign-extended and a plain value, is in core/cortexm0/thumb2.cc and core/riscv32/exec.cc, and OH-461 did not check those under MSVC. Needs: a workflow on a windows runner that runs tools/build_core.py and then the core suites (tests/avr, tests/cortexm0, tests/riscv32, tests/rv32 and tests/i8086 to start with), run on a change under core/ or tools/build_core.py. Done when it is green on master, and a run on a branch with the old fractional multiply block put back is red on tests/avr. It also gives OH-461 its last milestone, a pass on a fresh Windows build. Pushing a file under .github/workflows needs a credential with the workflow scope, which the workers' does not have, so the push is the owner's.

## Milestones

- [x] 1. `.github/workflows/windows-cores.yml` is written: on a push that changes `core/` or `tools/build_core.py` it is to build the cores with `cl` on a Windows runner and run the five core suites. `actionlint` finds nothing in it.
- [x] 2. `tests/rules/test_windows_cores_workflow.py` passes with it, and fails without it, without `CXX: cl`, and with a suite or a path taken out.
- [x] 3. The patch in this ticket applies to origin/master, its test passes there, and an Opus critic has approved it.
- [ ] 4. The patch is on master, and the run on it is green.
- [ ] 5. A run on a branch with the old fractional multiply block put back is red on tests/avr.

## The patch

The workers' GitHub token has no `workflow` scope, so this is the owner's to push. It is also the one commit of the local branch `oh-466-owner` in the OpenHardware checkout on MOI's Linux machine.

1. Save the block below as `/tmp/oh466.diff`. Then, from a clean checkout:

   ```bash
   git fetch origin
   git switch --detach origin/master
   git apply /tmp/oh466.diff
   python -m pytest -q tests/rules/test_windows_cores_workflow.py
   git add .github/workflows/windows-cores.yml tests/rules/test_windows_cores_workflow.py
   git commit -m "ci: build the cores with MSVC and run their suites on Windows (OH-466)"
   git push origin HEAD:master
   gh run list --workflow windows-cores.yml
   ```

   The push starts the "Windows cores" run. Green is milestone 4, and OH-461's last one.
2. For milestone 5, put the old block back on a branch and push it. This push needs no `workflow` scope, so once the workflow is on master a worker can do it too:

   ```bash
   git fetch origin
   git switch -c msvc-old-multiply origin/master
   git show e88b9d6f -- core/avr/exec.cc | git apply -R --3way
   git commit -am "test: the multiply block MSVC gets wrong, to see Windows cores go red (OH-466)"
   git push origin msvc-old-multiply
   ```

   The run should fail in test_fractional_multiply.py, test_conformance.py and test_datasheet_edges.py, all in tests/avr. Then `git push origin --delete msvc-old-multiply`.

```diff
diff --git a/.github/workflows/windows-cores.yml b/.github/workflows/windows-cores.yml
new file mode 100644
index 00000000..d0946579
--- /dev/null
+++ b/.github/workflows/windows-cores.yml
@@ -0,0 +1,60 @@
+# OpenHardware - the cores as MSVC compiles them (OH-466)
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# Every other workflow runs on Ubuntu, and gcc gets right what MSVC's optimiser
+# got wrong in the AVR core's fmuls and fmulsu (OH-461).
+#
+# On every branch, so that a change can be tried here before it is on master.
+
+name: Windows cores
+
+on:
+  push:
+    branches: ["**"]
+    paths:
+      - "core/**"
+      - "CMakeLists.txt"
+      - "tools/build_core.py"
+      - "tests/avr/**"
+      - "tests/cortexm0/**"
+      - "tests/i8086/**"
+      - "tests/riscv32/**"
+      - "tests/rv32/**"
+      - ".github/workflows/windows-cores.yml"
+  workflow_dispatch:
+
+permissions:
+  contents: read
+
+jobs:
+  cores:
+    # Visual Studio 2022, whose MSVC 19.44 is one that has OH-461's fault.
+    # windows-2025 has Visual Studio 2026.
+    runs-on: windows-2022
+    timeout-minutes: 30
+    steps:
+      - uses: actions/checkout@v7
+        with:
+          persist-credentials: false
+
+      - uses: actions/setup-python@v7
+        with:
+          python-version: "3.14"
+
+      - run: pip install pytest==9.0.2
+
+      - run: python tools/build_core.py
+        env:
+          # With Ninja, CMake looks for c++ and g++ before cl, so a MinGW on
+          # the runner's PATH would be what built the cores.
+          CXX: cl
+
+      - name: It was MSVC, and which
+        shell: bash
+        run: |
+          grep -h 'COMPILER_VERSION ' build/CMakeFiles/*/CMakeCXXCompiler.cmake
+          grep -h 'COMPILER_ID "MSVC"' build/CMakeFiles/*/CMakeCXXCompiler.cmake
+
+      - run: python -m pytest -q -rs tests/avr tests/cortexm0 tests/i8086 tests/riscv32 tests/rv32
diff --git a/tests/rules/test_windows_cores_workflow.py b/tests/rules/test_windows_cores_workflow.py
new file mode 100644
index 00000000..525321d5
--- /dev/null
+++ b/tests/rules/test_windows_cores_workflow.py
@@ -0,0 +1,36 @@
+# SPDX-License-Identifier: MIT
+"""windows-cores.yml builds every core with MSVC and runs every core's suite (OH-466)."""
+
+from __future__ import annotations
+
+import yaml
+
+from tools import build_core
+
+WORKFLOW = build_core.REPO / ".github" / "workflows" / "windows-cores.yml"
+
+#: rv32's cases run on two cores, so it is no core's own suite.
+SUITES = {f"tests/{name}" for name in [*build_core.cores(), "rv32"]}
+
+
+def _workflow() -> dict:
+    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
+
+
+def test_the_cores_are_built_by_msvc_and_then_every_suite_runs():
+    job = _workflow()["jobs"]["cores"]
+    assert job["runs-on"].startswith("windows-")
+    commands = [step.get("run", "") for step in job["steps"]]
+    build = commands.index("python tools/build_core.py")
+    # Without it CMake may take a MinGW g++, and the run says nothing of MSVC.
+    assert job["steps"][build]["env"]["CXX"] == "cl"
+    after = " ".join(commands[build:]).split()
+    assert SUITES <= set(after[after.index("pytest"):])
+
+
+def test_a_change_to_a_core_its_build_or_its_suite_starts_a_run():
+    # YAML 1.1 reads the key `on` as true.
+    push = _workflow()[True]["push"]
+    assert push["branches"] == ["**"]
+    assert {"core/**", "CMakeLists.txt", "tools/build_core.py",
+            *(f"{suite}/**" for suite in SUITES)} <= set(push["paths"])
```

**Note 2026-12-24:** Nothing here has run on Windows. On Linux `actionlint` finds nothing, the five suites pass with pytest as the only package (1286 passed, 113 skipped, each for a toolchain, oracle or corpus that is absent), and the new test fails for each of 17 ways of breaking the workflow. With the sign taken out of both operands, which is what MSVC did, tests/avr fails in the three tests named above. The cores have changed since anybody is known to have built them on Windows, so a red first run may be a real fault and not the workflow's.

**Note 2026-12-24:** An Opus critic approved the patch and had two changes made. It runs on `windows-2022`, because that image has Visual Studio 2022, whose MSVC 19.44 OH-461 saw go wrong. `windows-2025` now has Visual Studio 2026; OH-461 saw the fault in that one's 19.50 and 19.51 too, but the image's exact compiler version was not found. And a step fails unless CMake says the compiler was MSVC: `CXX: cl` is there because CMake with Ninja looks for `c++` and `g++` first.
