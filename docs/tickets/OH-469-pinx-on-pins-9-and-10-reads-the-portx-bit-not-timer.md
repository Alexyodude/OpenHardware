---
id: OH-469
title: PINx on pins 9 and 10 reads the PORTx bit, not timer 1's compare output
status: in-progress
priority: P2
owner: worker/oh-469
created: '2026-12-24'
touches:
- tests/avr/test_timer1_output.py
- core/avr/cpu.h
- core/avr/cpu.cc
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- webui/boards/atmega328p.py
- tests/avr/test_ports.py
- tests/avr/test_pin_interrupts.py
---

Left out of OH-449, whose change makes PINx read the compare output on the pads of timers 0 and 2 (pins 6, 5, 11 and 3) in the PWM modes. Pins 9 and 10 are OC1A and OC1B, and after analogWrite(9, 128) PINB bit 1 still reads its PORTB bit. Timer 1 is Timer16 in core/avr/cpu.h, a different mechanism with sixteen modes, some with TOP at ICR1, so it needs its own pads and its own reading of WGM13:0; Cpu::with_compare_outputs in OH-449's core/avr/cpu.cc is where the level goes in. OH-450's notes hold the table of what COM1x 01 does in each mode. Done when, with timer 1 in the 8-bit phase-correct mode analogWrite uses and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, a fast PWM mode with TOP at ICR1 has a test of the same kind, and a pad with COM 0 or with DDR clear reads its port or its pull-up. Take it after OH-449. Files it needs: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, not claimed here because the tickets queued before it hold them.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. Every file it needs, core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py} and webui/boards/atmega328p.py, is claimed by OH-440 (in-progress), and it goes on top of OH-449, which is blocked and not on master (its change is on the local branch oh-449-owner and in its ticket). Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check. Take it once OH-449 has landed and the files are free.

## Milestones

- [x] With timer 1 in mode 1, COM1A at 2 and OCR1A at 128, PINB bit 1 is high for 256 of the 510 ticks, and pin 10 follows OCR1B the same way: tests in tests/avr/test_timer1_output.py pass, and fail on the core as OH-449 leaves it.
- [x] In fast PWM with TOP at ICR1 (mode 14), PINB bit 1 is high for OCR1A + 1 of the ICR1 + 1 ticks, and for the rest with COM1A at 3: a test in the same file passes, and fails without the change.
- [x] Every other PWM mode of timer 1 is high for the ticks its own TOP gives, and a pad with COM 0, or with DDR clear, or in a mode that is not PWM reads its port or its pull-up: tests in the same file pass.
- [x] The whole test suite and every checker of tools/checkall.py that runs here pass on the change on top of OH-449's.
- [x] The change stands on a master with OH-449 and OH-451 in it: the tests of the first three milestones and the whole suite pass there, and a separate reviewer has approved it.
- [ ] It is on origin/master.

**Note 2026-12-24:** Taken. OH-449 is not on master, and OH-443, OH-446 and OH-453 are ahead of both for the core files, so this ticket claims only its new test file. The change is written on OH-449's commit in a copy and does not land before it.

**Note 2026-12-24, the change is written:** It waits for OH-449, which is blocked and not on master, and for the core files, which OH-446 has just changed (5396ded4) and OH-453 takes after it. It is one commit, 6eee2107, on the local branch `oh-469-on-oh-449`, on top of OH-449's 2b418282 (local branch `oh-449-on-master`), and the patch that stood here is gone, since the change is on master's core now. Nothing of it is on master, so the milestones are ticked from that branch.

- What it does: `Cpu::with_timer16_outputs` works out the level of pins 9 and 10 when `PINx` is read, in the twelve PWM modes, from the count and the OCR1x in force. A toggle, and a set or clear outside PWM, still read the port: OH-478, which goes after this and OH-470.
- Files to claim when it lands: core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and tests/avr/test_ports.py, which pins the ABI number.
- Checked on that branch: the whole suite in five parts, 3475 passed and 0 failed, and again tests/avr, tests/webui and tests/rules after a last change to two comments. check_licenses, check_deltas, check_banned_symbols, check_board_claims and check_facts pass; check_layering, check_board_contract and check_part_schemas skip for want of a PICSimLab source checkout. On the core as OH-449 leaves it seven of the nine new tests fail; the other two hold what must not change. Eighteen planted faults in the new code are all caught.
- Review: an opus architect first refused it, because tests/avr/test_ports.py still pinned ABI 12 and four comments were wrong. Those are fixed and the second review approved it, having compared the pads with a model of its own in every PWM mode.

**Note 2026-12-25:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-449 is done, nobody claims core/avr/cpu.h, nobody claims core/avr/cpu.cc, nobody claims core/avr/abi.h, nobody claims core/avr/abi.cc, nobody claims core/avr/abi.py, nobody claims webui/boards/atmega328p.py.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken again. The core files are free of OH-449 but claimed by OH-452, with OH-456, OH-458 and OH-464 also waiting for them, so the change is first moved onto today's master in a branch and claims its files when its turn comes.

**Note 2026-12-25:** The change is finished and waits only for its turn. It is local branch oh-469-on-470, commits a6085e8a, 5f4ec0a4 and e00081af, on OH-470's 9ff845ae (branch oh-470-over-456). On 5f4ec0a4 the whole suite passed, 3722 tests; the last commit changes comments only, and tests/avr passed on it. A separate reviewer approved it, with 11,015 random configurations against a model of their own and no mismatch, and the comments they asked for are in e00081af. Order agreed with OH-470's worker: OH-464, OH-458, OH-456, OH-470, then this. When OH-470 is done: claim core/avr/{cpu.h,cpu.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py, tests/avr/test_ports.py and tests/avr/test_pin_interrupts.py, then git rebase --onto origin/master 9ff845ae oh-469-on-470, and set the ABI number to master's plus one in abi.h, abi.py and both lines of test_ports.py (19 on that base). The older notes about ABI 13 and commit 6eee2107 no longer hold.

**Note 2026-12-25:** The change is on master's core, after OH-470: three commits, the same as the reviewed ones, with ABI 19. There the whole suite passes, 3739 tests, with 827 skipped. Every checker passes but check_layering, check_board_contract and check_part_schemas, which skip for want of a PICSimLab source checkout. All 11 planted faults are caught. A toggle, and a set or clear on match outside PWM, still read the port on pins 9 and 10: OH-478.
