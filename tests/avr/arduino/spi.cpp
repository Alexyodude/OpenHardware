// OpenHardware — bytes over the SPI, and what came back printed.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-443. Both ways the SPI library sends: a byte at a time, and a buffer,
// whose loop writes the next byte straight after reading the last one.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <SPI.h>

void setup() {
    Serial.begin(9600);
    SPI.begin();
    SPI.beginTransaction(SPISettings(4000000, MSBFIRST, SPI_MODE0));
    digitalWrite(10, LOW);
    Serial.println(SPI.transfer(0xA5));
    byte buffer[] = {1, 2, 3};
    SPI.transfer(buffer, sizeof buffer);
    digitalWrite(10, HIGH);
    SPI.endTransaction();
    for (byte received : buffer) {
        Serial.println(received);
    }
    Serial.println("done");
}

void loop() {}
