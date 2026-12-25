---
id: OH-470
title: A pad a timer toggles, or sets on a match outside PWM, reads its PORTx bit
  through PINx
status: done
priority: P2
owner: worker/oh-470
created: '2026-12-24'
touches:
- tests/avr/test_compare_latch.py
- tests/avr/test_compare_output.py
- tests/avr/test_pin_interrupts.py
- core/avr/cpu.cc
- core/avr/cpu.h
- webui/boards/atmega328p.py
---

Left out of OH-449, whose change computes the pad's level from the count in the PWM modes with COM 2 or 3, on timers 0 and 2. Two uses of the compare output still read the PORTx bit through PINx: a toggle (COM 01), in normal and CTC modes and on OC0A and OC2A in PWM modes 5 and 7, and a set or clear on match (COM 2 or 3) in normal and CTC modes. Neither can be computed from the count, because the level depends on what earlier matches did, so they need a latched OCnx bit per pad that the tick writes, as the silicon has. The same latch would give the exact level after a program writes OCRnx, TCNTn or the mode inside a period, which OH-449 computes as if the new values had always held, and FOCnx in the non-PWM modes. Done when a pad at COM 01 in CTC reads as a square wave of 2 * (OCRnA + 1) ticks through PINx, COM 2 and 3 in CTC read low and high after the first match, and the PWM tests in tests/avr/test_compare_output.py still pass. Arduino's analogWrite and tone use none of these; a sketch that sets the registers itself does. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc}, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. core/avr/{cpu.h,cpu.cc} are claimed by OH-440 (in-progress), and this goes on top of OH-449, which is blocked and not on master (local branch oh-449-owner, patch in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [x] A pad at COM 01 in CTC reads through PINx as a square wave of 2 * (OCRnA + 1) ticks, on timer 0 and on timer 2.
- [x] In CTC and in normal mode COM 2 reads low, and COM 3 high, from the first match on, and neither moves at a later one.
- [x] OC0A and OC2A at COM 01 in PWM modes 5 and 7 toggle at a match with OCRnA.
- [x] FOCnx in a mode that is not PWM moves the pad as a match does and raises no flag; in a PWM mode it does nothing.
- [x] A write of OCRnx, TCNTn or the mode inside a period leaves the pad where the last match put it until the next one.
- [x] The PWM tests in tests/avr/test_compare_output.py (OH-449) still pass, and so do the rest of tests/avr and the checkers.

**Note 2026-12-24, the change is written and does not land yet:** It waits for OH-449, whose compare outputs it builds on and which is not on master, and for the core files, which OH-453 claims now. The agreed order is OH-453, OH-449, then this and OH-469. The change is one commit, 75173414, on the local branch `oh-470-on-oh-449`, on top of OH-449's change as it applied to master at 7283f28f (e6fabe28 there). The same commit is the patch at the end of this ticket.

- Files to claim when it lands: core/avr/cpu.h, core/avr/cpu.cc, webui/boards/atmega328p.py (its docstring only), tests/avr/test_compare_output.py and tests/avr/test_compare_latch.py, which is new. It changes no function of the ABI and takes no ABI number.
- What it does: each compare unit holds its OCnx bit (`CompareUnit::level`). A match, the turn of a PWM mode or an FOCnx strobe moves it, and nothing else does. In the PWM modes OCRnx is double buffered, as the datasheet says. `CompareTimer`'s comment lists the five places where the datasheet is silent and a choice was made.
- Milestone 6 as met: `expect()` in tests/avr/test_compare_output.py now runs one period before it samples, because OCnx is 0 at reset and the first period can differ. The waveforms it asserts are the ones OH-449 wrote. tests/avr/test_compare_latch.py asserts the first period itself.
- Checked on that branch: all of tests/avr, and check_licenses, check_deltas, check_banned_symbols and check_board_claims. The whole suite passed on the commit before the last one, which changed two comments. check_layering, check_board_contract and check_part_schemas skip without a PICSimLab source checkout. 25 one-line changes to the new rules each fail a test in the two files.
- Review: an opus architect first refused it. In mode 5, with TOP lowered under the count, every tick above the new TOP loaded OCRnx again and moved the pad without a match. That is fixed and has a test, and the second review approved it. It compared 864 steady waveforms with OH-449's and found them the same.

**For whoever rebases OH-449 first:** rebasing it onto a19541d0 conflicts in core/avr/{abi.h,abi.py,cpu.cc,cpu.h}, webui/boards/atmega328p.py and tests/avr/test_ports.py. One conflict needs a decision. OH-446 moved the PINx read into `Cpu::pin_levels`, which `note_pins` also uses to find edges, so `with_compare_outputs` belongs in `pin_levels`. Then `note_pins` also has to run when a timer moves a pad. Otherwise an INT1 or pin change interrupt on a PWM pad is missed, or is raised late, at the next write to the port. Once a step asks after the timers have ticked, this change needs nothing more for it. That part is read from the code and has not been run.

**Note 2026-12-25, the change is moved onto today's core and waits its turn:** The sessions that change core/avr agreed the order OH-452, OH-464, OH-458, OH-456, this, OH-469. The change is one commit, d73cff66, on the local branch `oh-470-over-456`, on top of OH-456's branch `oh-456-owner` (d8b051ff). It replaces the patch below, which is for an older core and stays only until the change lands.

- Files still to claim when OH-456 is done: core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py.
- What moved: `with_compare_outputs` is read through `Cpu::pin_levels`, so a pad a timer moves raises INT1 and pin change flags. A write of the count no longer asks for that look at the pads, because it no longer moves one. `test_a_write_to_a_stopped_timer_that_moves_its_pad_is_an_edge` in tests/avr/test_pin_interrupts.py expected a write of OCR2B or TCNT2 to move the pad at once, as OH-449 computed it. It now writes COM2B and FOC2B, and holds that OCR2B and TCNT2 raise neither flag.
- Checked there: tests/avr, 495 passed. On the same change over OH-458's branch, each of 23 one-line mutants failed a test.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. OH-449 is on master (ABI 16). OH-452 is in progress and holds core/avr/cpu.h, core/avr/cpu.cc and webui/boards/atmega328p.py, so this claims only its two test files until OH-452 is done, and the patch (8817cf66 on local branch oh-478-on-oh-469, tested on master 80e08fbc) is moved onto today's core meanwhile.

**Note 2026-12-25:** The order for core/avr is agreed with the other sessions: OH-452, OH-464, OH-458, OH-456, OH-470, OH-469. This takes no ABI number. The patch applies without a conflict on top of OH-452, OH-464 and OH-458. OH-449 landed with one test the patch did not know, tests/avr/test_pin_interrupts.py's edge of a stopped timer's pad: it took a write of OCR2B, TCNT2 or COM2B from 2 to 3 to move the pad at once, which a latched output does not do. It now holds what does move it, COM2B off and an FOC2B strobe, so that file is claimed too.

**Note 2026-12-25, landing:** OH-456 is done, so the change is on today's master, with the same core code as on `oh-470-over-456`. The patch that stood here is gone, since the commit replaces it.

- The whole suite passed on it: 3728 passed, 827 skipped, 8 expected failures. check_licenses, check_deltas, check_banned_symbols and check_board_claims pass. check_layering, check_board_contract and check_part_schemas skip without a PICSimLab source checkout.
- The 23 one-line mutants were run again on this core, and each fails a test.
- Review: an opus critic approved the change on OH-458's branch. It compared the pads with a model of its own over 640,200 steps and found no difference.
- The core/avr ABI number is still 18. OH-469 comes next.

**Note 2026-12-25:** Landed as 67dcd944. After it landed, an opus architect approved the change against its criteria, with a model of its own over 1,835,524 steps and no difference. It found one gap in the tests: no test wrote OCRnx below the count outside PWM. test_a_write_between_matches_leaves_the_pad_alone now writes 1 at count 2, and a mutant that takes such a write as a match fails it for either unit.
