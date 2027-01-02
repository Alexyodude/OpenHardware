---
id: OH-703
title: 'Upstream renamed its .cc files to .cpp: rules is red on every push, and the
  x86 board is left out of the build'
status: open
priority: P1
created: '2027-01-01'
touches:
- webui/parts/schemas/*.json
- patches/0002-bsim-i8086-board-x86.patch
- tests/rules/test_patch_0002.py
- tools/draft_part_schemas.py
- docs/picsimlab-reference.md
- rules/licence-hygiene.md
- rules/upstream-sync.md
- webui/picsimlab.py
---

From MOI-3621. Every rules run on master since 2027-01-01 is red (first: 53146121772 on f8e1005b; 98 runs when this was filed). "check_part_schemas" reports 12 problems, all "source file src/parts/*.cc does not exist", and GitHub skips the nine steps after it, the whole test suite included. The commits are not at fault.

THE CAUSE. Upstream lcgamboa/picsimlab renamed 178 files from .cc to .cpp in ffcaf9f951ddbe95164f5389010072d42fc92578 (dated 2026-12-31, pushed after that day's green run). This repository follows upstream's newest commit on purpose (rules/upstream-sync.md section 4), so pinning the old one is not the fix.

A SECOND BREAK, WHICH NO CHECK REPORTS. Patch 0002 still applies, but it adds `board_x86.cc` and `bsim_i8086.cc`, and upstream's src/Makefile.Common now builds `boards/board*.cpp` and `sim_backend/bsim*.cpp`. With today's patch make lists 143 objects and neither of the two, with no error: the x86 board is silently left out. With the patch below it lists 145, both included. x86-board-probe.yml is the one workflow that builds the board without being asked. It starts on a push to the files it names, or by hand, and never daily.

THE CHANGE, tried against upstream 3c4f1cf9 with tools/check_part_schemas.py unchanged: it passes.

1. The `source` of 12 files in webui/parts/schemas/. The line numbers move too: none of the 12 pointed at its preferences line any more, already before the rename. Each new line was read and holds the `snprintf(prefs, ...)` call, with the fields in the order the schema has.

```
buzzer.json              src/parts/output_Buzzer.cpp:173
dc_motor.json            src/parts/output_dcmotor.cpp:334
lcd_hd44780.json         src/parts/output_LCD_hd44780.cpp:239
ldr.json                 src/parts/input_LDR.cpp:245
led_matrix.json          src/parts/output_LED_matrix.cpp:177
leds.json                src/parts/output_LEDs.cpp:224
potentiometers.json      src/parts/input_pot.cpp:258
push_buttons.json        src/parts/input_push_buttons.cpp:381   (its `verified` text names the line too)
rgb_led.json             src/parts/output_RGB_LED.cpp:159
servo_motor.json         src/parts/output_servo.cpp:166
step_motor.json          src/parts/output_step.cpp:409
ultrasonic_hc_sr04.json  src/parts/input_hcsr04.cpp:227
```

Upstream can move before this lands: read each line again.

2. The patch below (`git apply --unidiff-zero`): 0002's two sources become .cpp, and a new test fails when upstream's wildcards build none of them. With the old names that test fails and the other 12 in its file pass.

Run tests/rules/test_patch_0002.py with pytest's --basetemp outside any git repository: inside one, `git apply` skips the patch without a word and four tests fail for that reason alone.

Done when the rules run on GitHub gets through every step, and x86-board-probe, which the push starts because it touches patches/, is green.

NOT SHOWN YET: the whole suite, as the PC this was tried on has no compiler for the cores (all of tests/rules passed but one test that needs the board packages), and x86-board-probe, last green on 2026-12-26. Upstream has changed Makefile.NOGUI and rcontrol since. A red for another reason is its own ticket.

NOT HERE. patches/README.md names the old files on lines OH-372 claims; the edit is noted there. About 20 comments in webui/, tools/ and the workflows still cite `rcontrol.cc:<line>` and the like; no check reads them. lib/lxutils.cc is another project's file (lxrad_nogui) and keeps its name.

TURNED DOWN: pinning upstream, running the job again, and letting check_part_schemas accept either ending.

```diff
diff --git a/docs/picsimlab-reference.md b/docs/picsimlab-reference.md
index d30dbe88..f1b060ec 100644
--- a/docs/picsimlab-reference.md
+++ b/docs/picsimlab-reference.md
@@ -80 +80 @@ it, and only the dev-time rule checkers want it:
-| `tools/draft_part_schemas.py` | `src/parts/*.cc` |
+| `tools/draft_part_schemas.py` | `src/parts/*.cpp` |
diff --git a/patches/0002-bsim-i8086-board-x86.patch b/patches/0002-bsim-i8086-board-x86.patch
index 61ebb7c7..227ee1cd 100644
--- a/patches/0002-bsim-i8086-board-x86.patch
+++ b/patches/0002-bsim-i8086-board-x86.patch
@@ -46 +46 @@ index 0000000..2ce5559
-diff --git a/src/boards/board_x86.cc b/src/boards/board_x86.cc
+diff --git a/src/boards/board_x86.cpp b/src/boards/board_x86.cpp
@@ -50 +50 @@ index 0000000..b8bed35
-+++ b/src/boards/board_x86.cc
++++ b/src/boards/board_x86.cpp
@@ -397 +397 @@ index 0000000..c1aadec
-diff --git a/src/sim_backend/bsim_i8086.cc b/src/sim_backend/bsim_i8086.cc
+diff --git a/src/sim_backend/bsim_i8086.cpp b/src/sim_backend/bsim_i8086.cpp
@@ -401 +401 @@ index 0000000..fb05709
-+++ b/src/sim_backend/bsim_i8086.cc
++++ b/src/sim_backend/bsim_i8086.cpp
diff --git a/rules/licence-hygiene.md b/rules/licence-hygiene.md
index 19a040fe..244272d1 100644
--- a/rules/licence-hygiene.md
+++ b/rules/licence-hygiene.md
@@ -69 +69 @@ The second is the one that matters. Without this check, pasting a function out
-of `src/parts/output_LEDs.cc` into `webui/` would be invisible.
+of `src/parts/output_LEDs.cpp` into `webui/` would be invisible.
diff --git a/rules/upstream-sync.md b/rules/upstream-sync.md
index 39574c07..cdee6182 100644
--- a/rules/upstream-sync.md
+++ b/rules/upstream-sync.md
@@ -69 +69 @@ The analog solver remains the one planned change with no purely additive form:
-it needs `src/lib/spareparts.cc` to have shared-node semantics it does not
+it needs `src/lib/spareparts.cpp` to have shared-node semantics it does not
diff --git a/tests/rules/test_patch_0002.py b/tests/rules/test_patch_0002.py
index 7f361dfc..a170b89d 100644
--- a/tests/rules/test_patch_0002.py
+++ b/tests/rules/test_patch_0002.py
@@ -41 +41 @@ NEW_SOURCES = [
-    "src/sim_backend/bsim_i8086.cc",
+    "src/sim_backend/bsim_i8086.cpp",
@@ -43 +43 @@ NEW_SOURCES = [
-    "src/boards/board_x86.cc",
+    "src/boards/board_x86.cpp",
@@ -94,0 +95,13 @@ def test_0002_applies_after_0001_and_adds_only_new_files(patched):
+def test_upstreams_makefile_builds_the_new_sources(patched):
+    # 0002 edits no makefile: it relies on upstream's wildcards. Upstream's
+    # ffcaf9f renamed .cc to .cpp there, and a source no wildcard matches is
+    # left out of the build without an error while this file's other tests pass.
+    makefile = (patched / "src/Makefile.Common").read_text(encoding="utf-8")
+    globs = re.findall(r"\$\(wildcard ([^)]+)\)", makefile)
+    built = {path.relative_to(patched).as_posix()
+             for glob in globs for path in (patched / "src").glob(glob)}
+    left_out = [rel for rel in NEW_SOURCES
+                if not rel.endswith(".h") and rel not in built]
+    assert not left_out, f"upstream's wildcards {globs} build none of {left_out}"
+
+
@@ -113 +126 @@ def _compile(gxx, include, tree, tmp_path):
-    files = [str(tree / rel) for rel in NEW_SOURCES if rel.endswith(".cc")]
+    files = [str(tree / rel) for rel in NEW_SOURCES if rel.endswith(".cpp")]
@@ -139 +152 @@ def test_probe_fails_when_an_override_is_missing(upstream, tmp_path):
-    source = tree / "src/sim_backend/bsim_i8086.cc"
+    source = tree / "src/sim_backend/bsim_i8086.cpp"
diff --git a/tools/draft_part_schemas.py b/tools/draft_part_schemas.py
index 2ec0fbbf..6296d8ea 100644
--- a/tools/draft_part_schemas.py
+++ b/tools/draft_part_schemas.py
@@ -63 +63 @@ def part_names(root: pathlib.Path) -> dict[pathlib.Path, str]:
-    for source in sorted(root.glob("*.cc")):
+    for source in sorted(root.glob("*.cpp")):
@@ -99 +99 @@ def _classify(arg: str) -> dict:
-    the name -- nine parts use that array, and in `input_hcsr04.cc` element 0
+    the name -- nine parts use that array, and in `input_hcsr04.cpp` element 0
diff --git a/webui/picsimlab.py b/webui/picsimlab.py
index e0eef26e..f7b03092 100644
--- a/webui/picsimlab.py
+++ b/webui/picsimlab.py
@@ -26 +26 @@ reads `src/lib/board.h`, `tools/draft_part_schemas.py` scrapes
-`src/parts/*.cc`. Keeping them apart is what lets a user run the UI without
+`src/parts/*.cpp`. Keeping them apart is what lets a user run the UI without
```

**Note 2027-01-01:** On the PC this was tried on, about 10 tests of the whole suite also said a built ESP32 image is not the committed one (`blink.bin is not this sketch's build`, e.g. tests/webui/test_feather_esp32c6_board.py). None was seen to involve a file this ticket changes, and the cause was not looked into. If the rules run on GitHub shows them too, they are a ticket of their own.
