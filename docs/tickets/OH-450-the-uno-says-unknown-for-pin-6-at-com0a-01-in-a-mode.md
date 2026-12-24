---
id: OH-450
title: The Uno says unknown for pin 6 at COM0A 01 in a mode where the port still drives
  it
status: in-progress
priority: P2
owner: worker/oh-450
created: '2026-12-24'
touches:
- tests/avr/test_com_toggle.py
- webui/boards/atmega328p.py
---

Found while planning OH-437. pin_states in webui/boards/atmega328p.py answers unknown for any TIMER_PINS pad with either COM bit set. The ATmega328P datasheet (7810D, section 14.9.1, the COM0A tables for fast and phase-correct PWM) says COM0A1:0 = 01 with WGM02 = 0 is 'Normal port operation, OC0A disconnected', so pin 6 then follows PORTD and the honest answer is high or low. OC0B at 01 is reserved in both PWM modes, so pin 5 may stay unknown. The same tables for timers 1 and 2 were not read: read them before changing pins 3, 9, 10 and 11. Arduino's analogWrite never writes 01, so only a sketch that sets the registers itself meets this. Done when a test with DDRD bit 6 set, COM0A = 01 and WGM = 3 or 1 reads pin 6 as its PORTD bit, and with WGM02 set, or in normal and CTC mode, still reads unknown. Files it needs: webui/boards/atmega328p.py.

## Milestones

- [x] The COM bit tables of all three timers are read in the datasheet (7810D), and the ticket states for each of the six PWM pads in which modes a COM of 01 leaves the pad to its port.
- [x] With DDRD bit 6 set, COM0A at 01 and WGM at 1 or 3, pin 6 reads as its PORTD bit, and with WGM02 set, or in normal and CTC mode, it still reads unknown: tests/avr/test_com_toggle.py passes, and fails on the board file as it was.
- [x] Each of the other five pads at COM 01 answers what its own table says in every waveform mode of its timer: a test in tests/avr/test_com_toggle.py sweeps the modes and passes.
- [x] The whole test suite and every checker of tools/checkall.py pass on the change on top of origin/master.

**Note 2026-12-24:** Skipped by the OH-449 batch run: the file it needs, webui/boards/atmega328p.py, is claimed by OH-438 (in-progress), and the tickets queued on the AVR files claim it after that.

**Note 2026-12-24, what the datasheet says of COM 01 (7810D):** the mode is WGMn2:0, or WGM13:0 for timer 1.

| pin | output | modes where the port keeps the pin | every other mode | tables |
|---|---|---|---|---|
| 6 | OC0A | 1, 3 | 0, 2, 5, 7 toggle; 4, 6 reserved | 14-2, 14-3, 14-4, 14-8 |
| 5 | OC0B | none | 0, 2 toggle; the PWM tables say "Reserved" | 14-5, 14-6, 14-7, 14-8 |
| 11 | OC2A | 1, 3 | as pin 6 | 17-2, 17-3, 17-4, 17-8 |
| 3 | OC2B | none | as pin 5 | 17-5, 17-6, 17-7, 17-8 |
| 9 | OC1A | 1, 2, 3, 5, 6, 7, 8, 10 | 0, 4, 9, 11, 12, 14, 15 toggle; 13 reserved | 15-2, 15-3, 15-4, 15-5 |
| 10 | OC1B | 1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 14, 15 | 0, 4, 12 toggle; 13 reserved | 15-2, 15-3, 15-4, 15-5 |

The datasheet does not agree with itself in two places, and the fix follows the tables. The text on timer 0's and timer 2's compare output units says either COM bit overrides the port "independent of the waveform generation mode", which is not what tables 14-3, 14-4, 17-3 and 17-4 say. Section 15.9.3 says OC1A toggles in fast PWM only in mode 15, where table 15-3 says 14 or 15; `unknown` in mode 14 is the safe answer to that. No real chip was measured.

**Note 2026-12-24, blocked by OH-441:** the fix is not on master. It is written, tested and reviewed, and waits only for `webui/boards/atmega328p.py`. OH-438 held that file when this was written; it is done, and OH-441 claimed the file next. The diff below is the whole change, rebased onto OH-438's timer 1. On master at 10921d99 with the diff applied, the whole suite and every row of tools/checkall.py pass; the three rows that need PICSimLab's source skip on this machine. Three of the five new tests fail on the board file as it was; the other two hold what must not change. An opus critic turned over each of the 64 pad and mode entries one at a time, and the tests caught all 64. The milestones above are ticked on that tree, not on master.

The diff that stood here is dropped: the change lands from this ticket, over OH-449.

**Note 2026-12-24:** Reopened by MOI's blocked sweep: what it waited on holds: OH-438 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Landing over OH-449. waveform_mode is simpler than in the reviewed diff: bits 4:3 of TCCRnB on every timer, since the core reads bit 4 as zero on timers 0 and 2. An opus critic read tables 14-2 to 14-8, 15-2 to 15-5 and 17-2 to 17-8 again, agreed with every entry, and approved. Over 110,592 register settings on the core, PINx never disagreed with a high or low from pin_states, and no pad had both a duty and a level. The whole suite and every row of tools/checkall.py pass on the change over OH-449; the three rows that need PICSimLab's source skip here. Three of the five new tests fail on master's board file. No real chip was measured.
