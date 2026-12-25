---
id: OH-566
title: The Cortex-M decoder prints .word for sadd16 and its five siblings
status: done
priority: P3
owner: worker/batch-oh-560
created: '2026-12-25'
touches:
- core/cortexm0/disasm.py
- tests/cortexm0/test_thumb2_disasm.py
---

Found in OH-552. `core/cortexm0/disasm.py` answers `.word` for six DSP instructions the core runs: `sadd16`, `qadd16`, `shadd16`, `uadd16`, `uqadd16` and `uhadd16`. For example `fa91 f203` is `sadd16 r2, r1, r3` to arm-none-eabi-objdump and `.word` here.

`_wide_register` sends the whole op=0b001 column to the REV/REV16/RBIT/REVSH branch, and returns None there when hw2 bits 7:6 are not 0b10. The add16 family shares that column with those bits 0b00 and 0b01, so it never reaches `_wide_dsp_register`, which has its names.

The fix, tried in a clone over OH-552's change: all six are then named, and tests/cortexm0 passes (425 passed, 12 skipped), with `test_the_generator_still_draws_the_committed_vectors` among them, because `UNVECTORED` holds all of `DSP_FORMS`. It still needs a test that names the six.

```diff
diff --git a/core/cortexm0/disasm.py b/core/cortexm0/disasm.py
index fd0c4a7d..f2160234 100644
--- a/core/cortexm0/disasm.py
+++ b/core/cortexm0/disasm.py
@@ -543,10 +543,8 @@ def _wide_register(hw1: int, hw2: int) -> str | None:
     # decoding rather than about which copy to believe.
     if ((hw1 >> 7) & 1) == 1 and kind == 0b1000 and ((hw1 >> 4) & 0b111) == 0b011:
         return f"clz	{_reg(rd)}, {_reg(rn)}"
-    if ((hw1 >> 7) & 1) == 1 and ((hw1 >> 4) & 0b111) == 0b001:
+    if ((hw1 >> 7) & 1) == 1 and ((hw1 >> 4) & 0b111) == 0b001 and kind >> 2 == 0b10:
         names = ("rev.w", "rev16.w", "rbit", "revsh.w")
-        if kind >> 2 != 0b10:
-            return None
         return f"{names[kind & 0b11]}	{_reg(rd)}, {_reg(rn)}"
     if (hw1 >> 7) & 1:
         return _wide_dsp_register(hw1, hw2)
```

**Done when** the six forms disassemble by name in tests/cortexm0/test_thumb2_disasm.py, and tests/cortexm0 passes.

**Note 2026-12-25:** Fixed and landed as 57c2e4d8: only the four REV forms take the REV branch in core/cortexm0/disasm.py, so sadd16, qadd16, shadd16, uadd16, uqadd16 and uhadd16 are named. Test: six rows in NAMED, plus the column's two unallocated prefixes as refusals, in tests/cortexm0/test_thumb2_disasm.py.
