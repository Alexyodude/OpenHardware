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

**Note 2026-12-03:** Milestones (tick only after the check passes): M1 tests/webui/test_nrf52840_vendor_blink.py asserts POWER's no-cable USB registers (USBREGSTATUS 0x438, DCDCEN 0x578, DCDCEN0 0x580, INTENSET/INTENCLR 0x304/0x308) and is red against origin/master. M2 webui/boards/nrf52840.py models them, cited to PS v1.7 section 5.3.7, and M1's tests are green. M3 the errata part-ID words are decided by an opus critic and the decision is tested. M4 follow-up tickets are filed for what OH-279 cannot reach inside its claim (Cortex-M4 exceptions, RTC1 timing) and OH-279's blocker list is updated. M5 python tools/checkall.py and bare pytest pass.
