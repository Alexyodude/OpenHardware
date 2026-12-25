---
id: OH-456
title: The simulated Uno's ADC refuses the auto trigger and free running mode
status: in-progress
priority: P2
owner: worker/oh-456
created: '2026-12-24'
touches:
- tests/avr/test_adc_auto_trigger.py
- tests/avr/arduino/free_running.cpp
- tests/avr/test_adc.py
- core/avr/exec.cc
- core/avr/abi.h
- core/avr/abi.py
- core/avr/cpu.cc
- core/avr/cpu.h
- webui/boards/atmega328p.py
---

Found in OH-440, which gives the simulated Uno an ADC. A sketch that sets ADATE in ADCSRA asks the ADC to start conversions by itself: again as each one ends (free running), or on a timer, pin change or comparator event that ADTS2:0 in ADCSRB picks (ATmega328P datasheet 7810D, section 23.4 and Table 23-6). core/avr models none of that, so a store that sets ADATE faults and says so, rather than leave a sketch waiting for a result that never comes. analogRead does not use it; sketches that sample audio or a waveform do. Needs: free running first, where the end of a conversion starts the next, and the ADTS sources that are modelled after that, with the others still refused by name. Done when a compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks. Files it needs: core/avr/cpu.h, core/avr/cpu.cc and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h and core/avr/cpu.cc are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master, so there is no ADC here to add free running mode to. Take it once OH-440 has landed and the AVR queue is through.

**Note 2026-12-24 (worker/oh-456):** Taken while OH-438 and OH-440 are not on master. It was first built on the local branch `oh-440-adc-on-438` (the last note says where it is now), and claims only its own new test files until `core/avr/cpu.h`, `core/avr/cpu.cc` and `tests/avr/test_adc.py` are free. It lands after OH-440.

## Milestones

- [x] 1. In free running mode, one start gives a result after 25 ADC clocks and then one every 13, whether or not ADIF is cleared (`tests/avr/test_adc_auto_trigger.py`).
- [x] 2. A compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks.
- [x] 3. Each other ADTS source that is modelled (INT0, timer 0's compare match A and overflow, timer 1's compare match B, overflow and capture) starts a conversion on the rise of its flag, as Table 23-6 and section 23.4 say.
- [x] 4. ADATE with the analog comparator, which nothing here raises, is refused by name.
- [ ] 5. The new tests fail on master's core without this change, and the full suite and `tools/checkall.py` pass with it.

**What it does.**

- ADTS2:0 in ADCSRB picks what starts a conversion while ADATE is set: the end of the last one (free running), or the rise of the flag of INT0, timer 0's compare match A or overflow, or timer 1's compare match B, overflow or capture. A conversion a flag started takes 13.5 ADC clocks (Table 23-1).
- The analog comparator is refused by name, at whichever store completes the pair, because nothing here raises it. `Cpu::adc_trigger` is the one place that lists the sources. INT0 in low level mode is accepted and never rises: a level sets no flag.
- A conversion that starts by itself on a channel with no code has no store to fault, so the next step is refused, until ADMUX or the held voltages give an answer or ADCSRA is written.
- **Decided: an idle sleep starts a conversion only with ADATE clear.** Section 23.6 asks for single conversion mode; section 9.3 does not repeat that. With ADATE set the trigger alone starts one, and a sleep no trigger could end is refused.
- Not modelled: the three CPU clocks that synchronise a trigger.

**Note 2026-12-25:** Taken again after the sweep, with OH-440, OH-438, OH-446, OH-449 and OH-451 on master. The change is written and tested as one commit on the local branch `oh-456-owner`, on top of OH-452, OH-464 and OH-458; the block of the older patch that stood here is gone, since that branch replaces it. The turns in core/avr are OH-452, OH-464, OH-458, OH-456, OH-470, OH-469. Until OH-458 is done this ticket claims only exec.cc and the ADC tests; after it, it also claims core/avr/abi.h, abi.py, cpu.cc and cpu.h and webui/boards/atmega328p.py, and cherry-picks that commit.
