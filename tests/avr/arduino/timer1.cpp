// OpenHardware — a pin toggled from timer 1's compare interrupt.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// The arrangement `blink.cpp` records: a few lines of ours, everything that
// makes them work arriving from `framework-arduino-avr` at link time, and the
// binary not committed, for the licence reason that file states.
//
// Pin 8 is what `ISR(TIMER1_COMPA_vect)` toggles: 2000 counts of eight clocks
// each, so a millisecond apart.
//
// `loop()` is about the two-byte read. It reads TCNT1 twice in a row, so the
// second can only be a few counts after the first, round the wrap included. A
// read whose two bytes come from different moments is out by a whole 256 when
// the low byte carries between them. Pin 13 goes high at the first such pair
// and stays there; pin 12 goes high once 2000 pairs have been compared, which
// is how a test knows that pin 13 staying low means something.

#include <Arduino.h>

static const uint16_t TOP = 1999;

ISR(TIMER1_COMPA_vect) {
    PORTB ^= _BV(PB0);
}

void setup() {
    pinMode(8, OUTPUT);
    pinMode(12, OUTPUT);
    pinMode(13, OUTPUT);

    // `init()` has already put timer 1 in a PWM mode with its clock running,
    // which is why a sketch clears both control registers first.
    noInterrupts();
    TCCR1A = 0;
    TCCR1B = 0;
    TCNT1 = 0;
    OCR1A = TOP;
    TIFR1 = _BV(OCF1A);
    TIMSK1 = _BV(OCIE1A);
    TCCR1B = _BV(WGM12) | _BV(CS11);
    interrupts();
}

void loop() {
    static uint16_t pairs = 0;

    noInterrupts();
    uint16_t first = TCNT1;
    uint16_t second = TCNT1;
    interrupts();

    uint16_t gap = second >= first ? second - first : second + (TOP + 1) - first;
    if (gap > 4) {
        PORTB |= _BV(PB5);
    }
    if (pairs < 2000 && ++pairs == 2000) {
        PORTB |= _BV(PB4);
    }
}
