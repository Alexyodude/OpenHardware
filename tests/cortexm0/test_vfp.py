# OpenHardware — FPv4-SP on the Armv7E-M core, by hand (OH-271).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The cases here are the ones the oracle cannot generate, or cannot be trusted
# to: the access gate (Unicorn enables CPACR at reset and cannot be asked to
# fault), the lazy-stacking and FPCA side effects of ExecuteFPCheck, the
# registers' reset values and write masks, and a handful of results whose
# answer is written in the ARM ARM rather than computed by either emulator.
# The last section holds everything else to Unicorn and icicle, through
# `m4/fp_vectors.json.gz`.
#
# The hand-held results are, in particular, everything `tools/m4_oracle.py`
# records the oracles disagreeing on: icicle raises no cumulative flag,
# ignores RMode, FZ and DN, writes the x86 default NaN, and cannot execute
# VCVTR or a fixed-point VCVT. Each such test cites the ARM ARM pseudocode
# function (ARM DDI0403E, A2.5) that gives its answer.
#
# Every encoding below was assembled by clang for
# `-mcpu=cortex-m4 -mfpu=fpv4-sp-d16`; the mnemonic beside each is what it
# assembled.

import gzip
import json
import pathlib

import pytest

from tests.cortexm0.conftest import PC, SANDBOX
from tools import m4_oracle

M4 = pathlib.Path(__file__).resolve().parent / "m4"

CPACR = 0xE000ED88
FPCCR = 0xE000EF34
FPCAR = 0xE000EF38
FPDSCR = 0xE000EF3C

CP10_CP11_FULL = 0xF << 20
FPCCR_ASPEN = 1 << 31
FPCCR_LSPEN = 1 << 30
FPCCR_LSPACT = 1 << 0
CONTROL_FPCA = 1 << 2

ONE = 0x3F800000
TWO = 0x40000000
THREE = 0x40400000

VADD_S0_S1_S2 = (0xEE30, 0x0A81)
VSUB_S0_S1_S2 = (0xEE30, 0x0AC1)
VMUL_S0_S1_S2 = (0xEE20, 0x0A81)
VDIV_S0_S1_S2 = (0xEE80, 0x0A81)
VSQRT_S0_S2 = (0xEEB1, 0x0AC1)
VLDR_S5_R0_8 = (0xEDD0, 0x2A02)
VSTR_S5_R0_M8 = (0xED40, 0x2A02)
VLDR_D3_R1 = (0xED91, 0x3B00)
VSTR_D3_R1_4 = (0xED81, 0x3B01)
VLDR_S0_PC_8 = (0xED9F, 0x0A02)
VPUSH_S16_S31 = (0xED2D, 0x8A10)
VPOP_S16_S31 = (0xECBD, 0x8A10)
VLDMIA_R0_S0_S3 = (0xECB0, 0x0A04)
VSTMDB_R0_D0_D1 = (0xED20, 0x0B04)
VMOV_R2_S7 = (0xEE13, 0x2A90)
VMOV_S7_R2 = (0xEE03, 0x2A90)
VMOV_R2_R3_S7_S8 = (0xEC53, 0x2A33)
VMOV_S7_S8_R2_R3 = (0xEC43, 0x2A33)
VMOV_R2_R3_D4 = (0xEC53, 0x2B14)
VMOV_R2_D3_1 = (0xEE33, 0x2B10)
VMOV_D3_1_R2 = (0xEE23, 0x2B10)
VMRS_R2 = (0xEEF1, 0x2A10)
VMSR_R2 = (0xEEE1, 0x2A10)
VMRS_APSR = (0xEEF1, 0xFA10)
VMOV_S31_ONE = (0xEEF7, 0xFA00)
VMOV_S1_MINUS_HALF = (0xEEFE, 0x0A00)
VCMP_S2_S3 = (0xEEB4, 0x1A61)
VCMP_S2_ZERO = (0xEEB5, 0x1A40)
VCVT_S32_F32_S2_S3 = (0xEEBD, 0x1AE1)
VCVTR_S32_F32_S2_S3 = (0xEEBD, 0x1A61)
VCVT_F32_S32_S2_S3 = (0xEEB8, 0x1AE1)
VCVT_S32_F32_S2_FBITS4 = (0xEEBE, 0x1ACE)
VCVT_F32_U16_S2_FBITS8 = (0xEEBB, 0x1A44)
VCVTT_F16_F32_S2_S3 = (0xEEB3, 0x1AE1)
VCVTB_F32_F16_S2_S3 = (0xEEB2, 0x1A61)
VFMA_S0_S1_S2 = (0xEEA0, 0x0A81)
VNMLA_S0_S1_S2 = (0xEE10, 0x0AC1)
VADD_F64 = (0xEE31, 0x0B02)

#: One of each group, for the gate: data processing, the other group, a load,
#: a store multiple, both transfer widths, VMRS, and a double-precision
#: encoding FPv4-SP does not have -- which still faults NOCP, because the
#: access check comes before the decode.
GATED = [VADD_S0_S1_S2, VMOV_S31_ONE, VLDR_S5_R0_8, VPUSH_S16_S31, VMOV_R2_S7,
         VMOV_R2_R3_D4, VMRS_R2, VMSR_R2, VADD_F64]


@pytest.fixture
def abi():
    return pytest.importorskip("core.cortexm0.abi")


@pytest.fixture
def m4(cpu, abi):
    cpu.set_profile(abi.PROFILE_V7EM)
    cpu.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    cpu.set_fp([0] * 32, 0)
    yield cpu
    cpu.set_profile(abi.PROFILE_V6M)


def place(cpu, *encodings) -> None:
    data = b"".join(h.to_bytes(2, "little") for pair in encodings for h in pair)
    cpu.write_block(PC, data)


def fpu_on(cpu) -> None:
    cpu.write_word(CPACR, CP10_CP11_FULL)


def snapshot(cpu) -> tuple:
    regs = cpu.get_regs()
    fp = cpu.get_fp()
    return (regs.as_list(), regs.apsr, list(fp.s), fp.fpscr, fp.control,
            cpu.read_block(SANDBOX, 0x1000), cpu.read_word(FPCCR))


def run(cpu, encoding, *, regs=None, s=None, fpscr=0):
    """Execute `encoding` once at PC with the FPU on, and return the FP state.

    CONTROL.FPCA is set first, so ExecuteFPCheck loads nothing from FPDSCR and
    the instruction sees `fpscr` as given; its side effects are tested apart.
    """
    place(cpu, encoding)
    fpu_on(cpu)
    if regs:
        current = cpu.get_regs().as_list()
        for index, value in regs.items():
            current[index] = value
        cpu.set_regs(current, cpu.get_regs().apsr)
    singles = [0] * 32
    for index, value in (s or {}).items():
        singles[index] = value
    cpu.set_fp(singles, fpscr, CONTROL_FPCA)
    cpu.step()
    assert cpu.get_regs().r[15] == PC + 4
    return cpu.get_fp()


def again(cpu) -> None:
    """Put PC and SP back, for a second `run` in the same test."""
    cpu.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)


# --- the gate ---------------------------------------------------------------


def test_every_fp_group_faults_nocp_with_cpacr_clear_and_changes_nothing(m4, abi):
    for encoding in GATED:
        place(m4, encoding)
        m4.set_fp([0x1000 + i for i in range(32)], 0x03C00000)
        before = snapshot(m4)
        with pytest.raises(abi.UsageFault, match="NOCP"):
            m4.step()
        assert snapshot(m4) == before, [hex(h) for h in encoding]


def test_cp10_grants_access_only_as_privileged_or_full(m4, abi):
    # 00 denied, 01 privileged (and this core is always privileged), 10
    # reserved -- which the ARM ARM says reads as denied -- 11 full.
    for field, granted in ((0b00, False), (0b01, True), (0b10, False), (0b11, True)):
        m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
        place(m4, VADD_S0_S1_S2)
        m4.write_word(CPACR, (field << 20) | (field << 22))
        if granted:
            m4.step()
            assert m4.get_regs().r[15] == PC + 4
        else:
            with pytest.raises(abi.UsageFault):
                m4.step()


def test_a_double_precision_encoding_with_the_fpu_on_is_unimplemented(m4, abi):
    place(m4, VADD_F64)
    fpu_on(m4)
    with pytest.raises(abi.Unimplemented):
        m4.step()


def test_coprocessor_op1_11xxxx_is_undefined_and_not_a_load_or_store(m4, abi):
    # hw1 0xEF00-0xEFFF is op1 = 11xxxx in the coprocessor space, UNDEFINED
    # whatever the coprocessor (DDI0403E A5.3.18). Read with P in bit 8 it
    # would be a VSTR and a VLDR of S0 at [r0], so a pointer into the sandbox
    # makes a wrong decode visible as a write or a load.
    for encoding in ((0xEF00, 0x0A00), (0xEF10, 0x0A00)):
        m4.set_regs([SANDBOX + 0x400] + [0] * 12 + [SANDBOX + 0x800, 0, PC], 0)
        place(m4, encoding)
        fpu_on(m4)
        m4.set_fp([0x3F800000] + [0] * 31, 0)
        before = snapshot(m4)
        with pytest.raises(abi.Unimplemented):
            m4.step()
        assert snapshot(m4) == before, [hex(h) for h in encoding]


def test_the_fp_registers_are_absent_under_armv6m(cpu, abi):
    cpu.set_profile(abi.PROFILE_V6M)
    for address in (CPACR, FPCCR, FPCAR, FPDSCR):
        assert not cpu.is_mapped(address), hex(address)


def test_the_fp_system_registers_reset_and_mask_as_the_m4_does(m4):
    assert m4.read_word(CPACR) == 0
    assert m4.read_word(FPCCR) == FPCCR_ASPEN | FPCCR_LSPEN
    assert m4.read_word(FPCAR) == 0
    assert m4.read_word(FPDSCR) == 0
    for address, mask in ((CPACR, 0x00F00000), (FPCAR, 0xFFFFFFF8),
                          (FPDSCR, 0x07C00000), (FPCCR, 0xC000017B)):
        m4.write_word(address, 0xFFFFFFFF)
        assert m4.read_word(address) == mask, hex(address)


def test_fpscr_keeps_only_the_bits_fpv4_sp_has(m4):
    m4.set_fp([0] * 32, 0xFFFFFFFF)
    assert m4.get_fp().fpscr == 0xF7C0009F


def test_the_fp_registers_round_trip_through_the_abi(m4, abi):
    singles = [(0x9E3779B9 * (i + 1)) & 0xFFFFFFFF for i in range(32)]
    m4.set_fp(singles, 0x80000001, abi.CONTROL_FPCA)
    fp = m4.get_fp()
    assert list(fp.s) == singles
    assert fp.fpscr == 0x80000001
    assert fp.control == abi.CONTROL_FPCA


# --- ExecuteFPCheck's side effects ------------------------------------------


def test_the_first_fp_instruction_sets_fpca_and_loads_fpdscr(m4, abi):
    """FPCCR.ASPEN is set at reset, so a context's first FP instruction marks
    it as owning FP state and takes FPSCR's AHP, DN, FZ and RMode from
    FPDSCR. NZCV and the cumulative flags are its own and stay."""
    place(m4, VADD_S0_S1_S2)
    fpu_on(m4)
    m4.write_word(FPDSCR, 0x07C00000)
    m4.set_fp([0] * 32, 0x90000010, 0)
    m4.step()
    fp = m4.get_fp()
    assert fp.control == abi.CONTROL_FPCA
    assert fp.fpscr == 0x97C00010


def test_fpdscr_is_not_reloaded_once_fpca_is_set(m4, abi):
    place(m4, VADD_S0_S1_S2)
    fpu_on(m4)
    m4.write_word(FPDSCR, 0x07C00000)
    m4.set_fp([0] * 32, 0, abi.CONTROL_FPCA)
    m4.step()
    assert m4.get_fp().fpscr == 0


def test_without_aspen_fpca_stays_clear(m4):
    place(m4, VADD_S0_S1_S2)
    fpu_on(m4)
    m4.write_word(FPCCR, 0)
    m4.step()
    assert m4.get_fp().control == 0


def test_lazy_preservation_fills_the_reserved_frame_and_clears_lspact(m4):
    """An exception that reserved FP space and did not fill it leaves LSPACT
    set and FPCAR at S0's slot; the first FP instruction writes S0-S15 there
    and FPSCR after them -- the values from before it executes."""
    frame = SANDBOX + 0x100
    place(m4, VADD_S0_S1_S2)
    fpu_on(m4)
    m4.write_word(FPCCR, FPCCR_ASPEN | FPCCR_LSPEN | FPCCR_LSPACT)
    m4.write_word(FPCAR, frame)
    singles = [0x40000000 + i for i in range(32)]
    m4.set_fp(singles, 0x20000000, 4)
    m4.step()
    saved = m4.read_block(frame, 0x44)
    assert [int.from_bytes(saved[4 * i:4 * i + 4], "little") for i in range(17)] == \
        singles[:16] + [0x20000000]
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0
    assert m4.get_fp().s[0] != singles[0]  # the add happened after


def test_lazy_preservation_to_nowhere_faults_and_changes_nothing(m4, abi):
    place(m4, VADD_S0_S1_S2)
    fpu_on(m4)
    m4.write_word(FPCCR, FPCCR_ASPEN | FPCCR_LSPEN | FPCCR_LSPACT)
    m4.write_word(FPCAR, 0x60000000)
    before = snapshot(m4)
    with pytest.raises(abi.MemoryFault):
        m4.step()
    assert snapshot(m4) == before


# --- exception entry and return with an FP context ---------------------------
#
# PushStack, UpdateFPCCR and PopStack, ARM DDI0403E B1.5.7 and B1.5.8. A
# context with CONTROL.FPCA set stacks the 0x68-byte extended frame -- the
# eight words, S0-S15 at +0x20, FPSCR at +0x60 -- and EXC_RETURN bit 4 clear
# says so. Under FPCCR.LSPEN the FP part is reserved, not written: LSPACT and
# FPCAR record where, and the handler's first FP instruction fills it.

SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08
ICSR_PENDSTSET = 1 << 26
FPCCR_THREAD = 1 << 3
FPCCR_HFRDY = 1 << 4
FPCCR_USER = 1 << 1

VMOV_S0_ONE = (0xEEB7, 0x0A00)
BX_LR = (0x4770,)
B_SELF = (0xE7FE,)
VECTORS = SANDBOX + 0x1000
HANDLER = SANDBOX + 0x1400
#: The m4 fixture's SP, which is already eight-byte aligned.
STACK_TOP = SANDBOX + 0x800
EXTENDED = STACK_TOP - 0x68
#: Distinct and none of them zero, so a slot read from the wrong offset shows.
SINGLES = [0x41000000 + 0x1111 * i for i in range(32)]
#: N and C, RMode RM, FZ, and IXC|IOC: control and flags both, so a return
#: that restored only one half is caught.
SAVED_FPSCR = 0xA1800011


def take_systick(cpu, *handler) -> None:
    """Pend SysTick over a thread spinning at PC, and step into `handler`."""
    cpu.write_word(SCB_VTOR, VECTORS)
    cpu.write_word(VECTORS + 4 * 15, HANDLER | 1)
    code = b"".join(h.to_bytes(2, "little") for group in handler for h in group)
    cpu.write_block(HANDLER, code)
    cpu.write_block(PC, (0xE7FE).to_bytes(2, "little"))
    cpu.write_word(SCB_ICSR, ICSR_PENDSTSET)
    cpu.step()
    assert cpu.get_regs().r[15] == HANDLER


def words(cpu, address, count) -> list[int]:
    data = cpu.read_block(address, 4 * count)
    return [int.from_bytes(data[4 * i:4 * i + 4], "little") for i in range(count)]


def fp_context(cpu, fpccr) -> None:
    fpu_on(cpu)
    cpu.write_word(FPCCR, fpccr)
    cpu.set_fp(SINGLES, SAVED_FPSCR, CONTROL_FPCA)


def test_without_fpca_the_frame_is_the_basic_one(m4):
    """A context that never used the FPU stacks eight words and returns with
    EXC_RETURN bit 4 set -- the Armv6-M frame, whatever the FPU's state."""
    fpu_on(m4)
    take_systick(m4, BX_LR)
    regs = m4.get_regs()
    assert regs.r[13] == STACK_TOP - 0x20
    assert regs.r[14] == 0xFFFFFFF9
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0


def test_fpca_with_lspen_clear_stacks_s0_to_s15_and_fpscr_now(m4):
    fp_context(m4, FPCCR_ASPEN)
    take_systick(m4, VMOV_S0_ONE, BX_LR)
    regs = m4.get_regs()
    assert regs.r[13] == EXTENDED
    assert regs.r[14] == 0xFFFFFFE9
    assert words(m4, EXTENDED + 0x20, 17) == SINGLES[:16] + [SAVED_FPSCR]
    assert m4.get_fp().control & CONTROL_FPCA == 0, "the handler is a new context"
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0

    m4.step()  # the handler's own FP: FPCA again, FPSCR's controls from FPDSCR
    fp = m4.get_fp()
    assert fp.s[0] == ONE and fp.control & CONTROL_FPCA
    assert fp.fpscr == SAVED_FPSCR & ~0x07C00000

    m4.step()  # bx lr
    regs, fp = m4.get_regs(), m4.get_fp()
    assert regs.r[15] == PC and regs.r[13] == STACK_TOP
    assert m4.read_word(SCB_ICSR) & 0x1FF == 0
    assert list(fp.s) == SINGLES, "S0-S15 from the frame, S16-S31 never moved"
    assert fp.fpscr == SAVED_FPSCR
    assert fp.control & CONTROL_FPCA, "EXC_RETURN bit 4 clear puts FPCA back"


def test_fpca_with_lspen_reserves_the_space_and_records_where(m4):
    """Lazy stacking: the 0x68 bytes are taken from SP and nothing is written
    in the FP part. FPCAR names S0's slot; LSPACT, THREAD and HFRDY are set,
    USER clear -- this core is always privileged. Entered from an SP that is
    not eight-byte aligned, so FPCAR also shows the frame was realigned."""
    m4.set_regs([0] * 13 + [STACK_TOP + 4, 0, PC], 0)
    fp_context(m4, FPCCR_ASPEN | FPCCR_LSPEN | FPCCR_USER)
    m4.write_block(EXTENDED + 0x20, bytes(0x48))
    take_systick(m4, BX_LR)
    regs = m4.get_regs()
    assert regs.r[13] == EXTENDED
    assert regs.r[14] == 0xFFFFFFE9
    assert words(m4, EXTENDED + 0x20, 18) == [0] * 18, "lazily: nothing yet"
    assert m4.read_word(FPCAR) == EXTENDED + 0x20
    fpccr = m4.read_word(FPCCR)
    assert fpccr & (FPCCR_LSPACT | FPCCR_THREAD | FPCCR_HFRDY) == \
        FPCCR_LSPACT | FPCCR_THREAD | FPCCR_HFRDY
    assert fpccr & FPCCR_USER == 0
    assert m4.get_fp().control & CONTROL_FPCA == 0

    m4.step()  # bx lr, with the reservation never filled
    regs, fp = m4.get_regs(), m4.get_fp()
    assert regs.r[13] == STACK_TOP + 4, "the realignment is put back"
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0
    assert list(fp.s) == SINGLES and fp.fpscr == SAVED_FPSCR
    assert fp.control & CONTROL_FPCA


def test_a_handler_that_uses_the_fpu_fills_the_lazy_frame_and_return_reads_it(m4):
    fp_context(m4, FPCCR_ASPEN | FPCCR_LSPEN)
    take_systick(m4, VMOV_S0_ONE, BX_LR)
    m4.step()
    assert words(m4, EXTENDED + 0x20, 17) == SINGLES[:16] + [SAVED_FPSCR]
    assert m4.read_word(FPCCR) & FPCCR_LSPACT == 0
    assert m4.get_fp().s[0] == ONE
    m4.step()
    fp = m4.get_fp()
    assert list(fp.s) == SINGLES and fp.fpscr == SAVED_FPSCR
    assert m4.get_regs().r[13] == STACK_TOP


def test_armv6m_refuses_an_exc_return_naming_the_extended_frame(cpu, abi):
    """0xFFFFFFE9 is not a return value Armv6-M has: there is no FP part to
    unstack, and taking it as the basic frame would be a guess."""
    cpu.set_regs([0] * 13 + [STACK_TOP, 0, PC], 0)
    # movs r0, #0; subs r0, #23; bx r0 -- r0 = 0xFFFFFFE9
    take_systick(cpu, (0x2000, 0x3817, 0x4700))
    cpu.step()
    cpu.step()
    before = (cpu.get_regs().as_list(), cpu.read_word(SCB_ICSR))
    with pytest.raises(abi.MemoryFault):
        cpu.step()
    assert (cpu.get_regs().as_list(), cpu.read_word(SCB_ICSR)) == before


# --- loads and stores --------------------------------------------------------


def test_vldr_and_vstr_move_a_single(m4):
    m4.write_word(SANDBOX + 8, 0xCAFEF00D)
    fp = run(m4, VLDR_S5_R0_8, regs={0: SANDBOX})
    assert fp.s[5] == 0xCAFEF00D
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VSTR_S5_R0_M8, regs={0: SANDBOX + 16}, s={5: 0x12345678})
    assert m4.read_word(SANDBOX + 8) == 0x12345678


def test_a_double_is_its_two_singles_low_word_first(m4):
    m4.write_block(SANDBOX, (0x11111111).to_bytes(4, "little") +
                   (0x22222222).to_bytes(4, "little"))
    fp = run(m4, VLDR_D3_R1, regs={1: SANDBOX})
    assert (fp.s[6], fp.s[7]) == (0x11111111, 0x22222222)
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VSTR_D3_R1_4, regs={1: SANDBOX + 0x40}, s={6: 0xAAAA0000, 7: 0xBBBB0000})
    assert m4.read_word(SANDBOX + 0x44) == 0xAAAA0000
    assert m4.read_word(SANDBOX + 0x48) == 0xBBBB0000


def test_vldr_literal_reads_from_the_aligned_pc(m4):
    # Align(PC + 4, 4) + 8, with the instruction at a word-aligned PC.
    m4.write_word(PC + 12, 0x3EAAAAAB)
    fp = run(m4, VLDR_S0_PC_8)
    assert fp.s[0] == 0x3EAAAAAB


def test_vpush_and_vpop_round_trip_s16_to_s31(m4):
    sp = SANDBOX + 0x800
    singles = {16 + i: 0x01010101 * (i + 1) for i in range(16)}
    run(m4, VPUSH_S16_S31, s=singles)
    assert m4.get_regs().r[13] == sp - 64
    assert [m4.read_word(sp - 64 + 4 * i) for i in range(16)] == list(singles.values())
    m4.set_regs([0] * 13 + [sp - 64, 0, PC], 0)
    fp = run(m4, VPOP_S16_S31)
    assert m4.get_regs().r[13] == sp
    assert list(fp.s[16:]) == list(singles.values())


def test_vldmia_writes_back_past_the_words_and_vstmdb_before_them(m4):
    for i in range(4):
        m4.write_word(SANDBOX + 4 * i, 0x100 + i)
    fp = run(m4, VLDMIA_R0_S0_S3, regs={0: SANDBOX})
    assert list(fp.s[:4]) == [0x100, 0x101, 0x102, 0x103]
    assert m4.get_regs().r[0] == SANDBOX + 16
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VSTMDB_R0_D0_D1, regs={0: SANDBOX + 0x40}, s={0: 7, 1: 8, 2: 9, 3: 10})
    assert m4.get_regs().r[0] == SANDBOX + 0x30
    assert [m4.read_word(SANDBOX + 0x30 + 4 * i) for i in range(4)] == [7, 8, 9, 10]


def test_an_unaligned_vldr_faults_unaligned_and_changes_nothing(m4, abi):
    place(m4, VLDR_S5_R0_8)
    fpu_on(m4)
    m4.set_regs([SANDBOX + 2] + [0] * 12 + [SANDBOX + 0x800, 0, PC], 0)
    before = snapshot(m4)
    with pytest.raises(abi.UsageFault, match="unaligned"):
        m4.step()
    assert snapshot(m4) == before


def test_a_vstm_that_runs_off_memory_writes_nothing(m4, abi):
    """The last word is outside SRAM: on this core nothing is written and the
    step reports the fault, rather than leaving the first words stored."""
    from tests.cortexm0.conftest import SRAM, SRAM_SIZE
    place(m4, VSTMDB_R0_D0_D1)
    fpu_on(m4)
    end = SRAM + SRAM_SIZE
    m4.set_regs([end + 8] + [0] * 12 + [SANDBOX + 0x800, 0, PC], 0)
    m4.set_fp([0xEE] * 32, 0)
    tail = m4.read_block(end - 8, 8)
    with pytest.raises(abi.MemoryFault):
        m4.step()
    assert m4.read_block(end - 8, 8) == tail
    assert m4.get_regs().r[0] == end + 8


# --- transfers ---------------------------------------------------------------


def test_vmov_between_core_and_single_registers(m4):
    fp = run(m4, VMOV_S7_R2, regs={2: 0xDEADBEEF})
    assert fp.s[7] == 0xDEADBEEF
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VMOV_R2_S7, s={7: 0x0BADF00D})
    assert m4.get_regs().r[2] == 0x0BADF00D


def test_vmov_of_two_singles_and_of_a_double(m4):
    fp = run(m4, VMOV_S7_S8_R2_R3, regs={2: 0xA, 3: 0xB})
    assert (fp.s[7], fp.s[8]) == (0xA, 0xB)
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VMOV_R2_R3_S7_S8, s={7: 0xC, 8: 0xD})
    assert m4.get_regs().r[2:4] == [0xC, 0xD]
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VMOV_R2_R3_D4, s={8: 0xE, 9: 0xF})
    assert m4.get_regs().r[2:4] == [0xE, 0xF]


def test_vmov_scalar_is_the_upper_single_of_the_double(m4):
    fp = run(m4, VMOV_D3_1_R2, regs={2: 0x77})
    assert (fp.s[6], fp.s[7]) == (0, 0x77)
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VMOV_R2_D3_1, s={7: 0x88})
    assert m4.get_regs().r[2] == 0x88


def test_vmsr_masks_and_vmrs_reads_back(m4):
    fp = run(m4, VMSR_R2, regs={2: 0xFFFFFFFF})
    assert fp.fpscr == 0xF7C0009F
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    run(m4, VMRS_R2, fpscr=0x60000001)
    assert m4.get_regs().r[2] == 0x60000001


def test_vmrs_apsr_nzcv_copies_the_comparison_into_the_flags(m4):
    run(m4, VMRS_APSR, fpscr=0x80000000 | 0x10)
    assert m4.get_regs().apsr == 0x80000000


# --- results the ARM ARM states ---------------------------------------------


def test_vadd_one_and_two_is_three(m4):
    fp = run(m4, VADD_S0_S1_S2, s={1: ONE, 2: TWO})
    assert fp.s[0] == THREE
    assert fp.fpscr == 0


def test_vmov_immediate_expands_as_vfpexpandimm(m4):
    assert run(m4, VMOV_S31_ONE).s[31] == ONE
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    assert run(m4, VMOV_S1_MINUS_HALF).s[1] == 0xBF000000


def test_vcmp_sets_fpscr_nzcv(m4):
    cases = [((ONE, TWO), 0x80000000),         # less than: N
             ((TWO, ONE), 0x20000000),         # greater than: C
             ((ONE, ONE), 0x60000000),         # equal: Z C
             ((ONE, 0x7FC00000), 0x30000000)]  # unordered: C V
    for (a, b), nzcv in cases:
        m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
        fp = run(m4, VCMP_S2_S3, s={2: a, 3: b})
        assert fp.fpscr == nzcv, (hex(a), hex(b))
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    assert run(m4, VCMP_S2_ZERO, s={2: 0x80000000}).fpscr == 0x60000000  # -0 == +0


def test_vcvt_truncates_and_vcvtr_follows_rmode(m4):
    two_and_a_half = 0x40200000
    assert run(m4, VCVT_S32_F32_S2_S3, s={3: two_and_a_half}).s[2] == 2
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    # Round to nearest, ties to even: 2.5 is 2, and inexact.
    fp = run(m4, VCVTR_S32_F32_S2_S3, s={3: two_and_a_half})
    assert (fp.s[2], fp.fpscr) == (2, 0x10)
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    # Round towards plus infinity: 3.
    fp = run(m4, VCVTR_S32_F32_S2_S3, s={3: two_and_a_half}, fpscr=1 << 22)
    assert fp.s[2] == 3
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    assert run(m4, VCVT_F32_S32_S2_S3, s={3: 0xFFFFFFFD}).s[2] == 0xC0400000  # -3.0


def test_vcvt_fixed_point_works_in_place(m4):
    # 2.5 with four fraction bits is 40; 0x0280 with eight is 2.5.
    assert run(m4, VCVT_S32_F32_S2_FBITS4, s={2: 0x40200000}).s[2] == 40
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    assert run(m4, VCVT_F32_U16_S2_FBITS8, s={2: 0xFFFF0280}).s[2] == 0x40200000


def test_vcvt_half_precision_keeps_the_other_half(m4):
    # 1.0 as binary16 is 0x3C00, written into the top half; the bottom stays.
    fp = run(m4, VCVTT_F16_F32_S2_S3, s={2: 0x0000ABCD, 3: ONE})
    assert fp.s[2] == 0x3C00ABCD
    m4.set_regs([0] * 13 + [SANDBOX + 0x800, 0, PC], 0)
    assert run(m4, VCVTB_F32_F16_S2_S3, s={3: 0x12343C00}).s[2] == ONE


def test_vfma_rounds_once_where_vmla_would_round_twice(m4):
    """(1 + 2^-23) * (1 - 2^-23) is 1 - 2^-46: VFMA adds -1 to the exact
    product and gets -2^-46, where a rounded product would be 1.0 and the sum
    zero. Only the fused form sees the bits below the 24th."""
    fp = run(m4, VFMA_S0_S1_S2, s={0: 0xBF800000, 1: 0x3F800001, 2: 0x3F7FFFFE})
    assert fp.s[0] == 0xA8800000


def test_vnmla_negates_both_the_accumulator_and_the_product(m4):
    # -(3) + -(1 * 2) = -5
    fp = run(m4, VNMLA_S0_S1_S2, s={0: THREE, 1: ONE, 2: TWO})
    assert fp.s[0] == 0xC0A00000


# --- what the oracles disagree on, from the ARM ARM -------------------------
#
# FPSCR bits, ARM DDI0403E B1.4.3 / A2.5.
IOC, DZC, OFC, UFC, IXC, IDC = 0x01, 0x02, 0x04, 0x08, 0x10, 0x80
FZ, DN, AHP = 1 << 24, 1 << 25, 1 << 26
RP, RM, RZ = 1 << 22, 2 << 22, 3 << 22
INF, MAX, DEFAULT_NAN = 0x7F800000, 0x7F7FFFFF, 0x7FC00000
HALF = 0x3F000000


def test_an_invalid_operation_gives_the_default_nan_and_ioc(m4):
    """FPAdd, FPMul and FPSqrt return FPDefaultNaN -- positive, 0x7FC00000 --
    for inf - inf, 0 * inf and the root of a negative, and raise Invalid
    Operation. icicle's answer is 0xFFC00000 and sets no flag."""
    for encoding, s in ((VSUB_S0_S1_S2, {1: INF, 2: INF}),
                        (VMUL_S0_S1_S2, {1: 0, 2: INF}),
                        (VSQRT_S0_S2, {2: 0xBF800000})):
        again(m4)
        fp = run(m4, encoding, s=s)
        assert (fp.s[0], fp.fpscr) == (DEFAULT_NAN, IOC), encoding


def test_a_nan_operand_propagates_signalling_first_then_first_operand(m4):
    """FPProcessNaNs: a signalling NaN in either operand wins over a quiet
    one, the first operand over the second, and the chosen NaN is quietened
    (FPProcessNaN sets bit 22), sign and payload kept. Only a signalling NaN
    raises IOC."""
    cases = [({1: 0x7FC11111, 2: 0x7F822222}, 0x7FC22222, IOC),
             ({1: 0xFF833333, 2: 0x7F822222}, 0xFFC33333, IOC),
             ({1: 0x7FC11111, 2: 0xFFC22222}, 0x7FC11111, 0),
             ({1: ONE, 2: 0xFFC22222}, 0xFFC22222, 0)]
    for s, result, flags in cases:
        again(m4)
        fp = run(m4, VADD_S0_S1_S2, s=s)
        assert (fp.s[0], fp.fpscr) == (result, flags), s


def test_default_nan_mode_replaces_every_nan_result(m4):
    """FPProcessNaN: with FPSCR.DN set the result is FPDefaultNaN whatever the
    operand was; IOC still follows the operand's signalling bit."""
    fp = run(m4, VADD_S0_S1_S2, s={1: 0xFFC12345, 2: ONE}, fpscr=DN)
    assert (fp.s[0], fp.fpscr) == (DEFAULT_NAN, DN)
    again(m4)
    fp = run(m4, VADD_S0_S1_S2, s={1: ONE, 2: 0x7F812345}, fpscr=DN)
    assert (fp.s[0], fp.fpscr) == (DEFAULT_NAN, DN | IOC)


def test_division_by_zero_is_a_signed_infinity_and_dzc(m4):
    """FPDiv: a finite non-zero over zero is an infinity of the XOR of the
    signs and raises Division by Zero; zero over zero is Invalid instead."""
    fp = run(m4, VDIV_S0_S1_S2, s={1: ONE, 2: 0})
    assert (fp.s[0], fp.fpscr) == (INF, DZC)
    again(m4)
    fp = run(m4, VDIV_S0_S1_S2, s={1: 0xBF800000, 2: 0})
    assert (fp.s[0], fp.fpscr) == (0xFF800000, DZC)
    again(m4)
    fp = run(m4, VDIV_S0_S1_S2, s={1: 0, 2: 0})
    assert (fp.s[0], fp.fpscr) == (DEFAULT_NAN, IOC)


def test_overflow_rounds_to_infinity_or_the_largest_finite_by_rmode(m4):
    """FPRound: on overflow, RN and the mode rounding away from the sign give
    infinity, the others the largest finite number; Overflow and Inexact are
    raised either way."""
    for mode, result in ((0, INF), (RP, INF), (RM, MAX), (RZ, MAX)):
        again(m4)
        fp = run(m4, VMUL_S0_S1_S2, s={1: MAX, 2: TWO}, fpscr=mode)
        assert (fp.s[0], fp.fpscr) == (result, mode | OFC | IXC), hex(mode)


def test_underflow_is_tininess_before_rounding_and_only_when_inexact(m4):
    """FPRound detects tininess on the unrounded result and raises Underflow
    only when the result is also inexact (FPSCR.UFE is not implemented).

    (1 - 2^-24) * 2^-126 is tiny before rounding and rounds up to 2^-126, the
    smallest normal: UFC here, where a host detecting tininess after rounding
    would raise none. 2^-126 / 2 is tiny and exact: no flag at all."""
    fp = run(m4, VMUL_S0_S1_S2, s={1: 0x3F7FFFFF, 2: 0x00800000})
    assert (fp.s[0], fp.fpscr) == (0x00800000, UFC | IXC)
    again(m4)
    fp = run(m4, VMUL_S0_S1_S2, s={1: 0x00800001, 2: HALF})
    assert (fp.s[0], fp.fpscr) == (0x00400000, UFC | IXC)  # a tie, to even
    again(m4)
    fp = run(m4, VMUL_S0_S1_S2, s={1: 0x00800000, 2: HALF})
    assert (fp.s[0], fp.fpscr) == (0x00400000, 0)


def test_flush_to_zero_reads_denormals_as_zero_and_writes_tiny_as_zero(m4):
    """FPUnpack under FPSCR.FZ: a denormal operand is a zero of its sign and
    raises Input Denormal. FPRound under FZ: a tiny result is a zero of its
    sign and raises Underflow, but not Inexact."""
    fp = run(m4, VADD_S0_S1_S2, s={1: 0x00000001, 2: 0x80000000}, fpscr=FZ)
    assert (fp.s[0], fp.fpscr) == (0, FZ | IDC)
    again(m4)
    fp = run(m4, VMUL_S0_S1_S2, s={1: 0x80800000, 2: HALF}, fpscr=FZ)
    assert (fp.s[0], fp.fpscr) == (0x80000000, FZ | UFC)


def test_rmode_rounds_arithmetic_and_signs_an_exact_zero_sum(m4):
    """FPRound follows FPSCR.RMode; FPAdd gives an exact zero sum of
    opposite-signed operands the sign -0 under RM and +0 otherwise."""
    one_and_a_bit = {1: ONE, 2: 0x33800000}  # 1 + 2^-24, a tie
    for mode, result in ((0, ONE), (RP, 0x3F800001), (RM, ONE), (RZ, ONE)):
        again(m4)
        fp = run(m4, VADD_S0_S1_S2, s=one_and_a_bit, fpscr=mode)
        assert (fp.s[0], fp.fpscr) == (result, mode | IXC), hex(mode)
    for mode, result in ((0, 0), (RM, 0x80000000)):
        again(m4)
        fp = run(m4, VSUB_S0_S1_S2, s={1: ONE, 2: ONE}, fpscr=mode)
        assert (fp.s[0], fp.fpscr) == (result, mode), hex(mode)


def test_the_cumulative_flags_are_only_ever_set(m4):
    """FPProcessException sets a flag and never clears one: an exact sum
    leaves every flag a previous instruction raised."""
    fp = run(m4, VADD_S0_S1_S2, s={1: ONE, 2: TWO},
             fpscr=IOC | DZC | OFC | UFC | IXC | IDC)
    assert (fp.s[0], fp.fpscr) == (THREE, IOC | DZC | OFC | UFC | IXC | IDC)


def test_alternative_half_precision_has_no_infinity_or_nan(m4):
    """FPHalfToSingle under FPSCR.AHP: the top exponent is ordinary, so 0x7C00
    is 2^16 and not infinity. FPSingleToHalf under AHP: an infinity saturates
    to 0x7FFF with its sign, raising Invalid Operation."""
    fp = run(m4, VCVTB_F32_F16_S2_S3, s={3: 0x7C00})
    assert (fp.s[2], fp.fpscr) == (INF, 0)
    again(m4)
    fp = run(m4, VCVTB_F32_F16_S2_S3, s={3: 0x7C00}, fpscr=AHP)
    assert (fp.s[2], fp.fpscr) == (0x47800000, AHP)
    again(m4)
    fp = run(m4, VCVTT_F16_F32_S2_S3, s={2: 0x1234, 3: 0xFF800000}, fpscr=AHP)
    assert (fp.s[2], fp.fpscr) == (0xFFFF1234, AHP | IOC)


def test_vcvt_saturates_and_a_nan_converts_to_zero(m4):
    """FPToFixed: out of range saturates, NaN is zero, both raising Invalid
    Operation; an in-range inexact conversion raises Inexact."""
    for value, result, flags in ((0x4F000000, 0x7FFFFFFF, IOC),   # 2^31
                                 (0xCF000001, 0x80000000, IOC),   # below -2^31
                                 (DEFAULT_NAN, 0, IOC),
                                 (0x3FC00000, 1, IXC)):           # 1.5
        again(m4)
        fp = run(m4, VCVT_S32_F32_S2_S3, s={3: value})
        assert (fp.s[2], fp.fpscr) == (result, flags), hex(value)


# --- held to both oracles ----------------------------------------------------


def load_fp_vectors() -> dict:
    return json.loads(gzip.decompress((M4 / "fp_vectors.json.gz").read_bytes()))


def test_the_fp_vectors_were_made_where_this_test_puts_them():
    vectors = load_fp_vectors()
    assert vectors["layout"] == {
        "code": m4_oracle.CODE, "code_size": m4_oracle.CODE_SIZE,
        "sandbox": m4_oracle.SANDBOX, "sandbox_size": m4_oracle.SANDBOX_SIZE,
    }
    assert vectors["oracles"] == {"icicle-emu": "0.0.11", "unicorn": "2.1.4"}


def test_every_fp_vector_matches_both_oracles(m4, abi):
    """Every case: core registers, flags, all thirty-two singles, FPSCR on
    the bits both oracles keep, and every byte of the sandbox.

    Each runs with CONTROL.FPCA set, as the oracles did -- so ExecuteFPCheck
    loads nothing from FPDSCR -- and with CP10 and CP11 granted.
    """
    vectors = load_fp_vectors()
    sandbox = m4_oracle.sandbox_image()
    fill = [m4_oracle.fp_fill(i) for i in range(32)]
    failures = []
    for case in vectors["cases"]:
        expect = case["expect"]
        singles = list(fill)
        for index, value in case["s"]:
            singles[index] = value
        want_s = list(singles)
        for index, value in expect["s"]:
            want_s[index] = value
        want = bytearray(sandbox)
        for address, data in expect["writes"]:
            offset = address - m4_oracle.SANDBOX
            want[offset:offset + len(data) // 2] = bytes.fromhex(data)

        m4.set_itstate(0)
        m4.write_block(m4_oracle.SANDBOX, sandbox)
        code = bytes.fromhex(case["code"])
        if "at" in case:  # a PC-relative load: the page it reads from (OH-297)
            code = m4_oracle.code_page(code, case["at"])
        m4.write_block(m4_oracle.CODE, code)
        m4.write_word(CPACR, CP10_CP11_FULL)
        m4.set_regs(case["regs"], case["apsr"])
        m4.set_fp(singles, case["fpscr"], abi.CONTROL_FPCA)
        try:
            m4.step()
        except Exception as stop:  # noqa: BLE001 -- reported, not swallowed
            failures.append(f"{case['text']} [{case['code']}]: {stop}")
            continue
        got = m4.get_regs()
        fp = m4.get_fp()
        problems = []
        if list(got.r) != expect["regs"]:
            problems.append("regs " + ", ".join(
                f"r{i}=0x{g:08x} want 0x{w:08x}"
                for i, (g, w) in enumerate(zip(got.r, expect["regs"])) if g != w))
        if got.apsr & 0xF0000000 != expect["apsr"] & 0xF0000000:
            problems.append(f"apsr 0x{got.apsr:08x} want 0x{expect['apsr']:08x}")
        if list(fp.s) != want_s:
            problems.append("s " + ", ".join(
                f"s{i}=0x{g:08x} want 0x{w:08x}"
                for i, (g, w) in enumerate(zip(fp.s, want_s)) if g != w))
        if fp.fpscr & m4_oracle.FP_COMPARED != expect["fpscr"]:
            problems.append(f"fpscr 0x{fp.fpscr:08x} want 0x{expect['fpscr']:08x}")
        if m4.read_block(m4_oracle.SANDBOX, len(sandbox)) != bytes(want):
            problems.append("sandbox differs")
        if problems:
            failures.append(f"{case['text']} [{case['code']}]: " + "; ".join(problems))
    assert not failures, (
        f"{len(failures)} of {len(vectors['cases'])} cases disagree:\n"
        + "\n".join(failures[:40])
    )
