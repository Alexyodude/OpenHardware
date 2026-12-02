// OpenHardware — the FPv4-SP floating-point extension, Armv7E-M (OH-271).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#ifndef OPENHARDWARE_CORTEXM0_VFP_H
#define OPENHARDWARE_CORTEXM0_VFP_H

#include <stdint.h>

#include "cpu.h"

namespace cortexm0 {

/// Whether `first:second` is in the CP10/CP11 space, which on a Cortex-M4F is
/// the FPU: hw1 0xEC00-0xEEFF with coprocessor field hw2[11:9] = 101.
/// 0xEF00-0xEFFF is op1 = 11xxxx, which is UNDEFINED whatever the
/// coprocessor (ARM DDI0403E A5.3.18) and would otherwise decode as a load
/// or store with P set.
inline bool is_vfp(uint16_t first, uint16_t second) {
    return (first & 0xFC00u) == 0xEC00u && (first & 0x0300u) != 0x0300u &&
           ((second >> 9) & 7u) == 0b101u;
}

/// Execute one instruction for which `is_vfp` holds, sitting at `address`.
///
/// `step`'s contract: anything but `Ok` leaves the processor untouched.
/// `UsageFault` is CPACR not granting CP10 (NOCP) or an unaligned address
/// (UNALIGNED, which no VFP load or store permits); `Unimplemented` is an
/// encoding FPv4-SP does not have -- double-precision arithmetic, the
/// UNPREDICTABLE forms -- and is decided only once access is granted.
StepResult execute_vfp(Cpu& cpu, uint16_t first, uint16_t second, uint32_t address);

}  // namespace cortexm0

#endif
