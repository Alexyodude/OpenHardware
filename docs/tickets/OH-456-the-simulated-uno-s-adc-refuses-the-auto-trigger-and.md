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
---

Found in OH-440, which gives the simulated Uno an ADC. A sketch that sets ADATE in ADCSRA asks the ADC to start conversions by itself: again as each one ends (free running), or on a timer, pin change or comparator event that ADTS2:0 in ADCSRB picks (ATmega328P datasheet 7810D, section 23.4 and Table 23-6). core/avr models none of that, so a store that sets ADATE faults and says so, rather than leave a sketch waiting for a result that never comes. analogRead does not use it; sketches that sample audio or a waveform do. Needs: free running first, where the end of a conversion starts the next, and the ADTS sources that are modelled after that, with the others still refused by name. Done when a compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks. Files it needs: core/avr/cpu.h, core/avr/cpu.cc and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h and core/avr/cpu.cc are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master, so there is no ADC here to add free running mode to. Take it once OH-440 has landed and the AVR queue is through.

**Note 2026-12-24 (worker/oh-456):** Taken while OH-438 and OH-440 are not on master. It is built on the local branch `oh-440-adc-on-438`, and claims only its own new test files until `core/avr/cpu.h`, `core/avr/cpu.cc` and `tests/avr/test_adc.py` are free. It lands after OH-440.

## Milestones

- [ ] 1. In free running mode, one start gives a result after 25 ADC clocks and then one every 13, whether or not ADIF is cleared (`tests/avr/test_adc_auto_trigger.py`).
- [ ] 2. A compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks.
- [ ] 3. Timer 0's overflow and timer 1's compare match B, overflow and capture each start a conversion on the rise of their flag, as Table 23-6 and section 23.4 say.
- [ ] 4. ADATE with any other ADTS source is refused, and the message names the source.
- [ ] 5. The new tests fail on OH-440's core without this change, and the full suite and `tools/checkall.py` pass with it.
