// OpenHardware — the arithmetic an ordinary Arduino sketch does, printed.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// Companion to `serial.cpp`, and the binary is likewise not committed. Every
// line below but `bitRead` stopped the simulated Uno before OH-430, because
// avr-gcc's signed division and avr-libc's float routines carry a sign in
// SREG's T bit. `bitRead` already worked, and is here as the control.
//
// **The operands are `volatile`** so that the division happens on the board.
// Without it gcc folds each line to a constant and this tests the compiler.

#include <Arduino.h>
#include <stdio.h>

volatile int numerator = -17;
volatile int denominator = 5;
volatile long reading = 512;
volatile long below = -7;
volatile float angle = -3.14159;
volatile float two = 2.0;
volatile uint8_t pattern = 0xA5;

void setup() {
    Serial.begin(9600);
    Serial.println(numerator / denominator);
    Serial.println(numerator % denominator);
    Serial.println(map(reading, 0, 1023, 0, 255));
    Serial.println(map(below, 0, 10, 0, 3));
    randomSeed(42);
    Serial.println(random(1000));
    Serial.println(random(-50, 50));
    Serial.println(random());
    Serial.println(angle);
    Serial.println(sqrt(two), 4);
    for (uint8_t bit = 0; bit < 8; ++bit) {
        Serial.print(bitRead(pattern, bit));
    }
    Serial.println();
    char text[16];
    snprintf(text, sizeof text, "%d", numerator);
    Serial.println(text);
    Serial.println("done");
}

void loop() {}
