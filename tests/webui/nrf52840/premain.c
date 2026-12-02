/* OpenHardware - what a vendor nRF52840 image does before main, then one LED.
 *
 * SPDX-License-Identifier: MIT
 * Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 *
 * `blink.c` beside this file touches GPIO and nothing else, so the board
 * model had nothing else (OH-64). An image built with a vendor's own startup
 * code reaches CLOCK, POWER, NVMC, FICR and UICR before its `main`. This image
 * makes those accesses, in the order the vendor code makes them, and then
 * lights one LED. `tests/webui/test_nrf52840_peripherals.py` watches the LED
 * come on (OH-273).
 *
 * It is written here and not copied. The accesses come from reading two
 * vendor sources, and the register numbers come from the nRF52840 Product
 * Specification v1.7:
 *
 *   - Nordic's `SystemInit`, in `system_nrf52840.c` of the nrfx MDK, as
 *     Seeed's Arduino core ships it (Seeed-Studio/Adafruit_nRF52_Arduino at
 *     667f05fd). It runs errata 36's CLOCK writes. Under
 *     CONFIG_NFCT_PINS_AS_GPIOS or CONFIG_GPIO_AS_PINRESET it also reads
 *     UICR and brackets a UICR write between NVMC CONFIG writes, each
 *     followed by a wait on READY.
 *   - Seeed's `init()` in `cores/nRF5/wiring.c`. It reads RESETREAS and
 *     writes it back, chooses LFCLKSRC and triggers LFCLKSTART.
 *
 * Seeed's `init()` does not wait for a clock. The clock drivers in nrfx, in
 * the nRF5 SDK and in Zephyr do: each triggers HFCLKSTART and then polls
 * EVENTS_HFCLKSTARTED. This image does both waits. On a model where a task
 * write does not raise its event, the image stalls at the poll. That is the
 * stall this ticket names, so the test makes it fail.
 *
 * ## What is NOT here
 *
 * The errata checks. `nrf52_erratas.h` decides whether a workaround applies
 * by reading 0xF0000FE0 and 0xF0000FE8, and neither address appears in the
 * product specification. With nothing to cite, the model leaves them
 * faulting, so this image runs errata 36's writes without the check.
 *
 * Also missing: the UICR write and the reset that follows it, the FPU
 * enable (OH-271), and the RTOS tick. A vendor Blink needs all of these, and
 * the ticket that took the Done-when from OH-273 lists them.
 *
 * Compiled with the same flags as `blink.c`.
 */

#define REG(a) (*(volatile unsigned int *)(a))

/* PS v1.7 section 5.4.3, CLOCK at 0x40000000. */
#define CLOCK                       0x40000000u
#define CLOCK_TASKS_HFCLKSTART      (CLOCK + 0x000u)
#define CLOCK_TASKS_LFCLKSTART      (CLOCK + 0x008u)
#define CLOCK_EVENTS_HFCLKSTARTED   (CLOCK + 0x100u)
#define CLOCK_EVENTS_LFCLKSTARTED   (CLOCK + 0x104u)
#define CLOCK_EVENTS_DONE           (CLOCK + 0x10cu)
#define CLOCK_EVENTS_CTTO           (CLOCK + 0x110u)
#define CLOCK_LFCLKSRC              (CLOCK + 0x518u)
#define CLOCK_CTIV                  (CLOCK + 0x538u)
#define LFCLKSRC_XTAL               1u

/* PS v1.7 section 5.3.7. POWER shares CLOCK's base address. */
#define POWER_RESETREAS             (0x40000000u + 0x400u)

/* PS v1.7 section 4.3.9, NVMC at 0x4001E000. */
#define NVMC_READY                  (0x4001e000u + 0x400u)
#define NVMC_CONFIG                 (0x4001e000u + 0x504u)
#define CONFIG_REN                  0u
#define CONFIG_WEN                  1u

/* PS v1.7 sections 4.4.1 and 4.5.1. */
#define FICR_CODEPAGESIZE           (0x10000000u + 0x010u)
#define FICR_CODESIZE               (0x10000000u + 0x014u)
#define FICR_INFO_PART              (0x10000000u + 0x100u)
#define UICR_PSELRESET0             (0x10001000u + 0x200u)
#define UICR_PSELRESET1             (0x10001000u + 0x204u)
#define UICR_NFCPINS                (0x10001000u + 0x20cu)

/* LED_RED, P0.26, active low. `blink.c` explains the wiring. */
#define P0_OUTSET                   (0x50000000u + 0x508u)
#define P0_OUTCLR                   (0x50000000u + 0x50cu)
#define P0_PIN_CNF_26               (0x50000000u + 0x700u + 4u * 26u)
#define RED                         (1u << 26)

/* On a wrong answer, stop with the LED never lit. The test sees no toggle
 * and fails at the access that produced it. */
static void stop(void) {
    for (;;) {
    }
}

static void wait_nvmc(void) {
    while (!REG(NVMC_READY)) {
    }
}

void _start(void) {
    /* SystemInit: errata 36's workaround. */
    REG(CLOCK_EVENTS_DONE) = 0u;
    REG(CLOCK_EVENTS_CTTO) = 0u;
    REG(CLOCK_CTIV) = 0u;

    /* SystemInit's UICR checks. On an erased UICR the vendor code would go
     * on to program it. This image only reads it and stops on any value that
     * is not erased. */
    if (REG(UICR_NFCPINS) != 0xffffffffu || REG(UICR_PSELRESET0) != 0xffffffffu
            || REG(UICR_PSELRESET1) != 0xffffffffu) {
        stop();
    }

    /* The NVMC CONFIG writes that bracket the UICR write, each followed by
     * a wait on READY. The UICR write itself is left out. */
    REG(NVMC_CONFIG) = CONFIG_WEN;
    wait_nvmc();
    REG(NVMC_CONFIG) = CONFIG_REN;
    wait_nvmc();

    /* The geometry the flash code in vendor libraries reads. */
    if (REG(FICR_INFO_PART) != 0x52840u
            || REG(FICR_CODEPAGESIZE) * REG(FICR_CODESIZE) != 1024u * 1024u) {
        stop();
    }

    /* init(): read the reset reason, then write it back to clear it. */
    REG(POWER_RESETREAS) = REG(POWER_RESETREAS);

    /* init(): the low-frequency clock, here with a wait added. */
    REG(CLOCK_LFCLKSRC) = LFCLKSRC_XTAL;
    REG(CLOCK_EVENTS_LFCLKSTARTED) = 0u;
    REG(CLOCK_TASKS_LFCLKSTART) = 1u;
    while (!REG(CLOCK_EVENTS_LFCLKSTARTED)) {
    }

    /* A clock driver's HFXO start, and the poll this ticket is named for. */
    REG(CLOCK_EVENTS_HFCLKSTARTED) = 0u;
    REG(CLOCK_TASKS_HFCLKSTART) = 1u;
    while (!REG(CLOCK_EVENTS_HFCLKSTARTED)) {
    }

    /* main: one LED, made an output and dark, then lit. */
    REG(P0_PIN_CNF_26) = 3u;
    REG(P0_OUTSET) = RED;
    REG(P0_OUTCLR) = RED;
    stop();
}
