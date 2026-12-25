---
id: OH-567
title: No test holds RBIT, or CLZ of zero, on the Armv7E-M core
status: done
priority: P3
owner: worker/batch-oh-560
created: '2026-12-25'
touches:
- tests/cortexm0/test_thumb2_exec.py
---

Found in OH-552. No test holds what the Armv7E-M core answers for `RBIT`, or for `CLZ` of zero. A core whose `RBIT` returns its input unchanged passes all of tests/cortexm0 (423 passed), and so does one whose `CLZ` of zero gives 31 (425 passed). Both were run as mutants in clones.

The vectors miss them by chance: `mutate` fills a family's sixty cases from its first hit, so a rare form gets sixty cases or none, and this seed lands on neither `clz` nor `rbit`. No group draws them. The one `CLZ` in a trace, in probe.bin, has a nonzero operand (`value | 1u`).

A hand-written test, which passes on the core as it is and fails on both mutants. It goes in tests/cortexm0/test_thumb2_exec.py, which OH-552 claims until it is done:

```diff
diff --git a/tests/cortexm0/test_thumb2_exec.py b/tests/cortexm0/test_thumb2_exec.py
index 7dbb18f6..61a3d860 100644
--- a/tests/cortexm0/test_thumb2_exec.py
+++ b/tests/cortexm0/test_thumb2_exec.py
@@ -278,6 +278,19 @@ def run_one(cpu, halfwords: list[int], regs: list[int] | None = None,
     cpu.set_regs(start, apsr)
 
 
+def test_clz_and_rbit_give_the_count_and_the_mirror(m4):
+    """No vector, group or trace holds an `RBIT`, and the one `CLZ` in a trace
+    never counts a zero word, which is the case that gives 32."""
+    for halfwords, value, want in (
+            ([0xFAB1, 0xF081], 0, 32), ([0xFAB1, 0xF081], 0x00010000, 15),
+            ([0xFAB1, 0xF081], 0x80000000, 0),
+            ([0xFA91, 0xF0A1], 1, 0x80000000),
+            ([0xFA91, 0xF0A1], 0x12345678, 0x1E6A2C48)):
+        run_one(m4, halfwords, [0, value] + [0] * 14)
+        m4.step()
+        assert m4.get_regs().r[0] == want, (halfwords, hex(value))
+
+
 def test_a_rotated_immediate_sets_carry_from_its_top_bit(m4):
     """`movs.w r0, #0x80000000` -- imm12 0x400, 0x80 rotated right by 8 --
     with C clear must leave C set: ThumbExpandImm_C's carry out is bit 31 of
```

**Done when** tests/cortexm0 fails for each of the two mutants and passes on the core.

**Note 2026-12-25:** Landed as 8fca4534: test_clz_and_rbit_give_the_count_and_the_mirror in tests/cortexm0/test_thumb2_exec.py. It fails on both mutants this ticket names, RBIT returning its input and CLZ of zero giving 31, as reported before landing (mutants not rerun at landing). tests/cortexm0 at landing: 426 passed, 12 skipped.
