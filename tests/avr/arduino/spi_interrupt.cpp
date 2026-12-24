// OpenHardware — three bytes over the SPI, each sent from its interrupt.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-453. `setup` sends one byte, whose end is the first interrupt. The handler
// sends the rest, so with no interrupt taken that one is all that goes.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <SPI.h>

const byte message[] = {0xA5, 0x5A, 0x3C};
volatile byte sent = 0;
volatile bool finished = false;

ISR(SPI_STC_vect) {
    if (sent < sizeof message) {
        SPDR = message[sent++];
    } else {
        finished = true;
    }
}

void setup() {
    Serial.begin(9600);
    SPI.begin();
    SPI.attachInterrupt();
    SPDR = 0x01;
    while (!finished) {
    }
    Serial.println("done");
}

void loop() {}
