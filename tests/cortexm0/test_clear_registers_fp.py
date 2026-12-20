# OpenHardware -- `clear_registers` resets what the architecture's TakeReset
# resets of the FP extension (OH-367).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ARM DDI0403E B1.5.5 TakeReset: CONTROL.FPCA = 0, and FPCCR, CPACR and the
# rest of the System Control Space take their reset values. The model already
# reset the System Control Space; FPCA, the S registers and FPSCR were left as
# the previous image set them, so an exception taken by the next image stacked
# an extended frame (EXC_RETURN 0xFFFFFFED rather than 0xFFFFFFFD).

import pytest

from tests.cortexm0.test_special_registers import abi, m4  # noqa: F401  (fixtures)

CONTROL_FPCA = 1 << 2
FPCCR = 0xE000EF34
FPCCR_RESET = 0xC0000000  # ASPEN and LSPEN set, the rest clear


def test_clear_registers_clears_fpca_and_the_fp_state(m4):
    """An image that set FPCA, filled S0-S31 and wrote FPSCR leaves none of
    it for the next one."""
    m4.set_fp([0xA5A5A5A5 + i for i in range(32)], 0x90000010, CONTROL_FPCA)
    before = m4.get_fp()
    assert before.control == CONTROL_FPCA  # the setup took, so the check bites

    m4.clear_registers()

    after = m4.get_fp()
    assert after.control == 0
    assert after.fpscr == 0
    assert list(after.s) == [0] * 32


def test_clear_registers_also_resets_fpccr(m4):
    """Held beside FPCA because both are TakeReset's, and the model resets one
    already -- the test says the pair stays together."""
    m4.write_word(FPCCR, 0)
    m4.clear_registers()
    assert m4.read_word(FPCCR) == FPCCR_RESET
