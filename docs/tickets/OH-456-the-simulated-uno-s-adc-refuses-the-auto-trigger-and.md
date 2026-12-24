---
id: OH-456
title: The simulated Uno's ADC refuses the auto trigger and free running mode
status: open
priority: P2
created: '2026-12-24'
---

Found in OH-440, which gives the simulated Uno an ADC. A sketch that sets ADATE in ADCSRA asks the ADC to start conversions by itself: again as each one ends (free running), or on a timer, pin change or comparator event that ADTS2:0 in ADCSRB picks (ATmega328P datasheet 7810D, section 23.4 and Table 23-6). core/avr models none of that, so a store that sets ADATE faults and says so, rather than leave a sketch waiting for a result that never comes. analogRead does not use it; sketches that sample audio or a waveform do. Needs: free running first, where the end of a conversion starts the next, and the ADTS sources that are modelled after that, with the others still refused by name. Done when a compiled sketch in free running mode with ADIE set has its ADC interrupt run once every 13 ADC clocks. Files it needs: core/avr/cpu.h, core/avr/cpu.cc and tests/avr/test_adc.py, once OH-440 has landed and the AVR queue behind it is through, so nothing is claimed here.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. core/avr/cpu.h and core/avr/cpu.cc are claimed by OH-438 (in-progress), and tests/avr/test_adc.py by OH-440, whose ADC is not on origin/master, so there is no ADC here to add free running mode to. Take it once OH-440 has landed and the AVR queue is through.
