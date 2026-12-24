// OpenHardware — a sketch that arms the watchdog, and may then hang.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-439. Every start prints one line saying whether the watchdog caused it.
// Pin 2 is the switch: pulled low, the sketch calls `wdt_reset()` in time and
// never restarts; left to its pull-up, it hangs.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <avr/wdt.h>

void setup() {
    const bool bitten = MCUSR & _BV(WDRF);
    MCUSR = 0;
    wdt_disable();
    pinMode(2, INPUT_PULLUP);
    Serial.begin(9600);
    Serial.println(bitten ? "start, WDRF set" : "start, WDRF clear");
    wdt_enable(WDTO_15MS);
}

void loop() {
    if (digitalRead(2) == LOW) {
        wdt_reset();
        delay(5);
        return;
    }
    for (;;) {
    }
}
