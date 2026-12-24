// OpenHardware — a sketch that watches its own `analogWrite`.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// One look at the pad for each count of timer 0, over one whole period. It
// reads PIND and does not call `digitalRead`, because Arduino's turns the PWM
// off before it reads. The answer goes in the two spare registers GPIOR1 and
// GPIOR2, low byte first.

#include <Arduino.h>

void setup() {
    pinMode(13, OUTPUT);
    analogWrite(6, 128);

    uint16_t high = 0;
    uint8_t count = 0;
    do {
        while (TCNT0 != count) {}
        if (PIND & _BV(PIND6)) {
            ++high;
        }
    } while (++count != 0);

    GPIOR1 = high & 0xFF;
    GPIOR2 = high >> 8;
    digitalWrite(13, HIGH);
}

void loop() {}
