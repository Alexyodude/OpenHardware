---
id: OH-478
title: PINx on pins 9 and 10 does not follow a timer 1 toggle, or a match outside
  PWM
status: done
priority: P2
owner: worker/oh-478
created: '2026-12-24'
touches:
- tests/avr/test_timer1_latch.py
- core/avr/cpu.h
- core/avr/cpu.cc
- tests/avr/test_timer1_output.py
- tests/avr/test_pin_interrupts.py
- webui/boards/atmega328p.py
---

Left out of OH-469, whose change gives pins 9 and 10 the level of timer 1's compare outputs in its PWM modes. What is left is what OH-470 did for timers 0 and 2 in core/avr/{cpu.h,cpu.cc}: OC1A and OC1B held in a bit each that a match, a turn of a PWM mode or an FOC1x strobe moves, so that a pad toggled, cleared or set on a match in normal mode or CTC (modes 0, 4 and 12) reads through PINx, and so that a toggle on OC1A works in the PWM modes the datasheet gives it. Done when, with timer 1 in CTC, COM1A at 1 and OCR1A at 99, PINB bit 1 is a square wave of 200 ticks; when COM1x at 2 and 3 in normal mode and CTC move the pad at the first match and at no other; when FOC1A and FOC1B in TCCR1C move the pad and raise no flag, and do nothing in a PWM mode; and when the PWM tests of OH-469 still pass. Take it after OH-470 and OH-469. Files it needs: core/avr/{cpu.h,cpu.cc} and webui/boards/atmega328p.py, not claimed here because tickets queued before it hold them.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It goes on top of OH-469 and OH-470, which are both blocked and not on master, and they go on top of OH-449, which is open and not on master. On origin/master today core/avr has no compare output for any timer (cpu.h still says no mode drives OC1A or OC1B), so there is nothing for this to latch, and the last condition, that OH-469's PWM tests still pass, has no tests to run. Nothing was changed. Take it once OH-449, OH-469 and OH-470 have landed.

## Milestones

- [x] With timer 1 in CTC (modes 4 and 12), COM1A at 1 and OCR1A at 99, PINB bit 1 is a square wave of 200 ticks, and pin 10 toggles at OCR1B the same way: tests in tests/avr/test_timer1_latch.py pass, and fail on the core as OH-469 leaves it.
- [x] In normal mode and in CTC, COM1x at 2 and at 3 move the pad at the first match and at no other: tests in the same file pass.
- [x] FOC1A and FOC1B in TCCR1C move the pad outside PWM, raise no flag and read zero, and do nothing in a PWM mode: a test in the same file passes.
- [x] COM1A at 1 toggles OC1A in the PWM modes the datasheet gives it, and leaves the pin to its port in the others: a test sweeps the modes.
- [x] The PWM tests of OH-469 (tests/avr/test_timer1_output.py) still pass, and so do the whole suite and every checker that runs here, on the change on top of OH-449, OH-470 and OH-469.
- [x] The change is on origin/master.

**Note 2026-12-24:** Taken. OH-449, OH-470 and OH-469 are not on master, so the change is written on top of their three commits, rebased onto master 80e08fbc in a copy, and does not land before them. This ticket claims only its new test file.

**Note 2026-12-25:** Blocked, waiting for OH-449, OH-470 and OH-469 to land, in that order. The change is written, reviewed and tested, and none of it is on master. It is commit 16fc63f9 on the local branch `oh-478-on-oh-469`, and the same commit is the patch at the end of this ticket. The milestones are ticked from that branch.

## The change

### What it does

- OC1A and OC1B are a bit each, in the `CompareUnit` timers 0 and 2 already have. A match, the turn of a PWM mode that loads OCR1x, or an FOC1x strobe outside PWM moves it, and nothing else does.
- `CompareUnit::turn` is the rule OH-470 had inside `tick_compare_timer`, now used by both timers. `with_timer16_outputs`, which worked the level out from the count, is gone.
- COM1A at 1 toggles pin 9 in modes 9, 11, 14 and 15. In the other PWM modes, and for pin 10 in all of them, the pad is its port's.
- The datasheet is silent or contradicts itself in a few places. The comment on `Timer16` in core/avr/cpu.h lists them with the choice made. One is mode 14: table 15-3 has pin 9 toggle there and section 15.9.3 does not.

### What was run, on master 5a68fb13

- **Without the change:** with master's `core/` under the new tests, 15 fail: 14 of test_timer1_latch.py, the square wave among them, and the rewritten test of test_pin_interrupts.py. test_timer1_output.py passes on both cores.
- **With it:** the whole pytest passes, and so does every checker except the three that skip for want of a PICSimLab source checkout: check_board_contract, check_layering and check_part_schemas.
- **34 one-line changes to the new C++** each fail a test, and the unchanged copy beside them passes.

### What moving it onto master changed

- OH-469 landed with a comment that says timer 1's pads start a new period when fast PWM misses its top and wraps at 0xFFFF. This change leaves the pad alone there, as its comment says. The datasheet is silent.
- `test_a_write_to_a_stopped_timer_1_that_moves_its_pad_is_an_edge` came with OH-469 and expected a polarity or TCNT1 write to move the pad at once, which a latched output does not do. It now expects an edge from a strobe, from connecting the output and from disconnecting it, and none from those two writes.
- Two comments in webui/boards/atmega328p.py said timer 1 does not do this yet. They no longer do.

### Seen and left alone

- `map_timer16` on a timer that is already running leaves both compares at 0 until the next write, where `map_compare_timer` loads them. No board does that.
- In mode 11, an OCR1A lowered while the count is up toggles pin 9 once more on the way down: from 20 to 8, the pad toggles at the top and again leaving 8, and once a period after that. The datasheet does not settle it.
- An FOC1x strobe on the very tick of a match toggles the pad twice within one instruction, and the pin-change interrupt sees neither. Timer 0 does the same. core/avr/cpu.h states the two toggles, not the interrupt.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, OH-469 is done, OH-470 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc, nobody claims webui/boards/atmega328p.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken to land. OH-449, OH-470 and OH-469 are on master, so the milestones are unticked and checked again on the landed forms. webui/boards/atmega328p.py is claimed by OH-555, which is in progress, so its one docstring paragraph is not part of this change.

**Note 2026-12-25:** OH-555 is done, so webui/boards/atmega328p.py is claimed here after all and its two outdated comments are corrected with this change. An opus review of the change on this master approved it with nothing blocking. It ran tests/avr, compared 250 random PWM set-ups with a model of its own, and found the stopped-timer test's new expectation right. Its two measurements are under "Seen and left alone".

**Note 2026-12-25:** Landed on origin/master as 108f8956, with the board file's comments in 6309eeb2.
