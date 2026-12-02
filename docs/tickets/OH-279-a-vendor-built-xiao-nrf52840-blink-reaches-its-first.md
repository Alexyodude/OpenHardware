---
id: OH-279
title: A vendor-built XIAO nRF52840 Blink reaches its first LED toggle
status: in-progress
priority: P2
owner: oh-279
created: '2026-12-03'
touches:
- webui/boards/nrf52840.py
- tests/webui/test_nrf52840_vendor_blink.py
- tests/webui/nrf52840/vendor-blink.*
---

Split out of OH-273, which modelled the CLOCK, POWER, NVMC, FICR and UICR registers that vendor startup code reaches before main, and proved them with premain.bin, an MIT image built here. No image built by a vendor's own toolchain runs on the board yet.

Done when: an image built by a vendor's own toolchain for the XIAO nRF52840 reaches its first LED toggle on the board by name, watched by a named test. Seeed's Arduino core's Blink is the obvious one. Each peripheral register it touches is modelled from the nRF52840 PS v1.7 and cited.

What still blocks it, as measured under OH-273:
- the FPU (OH-271);
- the Thumb-2 system group and literal loads (OH-272);
- Cortex-M4 exceptions, with the NVIC, SysTick, PendSV and SVC;
- RTC1, for the FreeRTOS tick;
- USBD, with POWER's USB events;
- booting at the 0x27000 link base without a SoftDevice;
- the errata part-ID words at 0xF0000FE0 and 0xF0000FE8, which the PS does not give. They need a cited source other than the PS, or a refusal that says why.

Depends on OH-271 and OH-272. Needs OH-64.
