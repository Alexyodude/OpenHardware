// OpenHardware — the ADC in free running mode, read by its interrupt.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-456. ADATE with ADTS2:0 at 0, started once: the end of each conversion
// starts the next, so the interrupt runs again and again with nothing here
// asking for it. Before the auto trigger was modelled the store to ADCSRA was
// refused and the sketch stopped in `setup`.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>

volatile uint16_t latest;
volatile uint8_t conversions;

ISR(ADC_vect) {
    latest = ADC;
    if (++conversions == 20) {
        digitalWrite(13, HIGH);
    }
}

void setup() {
    pinMode(13, OUTPUT);
    Serial.begin(9600);
    ADMUX = _BV(REFS0);
    ADCSRB = 0;
    ADCSRA = _BV(ADEN) | _BV(ADSC) | _BV(ADATE) | _BV(ADIE) | 7;
    while (conversions < 20) {
    }
    noInterrupts();
    const uint16_t code = latest;
    interrupts();
    Serial.println(code);
}

void loop() {}
