# OpenHardware — Armv6-M's MRS, MSR, DMB, DSB and ISB, and an exception
# taken from the process stack (OH-365).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## Why these five
#
# They are the only 32-bit encodings Armv6-M has besides BL (DDI0419 A6.7),
# and CMSIS's `__get_PRIMASK`, `__set_MSP`, `__DSB` and the rest compile to
# them on every Cortex-M0 and M0+. Until OH-365 the V6M core decoded BL and
# nothing else 32 bits wide, so the first one in an image stopped it.
#
# ## What is checked against what
#
# **rp2040js, where it runs them.** `ORACLE` below is a copy of what
# `tools/gen_armv6m_system.mjs` printed; run it to see them:
#
#     node tools/gen_armv6m_system.mjs
#
# `test_the_recorded_oracle_answers_still_match` reruns it wherever a built
# rp2040js exists and compares, and is the only test here that skips.
#
# **DDI0419 by hand, where rp2040js does not run them or disagrees with the
# architecture.** Each such test says which. They are: xPSR, EPSR and IEPSR
# reads (rp2040js reads the T bit, which B5.2.2 says reads as zero, and does
# not implement IAPSR, EAPSR or IEPSR at all); MSR to xPSR, IPSR and EPSR
# (rp2040js writes IPSR, which B5.2.3 ignores); setting CONTROL.nPRIV
# (rp2040js models unprivileged Thread mode, and this core, which has no such
# model, refuses the write rather than carry on as if it held); and every
# SYSm Armv6-M does not allocate, which rp2040js warns about and runs.

import json
import pathlib
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]

CODE = 0x20001000
HANDLER = 0x20001800
VECTORS = 0x20008000
MSP0 = 0x2000C000
PSP0 = 0x2000E000

SCB_VTOR = 0xE000ED08
SVCALL = 11

#: SYSm, DDI0419 B5.1.1.
APSR, IAPSR, EAPSR, XPSR, IPSR, EPSR, IEPSR = 0, 1, 2, 3, 5, 6, 7
MSP, PSP, PRIMASK, CONTROL = 8, 9, 16, 20
#: Armv7-M's, which Armv6-M does not have.
BASEPRI, BASEPRI_MAX, FAULTMASK = 17, 18, 19

B_SELF = 0xE7FE
BX_LR = 0x4770
CPSID_I = 0xB672
SVC_0 = 0xDF00
PUSH_R2 = 0xB404

DSB_SY = [0xF3BF, 0x8F4F]
DMB_SY = [0xF3BF, 0x8F5F]
ISB_SY = [0xF3BF, 0x8F6F]
DMB_ISH = [0xF3BF, 0x8F5B]


def mrs(rd: int, sysm: int) -> list[int]:
    return [0xF3EF, 0x8000 | rd << 8 | sysm]


def msr(sysm: int, rn: int) -> list[int]:
    return [0xF380 | rn, 0x8800 | sysm]


def mov_from(rd: int, rm: int) -> int:
    """`MOV Rd, Rm`, the narrow form that reaches SP and LR."""
    return 0x4600 | (rd & 8) << 4 | rm << 3 | (rd & 7)


#: The programs `gen_armv6m_system.mjs` runs, halfword for halfword. Each is
#: (program, registers, flags, SVCall handler or None).
CASES = {
    "reads": (
        [CPSID_I] + msr(PSP, 6) + mrs(0, APSR) + mrs(1, IPSR) + mrs(2, PRIMASK)
        + mrs(3, MSP) + mrs(4, CONTROL) + mrs(5, PSP),
        {6: PSP0}, 0xA0000000, None),
    "writes": (
        msr(APSR, 0) + mrs(1, APSR) + msr(PRIMASK, 2) + mrs(3, PRIMASK)
        + msr(PRIMASK, 4) + mrs(5, PRIMASK) + msr(MSP, 6) + [mov_from(7, 13)],
        {0: 0x58000000, 2: 1, 4: 0xFFFFFFFE, 6: MSP0 - 0x100}, 0, None),
    "control": (
        msr(PSP, 0) + msr(CONTROL, 1) + mrs(3, CONTROL) + mrs(4, MSP)
        + mrs(5, PSP) + [PUSH_R2, mov_from(6, 13)] + mrs(7, PSP),
        {0: PSP0, 1: 2, 2: 0x5E5E5E5E}, 0, None),
    "barriers": (
        DSB_SY + DMB_SY + ISB_SY + DMB_ISH,
        {0: 0x0A0A0A0A, 1: 0x1B1B1B1B, 2: 0x2C2C2C2C, 3: 0x3D3D3D3D}, 0x60000000, None),
    "psp_svc": (
        msr(PSP, 0) + msr(CONTROL, 1) + [SVC_0] + mrs(5, CONTROL) + mrs(6, PSP)
        + [mov_from(7, 13)],
        {0: PSP0, 1: 2}, 0,
        [mov_from(8, 14), mov_from(9, 13)] + mrs(10, PSP) + mrs(11, IPSR) + [BX_LR]),
}

#: What rp2040js left in r0-r14 and APSR at each program's final `b .`.
ORACLE = {
    "reads": {
        "regs": [0xA0000000, 0, 1, MSP0, 0, PSP0, PSP0, 0, 0, 0, 0, 0, 0, MSP0, 0],
        "flags": 0xA0000000,
    },
    "writes": {
        "regs": [0x58000000, 0x50000000, 1, 1, 0xFFFFFFFE, 0, MSP0 - 0x100,
                 MSP0 - 0x100, 0, 0, 0, 0, 0, MSP0 - 0x100, 0],
        "flags": 0x50000000,
    },
    "control": {
        "regs": [PSP0, 2, 0x5E5E5E5E, 2, MSP0, PSP0, PSP0 - 4, PSP0 - 4,
                 0, 0, 0, 0, 0, PSP0 - 4, 0],
        "flags": 0,
    },
    "barriers": {
        "regs": [0x0A0A0A0A, 0x1B1B1B1B, 0x2C2C2C2C, 0x3D3D3D3D,
                 0, 0, 0, 0, 0, 0, 0, 0, 0, MSP0, 0],
        "flags": 0x60000000,
    },
    "psp_svc": {
        "regs": [PSP0, 2, 0, 0, 0, 2, PSP0, PSP0, 0xFFFFFFFD, MSP0, PSP0 - 32,
                 SVCALL, 0, PSP0, 0],
        "flags": 0,
    },
}


@pytest.fixture
def abi():
    return pytest.importorskip("core.cortexm0.abi")


@pytest.fixture
def v6m(cpu, abi):
    """The session core, which is Armv6-M unless a test said otherwise.

    PRIMASK, SPSEL and VTOR are what these tests leave behind, and the autouse
    fixture's `clear_registers` resets all three before the next test."""
    cpu.set_profile(abi.PROFILE_V6M)
    return cpu


def place(cpu, address: int, halfwords: list[int]) -> None:
    cpu.write_block(address, b"".join(h.to_bytes(2, "little") for h in halfwords))


def start(cpu, program: list[int], regs: dict[int, int], flags: int = 0,
          handler: list[int] | None = None) -> int:
    """Thread mode on the main stack at MSP0, PC at CODE; where it ends."""
    place(cpu, CODE, program + [B_SELF])
    if handler is not None:
        cpu.write_word(SCB_VTOR, VECTORS)
        place(cpu, HANDLER, handler)
        cpu.write_word(VECTORS + 4 * SVCALL, HANDLER | 1)
    values = [0] * 16
    for register, value in regs.items():
        values[register] = value
    values[13] = MSP0
    values[15] = CODE
    cpu.set_regs(values, flags)
    return CODE + 2 * len(program)


def run(cpu, program: list[int], regs: dict[int, int], flags: int = 0,
        handler: list[int] | None = None) -> list[int]:
    """Run to the final `b .`; r0-r15."""
    end = start(cpu, program, regs, flags, handler)
    for _ in range(64):
        if cpu.get_regs().r[15] == end:
            return cpu.get_regs().as_list()
        cpu.step()
    raise AssertionError(f"never reached 0x{end:08x}: PC 0x{cpu.get_regs().r[15]:08x}")


def snapshot(cpu) -> list[int]:
    return cpu.get_regs().as_list() + [cpu.get_regs().apsr]


# --- held against rp2040js --------------------------------------------------


def test_each_program_ends_where_rp2040js_ends_it(v6m):
    """Every case `gen_armv6m_system.mjs` runs, run here, and r0-r14 and APSR
    compared at the end. Between them they read and write every register
    Armv6-M allocates outside the xPSR group's corners, run each barrier, and
    take an exception from the process stack and return to it through
    0xFFFFFFFD."""
    for case, (program, regs, flags, handler) in CASES.items():
        got = run(v6m, program, regs, flags, handler)
        assert [hex(r) for r in got[:15]] == [hex(r) for r in ORACLE[case]["regs"]], case
        assert hex(v6m.get_regs().apsr) == hex(ORACLE[case]["flags"]), case


def test_an_exception_from_the_process_stack_stacks_there(v6m):
    """The frame of `psp_svc` is on PSP, not MSP: eight words below PSP0,
    with the return address the instruction after the SVC."""
    program, regs, flags, handler = CASES["psp_svc"]
    run(v6m, program, regs, flags, handler)
    frame = [v6m.read_word(PSP0 - 32 + 4 * i) for i in range(8)]
    svc_at = CODE + 2 * program.index(SVC_0)
    assert frame[:2] == [PSP0, 2]
    assert frame[6] == svc_at + 2
    assert v6m.read_word(MSP0 - 4) != svc_at + 2, "the frame landed on MSP too"


def test_the_recorded_oracle_answers_still_match():
    """**Re-derive `ORACLE` from rp2040js and compare**, and the programs with
    it: a case whose program here drifted from the harness's would compare
    two different machines."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH, so rp2040js cannot be asked")
    done = subprocess.run(
        [node, str(REPO / "tools" / "gen_armv6m_system.mjs")],
        capture_output=True, text=True, cwd=REPO,
    )
    if done.returncode == 3:
        pytest.skip(done.stderr.strip())
    assert done.returncode == 0, done.stderr
    fresh = json.loads(done.stdout)
    assert fresh["addresses"] == {"code": CODE, "handler": HANDLER, "vectors": VECTORS,
                                  "msp0": MSP0, "psp0": PSP0}
    for case, expected in ORACLE.items():
        assert fresh[case]["regs"] == expected["regs"], case
        assert fresh[case]["flags"] == expected["flags"], case
    harness = (REPO / "tools" / "gen_armv6m_system.mjs").read_text()
    assert set(ORACLE) == set(CASES) == {
        name for name in CASES if f"  {name}: run(" in harness}


# --- by hand, DDI0419 -------------------------------------------------------


def test_the_xpsr_group_reads_what_b5_2_2_says(v6m):
    """By hand: rp2040js reads the T bit into xPSR, and reads 0 for IAPSR,
    EAPSR and IEPSR. B5.2.2: IPSR where SYSm[0] is set, the flags where
    SYSm[2] is clear, and EPSR always as zero. Read in an SVCall handler so
    IPSR is not zero."""
    handler = (mrs(4, IAPSR) + mrs(5, EAPSR) + mrs(6, XPSR) + mrs(7, EPSR)
               + mrs(8, IEPSR) + mrs(9, IPSR) + mrs(10, APSR) + [BX_LR])
    got = run(v6m, [SVC_0], {}, 0x90000000, handler)
    assert [hex(r) for r in got[4:11]] == [hex(r) for r in (
        0x90000000 | SVCALL, 0x90000000, 0x90000000 | SVCALL, 0, SVCALL, SVCALL,
        0x90000000)]


def test_msr_into_the_xpsr_group_writes_only_the_flags(v6m):
    """By hand: rp2040js writes IPSR from `MSR xPSR`. B5.2.3: the flags where
    SYSm[2] is clear, and IPSR and EPSR ignore the write -- so Thread mode
    stays Thread mode."""
    got = run(v6m, msr(XPSR, 0) + mrs(1, XPSR) + msr(IPSR, 2) + msr(EPSR, 2)
              + mrs(3, XPSR), {0: 0xF800003F, 2: 0x0100000B})
    assert [hex(r) for r in (got[1], got[3])] == [hex(0xF0000000)] * 2


def test_control_has_no_fpca_under_armv6_m(v6m):
    """By hand: Armv6-M's CONTROL is nPRIV and SPSEL (B1.4.4 of DDI0419). An
    FPCA bit written is not read back."""
    got = run(v6m, msr(CONTROL, 0) + mrs(1, CONTROL), {0: 4})
    assert got[1] == 0


def test_what_armv6_m_does_not_have_is_refused(v6m, abi):
    """By hand: rp2040js warns and carries on. Each of these is refused here,
    with nothing changed: BASEPRI, BASEPRI_MAX and FAULTMASK, which are
    Armv7-M's; three SYSm nothing allocates; an MSR mask other than 10, which
    Armv6-M's encoding fixes; the wide NOP and CLREX beside the barriers;
    an op2 other than 000; and setting nPRIV, which this core has no
    unprivileged model to honour."""
    refused = {}
    for sysm in (BASEPRI, BASEPRI_MAX, FAULTMASK, 4, 10, 21):
        refused[f"mrs {sysm}"] = mrs(0, sysm)
        refused[f"msr {sysm}"] = msr(sysm, 0)
    refused["msr APSR mask 01"] = [0xF380, 0x8400]
    refused["msr APSR mask 11"] = [0xF380, 0x8C00]
    refused["nop.w"] = [0xF3AF, 0x8000]
    refused["clrex"] = [0xF3BF, 0x8F2F]
    refused["mrs op2 010"] = [0xF3EF, 0xA000]
    refused["dmb op2 001"] = [0xF3BF, 0x9F5F]
    for name, encoding in refused.items():
        start(v6m, encoding, {0: 0x40})
        before = snapshot(v6m)
        with pytest.raises(abi.Unimplemented):
            v6m.step()
        assert snapshot(v6m) == before, name
    start(v6m, msr(CONTROL, 0), {0: 1})
    before = snapshot(v6m)
    with pytest.raises(abi.Unimplemented):
        v6m.step()
    assert snapshot(v6m) == before, "nPRIV"
    assert run(v6m, mrs(1, CONTROL), {})[1] == 0, "nPRIV was written"
