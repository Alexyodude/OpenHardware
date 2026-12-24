---
id: OH-470
title: A pad a timer toggles, or sets on a match outside PWM, reads its PORTx bit
  through PINx
status: in-progress
priority: P2
owner: worker/oh-470
created: '2026-12-24'
---

Left out of OH-449, whose change computes the pad's level from the count in the PWM modes with COM 2 or 3, on timers 0 and 2. Two uses of the compare output still read the PORTx bit through PINx: a toggle (COM 01), in normal and CTC modes and on OC0A and OC2A in PWM modes 5 and 7, and a set or clear on match (COM 2 or 3) in normal and CTC modes. Neither can be computed from the count, because the level depends on what earlier matches did, so they need a latched OCnx bit per pad that the tick writes, as the silicon has. The same latch would give the exact level after a program writes OCRnx, TCNTn or the mode inside a period, which OH-449 computes as if the new values had always held, and FOCnx in the non-PWM modes. Done when a pad at COM 01 in CTC reads as a square wave of 2 * (OCRnA + 1) ticks through PINx, COM 2 and 3 in CTC read low and high after the first match, and the PWM tests in tests/avr/test_compare_output.py still pass. Arduino's analogWrite and tone use none of these; a sketch that sets the registers itself does. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc}, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. core/avr/{cpu.h,cpu.cc} are claimed by OH-440 (in-progress), and this goes on top of OH-449, which is blocked and not on master (local branch oh-449-owner, patch in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [ ] A pad at COM 01 in CTC reads through PINx as a square wave of 2 * (OCRnA + 1) ticks, on timer 0 and on timer 2.
- [ ] In CTC and in normal mode COM 2 reads low, and COM 3 high, from the first match on, and neither moves at a later one.
- [ ] OC0A and OC2A at COM 01 in PWM modes 5 and 7 toggle at a match with OCRnA.
- [ ] FOCnx in a mode that is not PWM moves the pad as a match does and raises no flag; in a PWM mode it does nothing.
- [ ] A write of OCRnx, TCNTn or the mode inside a period leaves the pad where the last match put it until the next one.
- [ ] The PWM tests in tests/avr/test_compare_output.py (OH-449) still pass, and so do the rest of tests/avr and the checkers.
