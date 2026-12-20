---
id: OH-366
title: The host ABI reports CONTROL as FPCA alone and cannot read MSP, PSP, BASEPRI
  or FAULTMASK
status: done
priority: P3
created: '2026-12-20'
touches:
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- core/cortexm0/abi.h
- tests/cortexm0/test_abi_system_registers.py
---

Found 2026-12-20 under OH-288. Since OH-288 the core banks a second stack pointer and holds BASEPRI, FAULTMASK and CONTROL.SPSEL, but cortexm0_get_fp's control field is still only FPCA, and the comments in core/cortexm0/abi.cc (kControlFpca) and abi.py (CONTROL_FPCA) still say FPCA is 'the one bit of CONTROL the core models', which is no longer true. A host -- the web UI's register panel, a test, a debugger stub -- sees R13 and cannot tell which stack it is, nor read the other one or the masks. Done when the ABI can read and write MSP, PSP, BASEPRI, FAULTMASK and the whole of CONTROL (one struct or accessors; what shape is the design question), the stale comments are corrected, and a test holds each against an MRS from the image. core/cortexm0/abi.h needs the same change if the struct grows; it is named here.

**Note 2026-12-20:** Landed as f1a15af: CortexM0SystemRegisters (msp, psp, basepri, faultmask, control) with cortexm0_get_system/set_system, ABI version 23; the FP struct's control is documented as FPCA only. tests/cortexm0/test_abi_system_registers.py holds each register against an MRS from the image and fails without the change.
