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
---

Found while planning OH-437. pin_states in webui/boards/atmega328p.py answers unknown for any TIMER_PINS pad with either COM bit set. The ATmega328P datasheet (7810D, section 14.9.1, the COM0A tables for fast and phase-correct PWM) says COM0A1:0 = 01 with WGM02 = 0 is 'Normal port operation, OC0A disconnected', so pin 6 then follows PORTD and the honest answer is high or low. OC0B at 01 is reserved in both PWM modes, so pin 5 may stay unknown. The same tables for timers 1 and 2 were not read: read them before changing pins 3, 9, 10 and 11. Arduino's analogWrite never writes 01, so only a sketch that sets the registers itself meets this. Done when a test with DDRD bit 6 set, COM0A = 01 and WGM = 3 or 1 reads pin 6 as its PORTD bit, and with WGM02 set, or in normal and CTC mode, still reads unknown. Files it needs: webui/boards/atmega328p.py.

## Milestones

- [ ] The COM bit tables of all three timers are read in the datasheet (7810D), and the ticket states for each of the six PWM pads in which modes a COM of 01 leaves the pad to its port.
- [ ] With DDRD bit 6 set, COM0A at 01 and WGM at 1 or 3, pin 6 reads as its PORTD bit, and with WGM02 set, or in normal and CTC mode, it still reads unknown: tests/avr/test_com_toggle.py passes, and fails on the board file as it was.
- [ ] Each of the other five pads at COM 01 answers what its own table says in every waveform mode of its timer: a test in tests/avr/test_com_toggle.py sweeps the modes and passes.
- [ ] The whole test suite and every checker of tools/checkall.py pass on the change on top of origin/master.

**Note 2026-12-24:** Skipped by the OH-449 batch run: the file it needs, webui/boards/atmega328p.py, is claimed by OH-438 (in-progress), and the tickets queued on the AVR files claim it after that.
