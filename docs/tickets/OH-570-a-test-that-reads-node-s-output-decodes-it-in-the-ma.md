---
id: OH-570
title: A test that reads node's output decodes it in the machine's encoding, so it
  fails where that is not UTF-8
status: blocked
priority: P2
owner: worker/oh-570
created: '2026-12-25'
---

Measured 2026-12-25 while checking OH-551. Under LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0, pytest tests/webui/test_board3d.py tests/webui/test_circuit.py tests/webui/test_bench_drive.py gives 20 failed, 221 passed, 8 skipped, each failure a UnicodeDecodeError from the ascii codec (8 in test_circuit.py, 12 in test_bench_drive.py). Under en_US.UTF-8 the same files give 241 passed, 8 skipped. The cause is subprocess.run(..., text=True) with no encoding, at test_circuit.py and test_bench_drive.py where node is run. Linux CI runs under UTF-8 and is not affected; Windows was not tried. Fix: pass encoding='utf-8' there, as test_every_number_a_part_publishes_crosses_into_the_renderer now does. Many other test files also pass text=True without an encoding. Of those, only test_board3d.py was run this way, and none of its tests failed; which of the rest fail is unknown.

This ticket claims neither file yet: the claim check refuses a second claim, and on 2026-12-25 OH-536 held tests/webui/test_circuit.py and OH-161 held tests/webui/test_bench_drive.py. Take it once both are done, and claim the two files then.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. Both files still have holders, read with tickets owner today: tests/webui/test_circuit.py is OH-536's (in progress) and tests/webui/test_bench_drive.py is OH-161's (in progress). In those two files the only places that run node are still test_circuit.py:222 and test_bench_drive.py:218, each with text=True and no encoding.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] Every test file that runs node has been run under LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0, and the ones that fail there and pass under UTF-8 are named here
- [x] tests/webui/test_circuit.py passes under the C locale with the fix, and fails there without it
- [x] tests/webui/test_bench_drive.py passes under the C locale with the fix, and fails there without it
- [x] tests/webui/test_bench_board_change.py, found by the first milestone, passes under the C locale with the fix, and fails there without it
- [x] The fix is on origin/master, or is in this ticket as a patch that applies to it, with the ticket it waits for named

**Note 2026-12-25:** Measured. Each of the 21 test files that run node was run under LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0 and again under C.UTF-8. Three fail only under C, all with UnicodeDecodeError: test_circuit.py (8 tests), test_bench_drive.py (12) and one this ticket did not name, test_bench_board_change.py (3). The other 18 give the same result under both. Tests that skip in a fresh worktree were run in a clone with another worktree's builds, models and board sources and this machine's compilers linked in. There 8 tests of test_compile_wasm.py fail under both, 7 on differing image bytes and one on a compiler message's text, with GCC 14.2 standing in for the pinned compiler. Still skipped, so not measured: 9 tests of test_compile_wasm.py and one of test_emulator.py (no SAMD Arduino core), 5 of test_board3d.py (no composed model with its vendor file beside it, and no fetched mesh), and one each of tests/cortexm0/test_exceptions.py and test_special_registers_v6m.py (no rp2040js).

Most of the 18 also run node with text=True and no encoding. They pass because what node prints there is ASCII today. They are left as they are.

**Note 2026-12-25:** The fix is written and waits for the files. It waits on OH-536 (tests/webui/test_circuit.py), OH-161 (tests/webui/test_bench_drive.py) and OH-597 (tests/webui/test_bench_board_change.py, open and claiming it since today). The three hunks do not depend on each other, so each can land as soon as its own file is free. The commit is c76befa9 on the local branch `oh-570-owner`; the same diff is below. With it, under both locales: test_circuit.py 95 passed, test_bench_drive.py 23 passed with nothing skipped, test_bench_board_change.py 18 passed. The line each hunk changes is still there, once, on every local `*owner*` and `*over*` branch that edits these files.

To land: claim the file or files, `git apply --3way` the diff, and run the three files with and without LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0.

```diff
diff --git a/tests/webui/test_bench_board_change.py b/tests/webui/test_bench_board_change.py
index 0914aad6..056aacf9 100644
--- a/tests/webui/test_bench_board_change.py
+++ b/tests/webui/test_bench_board_change.py
@@ -240,7 +240,7 @@ def run_page(directory: pathlib.Path, steps: list, runs=None, **case) -> list:
     listing.write_text(json.dumps({"steps": steps, "runs": runs, **views, **case}),
                        encoding="utf-8")
     done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
-                          capture_output=True, text=True, check=False, timeout=120)
+                          capture_output=True, encoding="utf-8", check=False, timeout=120)
     assert done.returncode == 0, done.stderr
     return json.loads(done.stdout.strip().splitlines()[-1])
 
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..fde79025 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -216,7 +216,7 @@ def run_page(directory: pathlib.Path, probe: str, case: dict) -> dict:
         "probe_resistor": str(resistor), "probe_mcp9808": str(mcp9808),
         "probe_twin": str(twin)}}), encoding="utf-8")
     done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
-                          capture_output=True, text=True, check=False, timeout=120)
+                          capture_output=True, encoding="utf-8", check=False, timeout=120)
     assert done.returncode == 0, done.stderr
     return json.loads(done.stdout.strip().splitlines()[-1])
 
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..0f541d16 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -219,7 +219,7 @@ def run(tmp_path: pathlib.Path, body: str) -> dict:
         f"const MCP_WIRES = {json.dumps(MCP_WIRES)};\n"
         + textwrap.dedent(body),
         encoding="utf-8")
-    done = subprocess.run([node, str(script)], capture_output=True, text=True)
+    done = subprocess.run([node, str(script)], capture_output=True, encoding="utf-8")
     if done.returncode != 0:
         raise AssertionError(f"node exited {done.returncode}\n{done.stderr}")
     # node warns about module type on stderr for a file outside any package;
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tests/webui/test_circuit.py, OH-161 to stop claiming tests/webui/test_bench_drive.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
