---
id: OH-462
title: The Arduino sketch fixture gives tone.cpp and Tone.cpp one object file on Windows,
  so test_tone.py cannot link
status: in-progress
priority: P2
owner: worker/oh-462
created: '2026-12-24'
touches:
- tests/avr/test_arduino_sketch.py
---

Found in OH-448, on master at 7239fba. compile_sketch in tests/avr/test_arduino_sketch.py names each object source.stem + '.o', so tests/avr/arduino/tone.cpp and the framework's Tone.cpp become tone.o and Tone.o. In a case-insensitive directory, which Windows' temp directory is, the second overwrites the first and is linked twice: 'multiple definition of tone(unsigned char, unsigned int, unsigned long)'. All four tests of tests/avr/test_tone.py error. webui/compile.py names its objects by index for this reason ('could share a stem, and one silently overwriting the other'). Done when compile_sketch does the same and tests/avr/test_tone.py passes on Windows.

## Milestones

- [ ] A test in tests/avr/test_arduino_sketch.py asks for every object name compile_sketch gives a sketch called tone.cpp with the framework's Tone.cpp, and fails on master because two are the same name once case is ignored. It needs no AVR toolchain.
- [ ] compile_sketch names its objects by index, as webui/compile.py does, and that test passes.
- [ ] With the real toolchain and object names that ignore case, as Windows' do, the build of tone.cpp fails to link before the change with the ticket's error, and all of tests/avr/test_tone.py passes after it.
- [ ] tests/avr, and every checker of tools/checkall.py, pass on the change on top of origin/master.
