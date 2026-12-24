---
id: OH-472
title: The AVR core's reg, set_reg and pc wrap a number past their width
status: in-progress
priority: P2
owner: worker/oh-472
created: '2026-12-24'
touches:
- core/avr/abi.py
- tests/avr/test_memory_calls.py
---

Found in OH-467. core/avr/abi.py passes the arguments of `reg`, `set_reg` and the `pc` setter straight to ctypes, which keeps their low bits, and an index past r31 reads 0. Measured 2026-12-24 on the core with OH-467's change: with 7 in r0, `reg(256)` and `reg(-256)` answer 7 and `reg(32)` answers 0; `set_reg(257, 5)` writes r1; `set_reg(2, 0x1FF)` leaves 0xFF; `pc = 2**32 + 3` leaves 3. OH-467 checks the memory calls and `configure` in Python before ctypes sees them, and these three want the same. A PC past the end of program memory that fits its argument, like 64 on a machine of 64 words, stays allowed here: the step that fetches from it is what should refuse. Done when an index outside 0 to 31, a register value wider than a byte and a PC wider than 32 bits are each refused, with a test per call in tests/avr that fails without it. Files it needs, held by other tickets when this was filed: core/avr/abi.py, after OH-467 and the tickets ahead of it in the AVR landing order.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs core/avr/abi.py, which was unclaimed when the batch took this ticket, but OH-443 (the Uno's SPI, in progress) claimed it on origin/master before the take could be pushed, and the claim check refused it. Nothing was changed. Take it once OH-443 is done.

## Milestones

- [ ] `reg` and `set_reg` refuse an index outside 0 to 31, and r0 and r31 still answer
- [ ] `set_reg` refuses a value outside 0 to 255 and leaves the register as it was
- [ ] The `pc` setter refuses a value outside 32 bits and leaves the PC as it was, and still takes one past the end of program memory
- [ ] There is a test per call in tests/avr, and each fails with its check removed
- [ ] The whole pytest suite and the checkers pass on the change
