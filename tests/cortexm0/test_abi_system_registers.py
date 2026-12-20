# OpenHardware — the host ABI's view of MSP, PSP, BASEPRI, FAULTMASK and the
# whole of CONTROL (OH-366).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Until OH-366 the ABI could not read or write any of these: `get_fp`'s
# `control` carried FPCA and nothing else, and a harness that wanted an RTOS
# image's stacks or masks had to run an `MRS` itself. Each register here is
# held against the answer an `MRS` from the image gives, which is the
# architecture's own statement of it (ARM DDI0403E B5.2.2), and not against
# the core's internal fields.

import pytest

from tests.cortexm0.test_special_registers import (  # noqa: F401  (fixtures)
    BASEPRI, CONTROL, FAULTMASK, FPCA, MSP, MSP0, PSP, PSP0, SPSEL,
    abi, m4, mrs, msr, reg, start, steps,
)

# r0..r4 take MSP, PSP, BASEPRI, FAULTMASK, CONTROL as the image reads them.
READ_ALL = (mrs(0, MSP) + mrs(1, PSP) + mrs(2, BASEPRI)
            + mrs(3, FAULTMASK) + mrs(4, CONTROL))


def as_tuple(system) -> tuple[int, int, int, int, int]:
    return (system.msp, system.psp, system.basepri, system.faultmask,
            system.control)


def test_get_system_agrees_with_what_the_image_reads_after_it_wrote_them(m4):
    """The image writes every register with `MSR`; the ABI then reports what
    an `MRS` reads, including SPSEL, which `get_fp`'s `control` never could."""
    start(m4,
          msr(PSP, 0) + msr(BASEPRI, 1) + msr(FAULTMASK, 2) + msr(CONTROL, 3)
          + mrs(5, MSP) + mrs(6, PSP) + mrs(7, BASEPRI)
          + mrs(8, FAULTMASK) + mrs(9, CONTROL),
          {0: PSP0, 1: 0x60, 2: 1, 3: SPSEL | FPCA})
    steps(m4, 4 + 5)
    read = tuple(reg(m4, n) for n in range(5, 10))
    assert read == (MSP0, PSP0, 0x60, 1, SPSEL | FPCA)
    assert as_tuple(m4.get_system()) == read


def test_set_system_is_what_the_image_then_reads(m4):
    """Written through the ABI, each register reads back by `MRS` as written
    -- both stacks, BASEPRI, FAULTMASK, and CONTROL's SPSEL and FPCA."""
    start(m4, READ_ALL)
    m4.set_system(msp=MSP0 - 0x100, psp=PSP0 - 0x40, basepri=0x40, faultmask=1,
                  control=SPSEL | FPCA)
    steps(m4, 5)
    assert tuple(reg(m4, n) for n in range(5)) == (
        MSP0 - 0x100, PSP0 - 0x40, 0x40, 1, SPSEL | FPCA)


def test_set_system_selects_the_stack_before_it_writes_the_two(m4):
    """With SPSEL set, R13 is the process stack, so the PSP written is the one
    in use and MSP is the banked one -- the ABI must not write them in the
    other order and leave each in the other's place."""
    m4.set_system(msp=0x20001000, psp=0x20002000, control=SPSEL)
    assert m4.get_regs().r[13] == 0x20002000
    assert as_tuple(m4.get_system())[:2] == (0x20001000, 0x20002000)
    m4.set_system(msp=0x20003000, psp=0x20004000, control=0)
    assert m4.get_regs().r[13] == 0x20003000
    assert as_tuple(m4.get_system())[:2] == (0x20003000, 0x20004000)


def test_basepri_keeps_only_the_bits_a_priority_field_implements(m4):
    """Eight priority bits are not all implemented; `MSR BASEPRI` keeps the
    top three here, and the ABI must agree with the image's read of it."""
    m4.set_system(msp=MSP0, psp=PSP0, basepri=0xFF)
    assert m4.get_system().basepri == 0xE0
    start(m4, mrs(0, BASEPRI))
    steps(m4, 2)
    assert reg(m4, 0) == 0xE0


def test_control_reports_only_the_bits_the_core_models(m4):
    """nPRIV is not modelled and reads as zero, as `MRS CONTROL` reads it."""
    m4.set_system(msp=MSP0, psp=PSP0, control=0b111)
    assert m4.get_system().control == SPSEL | FPCA


def test_fpca_is_not_reported_outside_armv7em(m4, abi):
    """`MRS CONTROL` reads FPCA as zero on Armv6-M, and so does the ABI."""
    m4.set_system(msp=MSP0, psp=PSP0, control=FPCA)
    assert m4.get_system().control == FPCA
    m4.set_profile(abi.PROFILE_V6M)
    assert m4.get_system().control == 0


def test_the_fp_struct_leaves_spsel_alone(m4):
    """`set_fp` carries FPCA only; writing it must not clear SPSEL, which the
    other struct now owns."""
    m4.set_system(msp=MSP0, psp=PSP0, control=SPSEL)
    m4.set_fp([0] * 32, 0, control=FPCA)
    assert m4.get_system().control == SPSEL | FPCA
    assert m4.get_fp().control == FPCA
