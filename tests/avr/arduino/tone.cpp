// OpenHardware — five notes on pin 8, one after another.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-436. `tone()` has no compare output on pin 8, so it toggles the pin from
// timer 2's compare interrupt, as it does on every pin. The first four notes
// make `Tone.cpp` choose a prescaler of 1, 32, 128 and 1024 and stop by
// themselves; the last has no duration and `noTone()` stops it.
//
// The table is `NOTES` in `tests/avr/test_tone.py`. As with every sketch here
// the binary is not committed, for the licence reason `blink.cpp` states.

#include <Arduino.h>

static void note(unsigned int frequency, unsigned long milliseconds) {
    tone(8, frequency, milliseconds);
    delay(milliseconds + 20);
}

void setup() {
    note(32000, 5);
    note(1000, 10);
    note(440, 50);
    note(31, 50);

    tone(8, 1000);
    delay(10);
    noTone(8);
}

void loop() {
}
