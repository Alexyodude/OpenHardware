---
id: OH-461
title: MSVC's optimiser makes the AVR core's fmuls and fmulsu unsigned, so two tests
  fail on Windows
status: in-progress
priority: P2
owner: worker/oh-461
created: '2026-12-24'
touches:
- tests/avr/test_fractional_multiply.py
- core/avr/exec.cc
---

Found in OH-448, on master at 7239fba built with MSVC 14.44.35207 through tools/build_core.py (/O2 /Ob2). fmuls 0xFF, 0xFF gives R1:R0 = 0xFC02 and the manual says 0x0002; fmulsu 0xFF, 0x02 gives 0x03FC for 0xFFFC. tests/avr/test_conformance.py::test_nothing_the_core_executes_disagrees_with_the_oracle and tests/avr/test_datasheet_edges.py::test_the_fractional_multiplies_follow_the_manual fail for it. The C++ in core/avr/exec.cc is right: the same sources built with /Od, with /O1, and with /O2 /d2SSAOptimizer- all give the right answers, and /O2 with /Ob2 or /Ob1 does not, so the compiler drops the sign of 'left_signed ? static_cast<int8_t>(rd) : rd' and of its twin for Rr. Done when the block is written in a shape this compiler gets right, with a comment saying why, and both tests pass on a fresh Windows build. Prefer that to turning the optimiser down for the whole core.

## Milestones

- [x] The fault is reproduced outside the core: a small program with the same block, built by MSVC 19.44 at /O2 /Ob2, gives wrong signed products, and at /Od none.
- [x] The new shape gives the right product for all 256 by 256 operands of fmul, fmuls and fmulsu in that program, at /O2 /Ob2, /O2 /Ob1 and /O1, on MSVC 19.43, 19.44, 19.50 and 19.51.
- [ ] core/avr/exec.cc has that shape with a comment saying why, and every operand pair of the three instructions stepped through the built core matches the manual: a test in tests/avr passes.
- [ ] tests/avr, the rest of the suite and every checker of tools/checkall.py pass on the change on top of origin/master.
- [ ] tests/avr/test_conformance.py and tests/avr/test_datasheet_edges.py pass on a fresh Windows build.

**Note 2026-12-24:** Reproduced away from the core on Compiler Explorer, which runs MSVC's output: a thirty-line program with a renamed copy of the block, swept over every operand pair. MSVC 19.43, 19.44, 19.50 and 19.51 all get it wrong at /O2 /Ob2, so a newer compiler is no way out. Casting both arms to int does not help, and an if in place of the ternary is wrong at /O1 as well. Subtracting twice the sign bit where the operand is signed is right in all of them, at /O2 /Ob2, /O2 /Ob1 and /O1. core/avr/exec.cc is still OH-438's; its timer 1 is committed on its branch and not on master.

**Note 2026-12-24:** The fix is written, tested and reviewed, and waits for `core/avr/exec.cc`, which OH-441 claimed at 19:32 when OH-438 gave it back. OH-440, OH-439 and OH-443 are queued for the same file. This change is four lines in the fractional multiply block, which none of them is about, so it can go in between any two. It adds nothing to the ABI, so nobody renumbers for it. In a copy of master with the patch in, the test passes, it fails with the sign taken out of `left`, and the whole suite and every checker that runs here pass. No Windows build was run: this host is Linux, and the MSVC results above are from a reduced program on Compiler Explorer.

## The patch

```diff
diff --git a/core/avr/exec.cc b/core/avr/exec.cc
index dbd91840..7310077f 100644
--- a/core/avr/exec.cc
+++ b/core/avr/exec.cc
@@ -846,8 +846,11 @@ StepResult step(Cpu& cpu) {
         const uint8_t rr = cpu.reg(16 + (encoding & 0x07));
         const bool left_signed = (encoding & 0x0080) != 0;
         const bool right_signed = (encoding & 0x0088) == 0x0080;
-        const int left = left_signed ? static_cast<int8_t>(rd) : rd;
-        const int right = right_signed ? static_cast<int8_t>(rr) : rr;
+        // Not `left_signed ? static_cast<int8_t>(rd) : rd`: MSVC's optimiser
+        // (19.43 to 19.51, /O2) drops the sign from that, and from the same
+        // thing written with `if`. Bit 7 weighs -128 in place of 128 instead.
+        const int left = rd - (left_signed ? (rd & 0x80) * 2 : 0);
+        const int right = rr - (right_signed ? (rr & 0x80) * 2 : 0);
         set_fractional_product(cpu, static_cast<uint16_t>(left * right));
         return StepResult::Ok;
     }
diff --git a/tests/avr/test_fractional_multiply.py b/tests/avr/test_fractional_multiply.py
new file mode 100644
index 00000000..108d8650
--- /dev/null
+++ b/tests/avr/test_fractional_multiply.py
@@ -0,0 +1,34 @@
+# OpenHardware — every operand pair of the three fractional multiplies.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+"""All 65,536 operand pairs of `fmul`, `fmuls` and `fmulsu`.
+
+`test_datasheet_edges.py` holds the rows where the three differ. This one is
+exhaustive because a compiler got the sign wrong for some operands and not for
+others: which ones changed with MSVC's flags and version (OH-461).
+"""
+
+def signed(byte: int) -> int:
+    return byte - 0x100 if byte & 0x80 else byte
+
+
+def test_every_operand_pair_gives_the_manuals_product(cpu):
+    for name, encoding, left_signed, right_signed in (
+        ("fmul", 0x0308, False, False),
+        ("fmuls", 0x0380, True, True),
+        ("fmulsu", 0x0388, True, False),
+    ):
+        cpu.write_program(0, encoding | (23 - 16) << 4)
+        wrong = []
+        for left in range(256):
+            cpu.set_reg(23, left)
+            a = signed(left) if left_signed else left
+            for right in range(256):
+                cpu.set_reg(16, right)
+                cpu.pc = 0
+                cpu.step()
+                b = signed(right) if right_signed else right
+                if cpu.reg(1) << 8 | cpu.reg(0) != a * b * 2 & 0xFFFF:
+                    wrong.append((hex(left), hex(right)))
+        assert not wrong, f"{name}: {len(wrong)} wrong, first {wrong[:3]}"
```
