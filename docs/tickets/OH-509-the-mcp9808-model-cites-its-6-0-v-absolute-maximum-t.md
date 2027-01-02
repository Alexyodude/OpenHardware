---
id: OH-509
title: The MCP9808 model cites its 6.0 V absolute maximum to the wrong page
status: blocked
priority: P2
owner: worker/oh-509
created: '2026-12-25'
---

Found while fixing OH-492. `webui/devices/mcp9808.py` gives the MCP9808's 6.0 V absolute maximum as DS25095A p.2, twice: in the docstring of `hold` and in the refusal it raises for a VDD above 5.5 V, which a user reads. The datasheet states it on p.3, under Absolute Maximum Ratings, on the same page as the 2.7 V to 5.5 V operating range the same sentence cites correctly.

What would be right: both say p.3. Open DS25095A and check the page before changing it, and look for a test that quotes the message. The fix needs only `webui/devices/mcp9808.py`, and OH-161 claims that file while it is open, so this ticket names no touches: take it once OH-161 is done, and claim the file then.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: waits for OH-161, which is in progress and claims webui/devices/**, where the fix is (webui/devices/mcp9808.py). Nothing was changed. tests/webui/test_mcp9808.py asserts on the refusal message and is the place for the page test.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] The page that states the 6.0 V maximum is read in DS25095A itself, by the page number printed on it
- [x] Every other p.2, p.3 and p.4 citation in webui/devices/mcp9808.py is checked against the same copy
- [x] The refusal for a VDD above 5.5 V and the docstring of `hold` both cite p.3, held by a test in tests/webui/test_mcp9808.py that fails on the code before
- [x] tests/webui/test_mcp9808.py and the tests that drive the part pass with the change
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-25

The change is written, tested and reviewed. It waits only for OH-161, which is in
progress and claims both files: `webui/devices/**` and
`tests/webui/test_mcp9808.py`. No other waiting patch touches either file.

- **The page.** DS25095A (the copy OH-161 worked from, sha256 9578bb72...) states
  "VDD ... 6.0V" under Absolute Maximum Ratings on the page whose footer reads
  DS25095A-page 3. The sentence the refusal quotes is beside it. Printed p.2 is
  the block diagram and gives no voltage.
- **The others.** Each p.3 and p.4 citation in the model is right: tCONV, VPOR and
  the 2.7 V to 5.5 V range on p.3, the -40 to +125 C range on p.4.
- **The old test held the mistake.** It asked for "p.2" in the refusal, so the fix
  alone fails it. It now asks for "range (p.3)" and "6.0 V (p.3)" in the refusal
  and "6.0 V (p.3)" in the docstring of `hold`. It fails on the code before, and
  with either half of the fix taken out.
- **Tests.** 502 passed, 82 skipped in test_mcp9808, test_board_run,
  test_bench_drive, test_circuit, test_board3d and the C3, C5 and C6 board tests;
  the skips are for toolchains and fetched files not here.
- **Review.** A sonnet architect who did not write it approved it.

To land it once OH-161 is done or lends the two files: claim both, apply the patch
below with `git apply --3way` (or cherry-pick the local branch `oh-509-owner`),
run `pytest tests/webui/test_mcp9808.py`, and land.

## The patch

```diff
diff --git a/tests/webui/test_mcp9808.py b/tests/webui/test_mcp9808.py
index dbde809e..3080227c 100644
--- a/tests/webui/test_mcp9808.py
+++ b/tests/webui/test_mcp9808.py
@@ -137,8 +137,11 @@ def test_vdd_bounds_the_part_answers_within():
         with pytest.raises(DeviceRefusal) as caught:
             part(vdd=vdd)
         assert repr(vdd) in str(caught.value), vdd
-        assert "p.3" in str(caught.value) and "p.2" in str(caught.value), vdd
+        # Both the range and the absolute maximum are on DS25095A p.3.
+        assert "range (p.3)" in str(caught.value), vdd
+        assert "6.0 V (p.3)" in str(caught.value), vdd
         assert "below the 6.0 V" not in str(caught.value), "false at 6.0 V and above"
+    assert "6.0 V (p.3)" in mcp9808.Mcp9808.hold.__doc__
 
 
 def test_dropping_below_vpor_resets_the_pointer():
diff --git a/webui/devices/mcp9808.py b/webui/devices/mcp9808.py
index ed6f3f80..1d4f5336 100644
--- a/webui/devices/mcp9808.py
+++ b/webui/devices/mcp9808.py
@@ -194,7 +194,7 @@ class Mcp9808:
         Refused, with the values: a strap that is not A2 A1 A0 (0 to 7), and
         a VDD from VPOR up to 2.7 V, where DS25095A describes nothing, and
         one above 5.5 V, past the operating range (p.3); the absolute maximum
-        is 6.0 V (p.2) and "functional operation of the device at those or any
+        is 6.0 V (p.3) and "functional operation of the device at those or any
         other conditions above those indicated in the operational listings
         ... is not implied". Below VPOR the part is
         unpowered and its registers return to power-on (5.3, p.33).
@@ -221,7 +221,7 @@ class Mcp9808:
         if vdd > VDD_MAX:
             raise DeviceRefusal(
                 f"MCP9808 VDD {vdd!r} V is past the 2.7-5.5 V operating range "
-                f"(p.3); the absolute maximum is 6.0 V (p.2), and 'functional "
+                f"(p.3); the absolute maximum is 6.0 V (p.3), and 'functional "
                 f"operation of the device at those or any other conditions "
                 f"above those indicated in the operational listings ... is not "
                 f"implied': refused rather than guessed")
```

**Note 2026-12-25:** Waits for OH-161, which claims webui/devices/** and tests/webui/test_mcp9808.py. The reviewed commit is on the local branch oh-509-owner and in full under The patch. Files to claim: webui/devices/mcp9808.py, tests/webui/test_mcp9808.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/devices/mcp9808.py, OH-161 to stop claiming tests/webui/test_mcp9808.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
