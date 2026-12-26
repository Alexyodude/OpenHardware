// OpenHardware - many i8086 steps in one call.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-691. Declared here and not in abi.h: `core/i8086/run.py` is its only
// caller, and it checks for the symbol by name.

#include "abi.h"

/// Step up to `limit` times, stopping after the first i8086_step that does
/// not return 0, and return what the last one returned; 0 when all `limit`
/// were taken, or `limit` is 0.
///
/// `*retired` is how many instructions finished: a halt (2) is one, since HLT
/// ran, and an opcode the core has not got (1) is not. It is zeroed first and
/// written after every step rather than once at the end, so if the core
/// faults on the host and this never returns, it still says how many had
/// finished.
///
/// A loop over i8086_step and nothing more, so a run and as many steps leave
/// the same machine: what it saves is the caller's crossing into the core.
extern "C" I8086_API int i8086_run(I8086Cpu* cpu, uint32_t limit,
                                   volatile uint32_t* retired) {
    // The count is kept here and only stored through `retired`, which is
    // volatile so that the store of every step is really made.
    uint32_t taken = 0;
    *retired = taken;
    while (taken < limit) {
        const int status = i8086_step(cpu);
        if (status != 1) {
            *retired = ++taken;
        }
        if (status != 0) {
            return status;
        }
    }
    return 0;
}
