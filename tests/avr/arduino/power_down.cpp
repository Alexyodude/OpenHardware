// OpenHardware — a sketch that sleeps until the watchdog wakes it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-451. Every wake prints one line with `millis()` in it. Pin 2 picks the
// sleep: left to its pull-up it is a power-down, in which `millis()` stands
// still; pulled low it is an idle sleep, in which timer 0 runs on. Timer 0 wakes
// an idle sleep too, so the loop sleeps again until the watchdog has fired, with
// interrupts off around the test so that it cannot fire in between.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <avr/sleep.h>
#include <avr/wdt.h>

volatile bool woken = false;

ISR(WDT_vect) {
    woken = true;
}

void setup() {
    pinMode(2, INPUT_PULLUP);
    Serial.begin(9600);
    set_sleep_mode(digitalRead(2) == LOW ? SLEEP_MODE_IDLE : SLEEP_MODE_PWR_DOWN);
    wdt_enable(WDTO_15MS);
    // The interrupt and not the reset: WDE off, by the timed sequence.
    noInterrupts();
    WDTCSR = _BV(WDCE) | _BV(WDE);
    WDTCSR = _BV(WDIE);
    interrupts();
}

void loop() {
    noInterrupts();
    while (!woken) {
        sleep_enable();
        interrupts();
        sleep_cpu();
        sleep_disable();
        noInterrupts();
    }
    woken = false;
    interrupts();
    Serial.print("woke at ");
    Serial.println(millis());
    Serial.flush();
}
