# OpenHardware - many i8086 steps in one crossing into the core.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""The Python side of `core/i8086/run.cc` (OH-691).

A caller that steps a program with `abi.Cpu.step` crosses into the core once
an instruction, and the crossing costs far more than the instruction does.
`run` takes a whole budget in one.
"""

from __future__ import annotations

import ctypes

from core.i8086 import abi


def check(cpu: abi.Cpu) -> None:
    """Raise `AbiError` if the library `cpu` runs on has no `i8086_run`.

    `abi.load` accepts a library built before run.cc was, because the ABI it
    checks is abi.h's and that did not change."""
    if not hasattr(cpu._lib, "i8086_run"):
        raise abi.AbiError(
            "the i8086 library exports no 'i8086_run': it is older than "
            "core/i8086/run.cc. Run: python tools/build_core.py")


def run(cpu: abi.Cpu, limit: int) -> tuple[int, bool, abi.AbiError | None]:
    """Up to `limit` steps in one call into the core: how many it took,
    whether the processor is still running, and what stopped it if that was
    an error.

    The machine, the count and the error are what calling `cpu.step` that
    many times gives, and as there, the HLT that halts is a step taken. An
    `Unimplemented` or a `HostFault` is returned and not raised, because the
    steps before it were taken and a caller needs their number; its own step
    is not one of them.

    Nothing else may use `cpu` until this returns: ctypes lets other threads
    run during the call.
    """
    if not 0 <= limit < 1 << 32:
        raise abi.AbiError(f"{limit} steps is not a count one run can take")
    handle = cpu._check()
    check(cpu)
    function = cpu._lib.i8086_run
    function.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)]
    function.restype = ctypes.c_int
    taken = ctypes.c_uint32()
    try:
        status = function(handle, limit, ctypes.byref(taken))
    except OSError as fault:
        error = cpu._host_fault(fault, "executing", None)
        error.__cause__ = fault
        return taken.value, True, error
    if status == abi.STEP_UNIMPLEMENTED:
        # The core changes nothing at an opcode it has not got, so stepping
        # onto it again raises the error a step would have: `Unimplemented`,
        # or a `HostFault` from the decoder that words it.
        try:
            cpu.step()
        except (abi.Unimplemented, abi.HostFault) as error:
            return taken.value, True, error
        raise abi.AbiError("i8086_run stopped at an opcode i8086_step runs")
    return taken.value, status != abi.STEP_HALTED, None
