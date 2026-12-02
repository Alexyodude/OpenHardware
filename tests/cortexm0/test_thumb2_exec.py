# OpenHardware — the Armv7E-M interpreter, held to two oracles (OH-64).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What is being checked against what
#
# `core/cortexm0/thumb2.cc` and the `Profile::V7EM` path through
# `core/cortexm0/exec.cc` were written from the Armv7-M ARM. Nothing in this
# file was written from it. Every expected state below was produced by
# `tools/m4_oracle.py` running the same bytes in **Unicorn 2.1.4** (QEMU's
# TCG, cut down) and **icicle-emu 0.0.11** (a SLEIGH interpreter built from
# Ghidra's processor spec), and a case was kept only where the two agreed.
# They share no code, so a case they agree on is evidence about the
# architecture rather than about either emulator, and OH-50's objection --
# that a single oracle can detect a disagreement and not adjudicate it -- does
# not apply.
#
# Two fixtures, two kinds of evidence:
#
# - `m4/vectors.json.gz` is one instruction, or one `IT` block, per case, from
#   random registers and flags, with every byte the case stored into the
#   sandbox. It reaches corners no compiler emits.
# - `m4/traces.json.gz` is three whole images, the probe, the hard-float probe
#   and the nRF52840 blink, compared state by state. It reaches what compilers
#   DO emit, in the order they emit it, which is where an interpreter that
#   passes every isolated case still loses a flag between two instructions.
#
# ## The oracles' own disagreement, and the case that stands in for it
#
# icicle 0.0.11 leaves C alone on a flag-setting logical operation with a
# modified immediate whose rotation is not zero (imm12[11:10] != 0). The ARM
# says C is bit 31 of the expanded constant (ThumbExpandImm_C), and Unicorn
# does that. The generator therefore drops those cases unless C already equals
# bit 31, where both answers coincide -- which means the vectors cannot catch
# the bug, and `test_a_rotated_immediate_sets_carry_from_its_top_bit` is the
# hand-written case that does, with the architecture's answer.

import gzip
import json
import pathlib

import pytest

from tools import m4_oracle

HERE = pathlib.Path(__file__).resolve().parent
M4 = HERE / "m4"

#: The flag bits a trace or vector carries. Q and GE are not modelled -- the
#: generator drops any case that sets them -- and the rest of xPSR is not APSR.
FLAGS = 0xF0000000


def load(name: str) -> dict:
    return json.loads(gzip.decompress((M4 / name).read_bytes()))


@pytest.fixture
def abi():
    return pytest.importorskip("core.cortexm0.abi")


@pytest.fixture
def m4(cpu, abi):
    """The session core, switched to Armv7E-M and back afterwards.

    Back, because the core is shared by every test in the session and the
    Armv6-M corpus would otherwise run on a decoder that accepts 32-bit
    encodings it is supposed to refuse.
    """
    cpu.set_profile(abi.PROFILE_V7EM)
    yield cpu
    cpu.set_profile(abi.PROFILE_V6M)


def place(cpu, address: int, data: bytes) -> None:
    cpu.write_block(address, data)


# --- the vectors ------------------------------------------------------------


def test_the_vectors_were_made_where_this_test_puts_them():
    """The layout is the generator's, recorded in the fixture; if
    `m4_oracle` moved the code or the sandbox and the fixture was not
    regenerated, every case would be run somewhere it was not made."""
    vectors = load("vectors.json.gz")
    assert vectors["layout"] == {
        "code": m4_oracle.CODE, "code_size": m4_oracle.CODE_SIZE,
        "sandbox": m4_oracle.SANDBOX, "sandbox_size": m4_oracle.SANDBOX_SIZE,
    }
    assert vectors["oracles"] == {"icicle-emu": "0.0.11", "unicorn": "2.1.4"}


def check_case(cpu, case: dict, sandbox: bytes, psr: int) -> str | None:
    """Run one fixture case from where it was placed; what differs, or None.

    The sandbox is compared whole rather than at the addresses the oracles
    wrote, so a store the interpreter makes and the oracles did not -- to the
    wrong address, or one byte too wide -- fails here as well as a store it
    forgot.
    """
    expect = case["expect"]
    want = bytearray(sandbox)
    for address, data in expect["writes"]:
        offset = address - m4_oracle.SANDBOX
        want[offset:offset + len(data) // 2] = bytes.fromhex(data)
    cpu.set_itstate(0)
    place(cpu, m4_oracle.SANDBOX, sandbox)
    cpu.set_regs(case["regs"], case["apsr"])
    try:
        for _ in range(case["steps"]):
            cpu.step()
    except Exception as stop:  # noqa: BLE001 -- reported, not swallowed
        return f"{case['text']} [{case['code']}]: {stop}"
    got = cpu.get_regs()
    problems = []
    regs = list(got.r)
    if regs != expect["regs"]:
        problems.append("regs " + ", ".join(
            f"r{i}=0x{g:08x} want 0x{w:08x}"
            for i, (g, w) in enumerate(zip(regs, expect["regs"])) if g != w))
    if got.apsr & psr != expect["apsr"] & psr:
        problems.append(f"apsr 0x{got.apsr & psr:08x} "
                        f"want 0x{expect['apsr'] & psr:08x}")
    if cpu.itstate() != 0:
        problems.append(f"itstate 0x{cpu.itstate():02x} after the block")
    if cpu.read_block(m4_oracle.SANDBOX, len(sandbox)) != bytes(want):
        problems.append("sandbox differs")
    if problems:
        return f"{case['text']} [{case['code']}]: " + "; ".join(problems)
    return None


def test_every_vector_matches_both_oracles(m4):
    """Every case: registers, flags, and every byte of the sandbox.

    Failures are collected and reported together because a decode bug
    usually breaks a family at once, and the family is the useful thing to see.
    """
    vectors = load("vectors.json.gz")
    sandbox = m4_oracle.sandbox_image()
    failures = []
    for case in vectors["cases"]:
        place(m4, m4_oracle.CODE, bytes.fromhex(case["code"]))
        failure = check_case(m4, case, sandbox, FLAGS)
        if failure:
            failures.append(failure)
    assert not failures, (
        f"{len(failures)} of {len(vectors['cases'])} cases disagree:\n"
        + "\n".join(failures[:40])
    )


# --- the groups OH-64 refused (OH-272) --------------------------------------


def test_the_groups_were_made_where_this_test_puts_them():
    """As for the vectors, and the groups compare Q and GE besides NZCV, so
    the mask is the generator's too."""
    groups = load("groups.json.gz")
    assert groups["layout"] == load("vectors.json.gz")["layout"]
    assert groups["oracles"] == {"icicle-emu": "0.0.11", "unicorn": "2.1.4"}
    assert groups["psr"] == m4_oracle.GROUP_PSR
    assert set(groups["groups"]) == set(m4_oracle.GROUPS)


def test_every_group_case_matches_both_oracles(m4):
    """Each group's cases, each run from its own address on a code page that
    holds `m4_oracle.code_byte` around it, so a literal load from the wrong
    word, or from `PC` where the ARM says `Align(PC, 4)`, reads a different
    value than the oracles did."""
    groups = load("groups.json.gz")
    sandbox = m4_oracle.sandbox_image()
    failures = []
    total = 0
    for name, group in groups["groups"].items():
        assert group["cases"], f"{name}: the oracles agreed on nothing"
        for case in group["cases"]:
            total += 1
            place(m4, m4_oracle.CODE,
                  m4_oracle.code_page(bytes.fromhex(case["code"]), case["at"]))
            failure = check_case(m4, case, sandbox, groups["psr"])
            if failure:
                failures.append(f"{name}: {failure}")
    assert not failures, (
        f"{len(failures)} of {total} group cases disagree:\n"
        + "\n".join(failures[:40])
    )


# --- whole images -----------------------------------------------------------


def run_trace(cpu, image: dict) -> list[str]:
    cpu.clear_regions()
    for base, size in image["regions"]:
        cpu.add_region(base, size)
    # Repository-relative, because the blink lives beside the board test
    # that cites it (`tools/m4_oracle.py`'s `BLINK` says why) and not here.
    cpu.write_block(image["load"], (HERE.parents[1] / image["image"]).read_bytes())
    cpu.set_itstate(0)
    cpu.set_regs([0] * 13 + [image["sp"], 0, image["entry"]], 0)
    if image.get("fp"):
        # The core is the session's; its SCS is reset per test, its S
        # registers are not. Both oracles start from zero.
        cpu.set_fp([0] * 32, 0)
    for index, row in enumerate(image["trace"]):
        try:
            cpu.step()
        except Exception as stop:  # noqa: BLE001 -- reported, not swallowed
            return [f"step {index + 1}: {stop}"]
        got = cpu.get_regs()
        state = list(got.r) + [got.apsr & FLAGS]
        if image.get("fp"):
            fp = cpu.get_fp()
            state += list(fp.s) + [fp.fpscr & m4_oracle.FP_COMPARED]
        if state != row:
            return [f"step {index + 1}: " + ", ".join(
                f"{trace_name(i)}=0x{g:08x} want 0x{w:08x}"
                for i, (g, w) in enumerate(zip(state, row)) if g != w)]
    return []


def trace_name(index: int) -> str:
    """r0-r15, the flags, then -- in an FP trace -- s0-s31 and FPSCR."""
    if index < 16:
        return f"r{index}"
    if index == 16:
        return "apsr"
    return "fpscr" if index == 49 else f"s{index - 17}"


def test_the_probe_runs_in_lockstep_with_both_oracles(m4):
    """The probe was compiled to use the Thumb-2 a Cortex-M4 build emits --
    `ldrd`, `ubfx`, `mla`, `IT` blocks, wide `push` -- and is traced from
    `_start` until it parks."""
    image = load("traces.json.gz")["images"]["probe"]
    assert image["entry"] == m4_oracle.PROBE_ENTRY
    assert run_trace(m4, image) == []


def test_the_nrf52840_blink_runs_in_lockstep_with_both_oracles(m4):
    """The same blink the board test watches toggle LEDs, traced from its
    reset vector for as many steps as the fixture holds."""
    image = load("traces.json.gz")["images"]["blink"]
    assert run_trace(m4, image) == []


#: Where `fprobe.c`'s `_start` opens CP10 and CP11.
CPACR = 0xE000ED88


def test_the_hard_float_probe_runs_in_lockstep_with_both_oracles(m4):
    """`m4/fprobe.c`, built for the hard-float ABI: arguments in S registers,
    `vldr` from literal pools, `vfma`, `vsqrt`, `vcmp` into an IT block,
    conversions both ways and binary16. Its first instructions open CPACR, so
    the core starts it with the FPU shut, as a reset part does, and every S
    register and FPSCR is compared after every step."""
    image = load("traces.json.gz")["images"]["fprobe"]
    assert image["fp"] and len(image["trace"][0]) == 50
    assert m4.read_word(CPACR) == 0, "the image is what opens the gate"
    assert run_trace(m4, image) == []


# --- what the vectors cannot show -------------------------------------------


def run_one(cpu, halfwords: list[int], regs: list[int] | None = None,
            apsr: int = 0) -> None:
    data = b"".join(h.to_bytes(2, "little") for h in halfwords)
    cpu.set_itstate(0)
    place(cpu, m4_oracle.CODE, data + b"\x00" * 8)
    start = list(regs or [0] * 16)
    start[13] = start[13] or m4_oracle.SANDBOX + 0x4000
    start[15] = m4_oracle.CODE
    cpu.set_regs(start, apsr)


def test_a_rotated_immediate_sets_carry_from_its_top_bit(m4):
    """`movs.w r0, #0x80000000` -- imm12 0x400, 0x80 rotated right by 8 --
    with C clear must leave C set: ThumbExpandImm_C's carry out is bit 31 of
    the constant whenever the rotation is not zero.

    icicle 0.0.11 leaves C clear here, which is why the vectors cannot hold
    this case; see the module docstring.
    """
    run_one(m4, [0xF05F, 0x4000])
    m4.step()
    got = m4.get_regs()
    assert got.r[0] == 0x80000000
    assert got.apsr & FLAGS == 0xA0000000  # N and C, not Z, not V

    # And a constant with no rotation leaves C exactly as it was, both ways.
    for carry in (0, 0x20000000):
        run_one(m4, [0xF05F, 0x0001], apsr=carry)  # movs.w r0, #1
        m4.step()
        assert m4.get_regs().apsr & FLAGS == carry


def run_literal(cpu, halfwords: list[int], at: int) -> None:
    """`halfwords` at `at` on a code page of `m4_oracle.code_byte`, as the
    group vectors place them, from zeroed registers."""
    code = b"".join(h.to_bytes(2, "little") for h in halfwords)
    cpu.set_itstate(0)
    place(cpu, m4_oracle.CODE, m4_oracle.code_page(code, at))
    cpu.set_regs([0] * 15 + [at], 0)


def literal_word(address: int) -> int:
    return int.from_bytes(bytes(m4_oracle.code_byte(address + i)
                                for i in range(4)), "little")


def test_ldrd_literal_puts_the_first_word_in_rt(m4):
    """`ldrd r4, r11, [pc, #276]` from 0x200010EC: Rt takes the word at
    `Align(PC, 4) + 276` and Rt2 the one after it.

    icicle 0.0.11 swaps them on every LDRD (literal) -- the first case it was
    seen on is this one, recorded in `groups.json.gz`'s `parted` -- so the
    vectors hold none, and this is the architecture's answer, which Unicorn
    gives.
    """
    at = 0x200010EC
    run_literal(m4, [0xE9DF, 0x4B45], at)    # U set, imm8 0x45 -> #276
    m4.step()
    got = m4.get_regs()
    base = ((at + 4) & ~3) + 276
    assert (got.r[4], got.r[11]) == (literal_word(base), literal_word(base + 4))
    assert got.r[15] == at + 4


def test_a_signed_literal_load_sign_extends_what_it_read(m4):
    """`ldrsb.w` and `ldrsh.w` from a literal: the byte or halfword read,
    sign-extended. icicle 0.0.11 dereferences the loaded value as an address
    instead and faults, so the vectors hold none of these either."""
    at = 0x20001402                           # two past a word: Align matters
    base = (at + 4) & ~3
    for first, width in ((0xF99F, 8), (0xF9BF, 16)):
        for offset in range(4, 68, 2):     # past the instruction itself
            run_literal(m4, [first, offset], at)   # rt = r0, U set
            m4.step()
            raw = literal_word(base + offset) & ((1 << width) - 1)
            want = raw - (1 << width) if raw >> (width - 1) else raw
            assert m4.get_regs().r[0] == want & 0xFFFFFFFF, (hex(first), offset)


def test_the_literal_hints_do_nothing(m4):
    """PLI (literal) and the signed halfword form with Rt = PC are hints the
    ARM says to treat as NOPs, unmapped address or not. icicle 0.0.11 faults
    on every one; the unsigned two, PLD and its halfword neighbour, are in the
    vectors where the address is mapped."""
    hints = {"pli": 0xF91F, "ldrsh pc": 0xF93F, "pld": 0xF81F, "ldrh pc": 0xF83F}
    at = 0x20001100
    for name, first in hints.items():
        for up in (0, 0x80):
            run_literal(m4, [first | up, 0xF000 | 0xFFF], at)  # off the page
            before = m4.get_regs().as_list()
            m4.step()
            after = m4.get_regs().as_list()
            assert after[:15] == before[:15], name
            assert after[15] == at + 4, name


def test_what_the_interpreter_refuses_it_refuses_untouched(m4, abi):
    """Each of these is either outside what the oracles checked or
    UNPREDICTABLE, and the contract is `step`'s: refused, nothing moved.

    There is no store to a literal, and ADR into SP is UNPREDICTABLE. Of the
    system group: Armv7-M has no wide CPS, the special registers but xPSR and
    PRIMASK are not modelled, and an MSR mask is fixed by what it writes.
    """
    refused = {
        "str.w r0, [pc, #4] (no store to a literal)": [0xF8CF, 0x0004],
        "strd r0, r1, [pc, #4] (nor a pair)": [0xE9CF, 0x0101],
        "adr.w sp, #4": [0xF20F, 0x0D04],
        "cpsid.w i (no wide CPS in Armv7-M)": [0xF3AF, 0x8620],
        "mrs r0, msp": [0xF3EF, 0x8008],
        "mrs r0, basepri": [0xF3EF, 0x8011],
        "msr control, r0": [0xF380, 0x8814],
        "mrs r0, SYSm 4 (unallocated)": [0xF3EF, 0x8004],
        "mrs sp, apsr": [0xF3EF, 0x8D00],
        "msr apsr, r0 with an empty mask": [0xF380, 0x8000],
        "msr ipsr_g, r0 (only _nzcvq without APSR)": [0xF380, 0x8405],
        "msr apsr_nzcvq, pc": [0xF38F, 0x8800],
        "clrex with option 0": [0xF3BF, 0x8F20],
        "misc control op 0 (undefined)": [0xF3BF, 0x8F0F],
        "udf.w #0": [0xF7F0, 0xA000],
        "tbb [sp, r1] (UNPREDICTABLE)": [0xE8DD, 0xF001],
        "tbb not last in an IT": [0xBF04, 0xE8D0, 0xF001, 0x2000],
        "ldrexd r1, r2, [r0] (not in Armv7-M)": [0xE8D0, 0x127F],
        "strex r0, r0, [r1] (Rd = Rt)": [0xE841, 0x0000],
        "blx (wide, to Arm state)": [0xF000, 0xE800],
        "udf #0 (narrow, permanently undefined)": [0xDE00],
        "an IT inside an IT": [0xBF08, 0xBF08],
        "a narrow b<c> inside an IT": [0xBF08, 0xD000],
        "cbz inside an IT": [0xBF08, 0xB100],
        "b.w not last in an IT": [0xBF04, 0xF000, 0xB800, 0x2000],
    }
    for name, halfwords in refused.items():
        run_one(m4, halfwords, apsr=0x40000000)  # Z set: every eq holds
        # An IT is a step of its own; only what follows it is under test.
        if halfwords[0] & 0xFF00 == 0xBF00 and halfwords[0] & 0xF:
            m4.step()
        before = list(m4.get_regs().as_list()) + [m4.get_regs().apsr,
                                                  m4.itstate()]
        with pytest.raises(abi.Unimplemented):
            m4.step()
        after = list(m4.get_regs().as_list()) + [m4.get_regs().apsr,
                                                 m4.itstate()]
        assert after == before, f"{name}: refused, but the processor moved"


#: The System Control Space words the deferral test needs, at the addresses
#: every Cortex-M has them; `test_exceptions.py` spells them the same way.
SCB_ICSR = 0xE000ED04
SCB_VTOR = 0xE000ED08
ICSR_PENDSTSET = 1 << 26


def test_an_it_block_holds_off_an_exception_until_it_ends(m4):
    """An exception pending in the middle of an IT block is taken after it.

    The architecture would take it at once and stack ITSTATE in the frame's
    xPSR. This core's frame is Armv6-M's, whose xPSR has no IT bits, so taking
    it would lose the rest of the block on return; deferring keeps the block
    whole, and is what the core does. The test pends SysTick through ICSR
    between the IT and its first instruction and watches both instructions run
    before the handler is entered.
    """
    vectors, handler = m4_oracle.SANDBOX, m4_oracle.SANDBOX + 0x400
    m4.write_word(SCB_VTOR, vectors)
    m4.write_word(vectors + 4 * 15, handler | 1)
    m4.write_halfword(handler, 0xE7FE)  # b .
    # ite eq; movs r0, #1; movs r0, #2  with Z set: r0 = 1, flags untouched.
    run_one(m4, [0xBF0C, 0x2001, 0x2002, 0xE7FE], apsr=0x40000000)
    m4.step()
    assert m4.itstate() != 0
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    assert m4.get_regs().r[15] == m4_oracle.CODE + 4, "taken inside the block"
    m4.step()
    got = m4.get_regs()
    assert got.r[0] == 1
    assert got.apsr & FLAGS == 0x40000000  # movs inside an IT sets no flags
    assert m4.itstate() == 0
    assert got.r[15] == m4_oracle.CODE + 6
    m4.step()
    assert m4.get_regs().r[15] == handler, "and not taken after it either"


def test_an_exclusive_the_architecture_leaves_open_is_refused_untouched(m4, abi):
    """The exclusives the `exclusive` group does not draw, because the
    architecture does not fix their outcome: a `STREX` to an address other
    than the one marked (IMPLEMENTATION DEFINED, A3.4.5), or at another size
    (UNPREDICTABLE), and an unaligned exclusive, which takes the UsageFault
    this core does not model. Both oracles fail the first; they part on the
    second."""
    sandbox = m4_oracle.SANDBOX
    regs = [0] * 16
    regs[0], regs[2], regs[3] = sandbox, sandbox + 4, sandbox + 1
    cases = {
        "strex elsewhere than marked": ([0xE850, 0x1F00, 0xE842, 0x5400], 1),
        "strexb after a word ldrex": ([0xE850, 0x1F00, 0xE8C0, 0x5F44], 1),
        "ldrex r1, [r3], unaligned": ([0xE853, 0x1F00], 0),
        "ldrexh r1, [r3], unaligned": ([0xE8D3, 0x1F5F], 0),
    }
    for name, (halfwords, before_it) in cases.items():
        run_one(m4, halfwords + [0xF3BF, 0x8F2F], regs)
        if before_it:
            m4.step()
        before = m4.get_regs().as_list()
        memory = m4.read_block(sandbox, 16)
        with pytest.raises(abi.Unimplemented):
            m4.step()
        assert m4.get_regs().as_list() == before, name
        assert m4.read_block(sandbox, 16) == memory, name


def test_an_exception_between_ldrex_and_strex_makes_the_strex_fail(m4):
    """Exception entry and return clear the local monitor, so a `STREX`
    resumed after a handler ran fails and writes nothing -- which is what
    lets a read-modify-write loop retry rather than store over a value the
    handler changed. SysTick is pended between the two; the handler is
    `bx lr`."""
    vectors, handler = m4_oracle.SANDBOX, m4_oracle.SANDBOX + 0x400
    target = m4_oracle.SANDBOX + 0x800
    m4.write_word(SCB_VTOR, vectors)
    m4.write_word(vectors + 4 * 15, handler | 1)
    m4.write_halfword(handler, 0x4770)          # bx lr
    m4.write_word(target, 0x11111111)
    regs = [0] * 16
    regs[0], regs[3] = target, 0x22222222
    # ldrex r1, [r0]; strex r2, r3, [r0]; b .
    run_one(m4, [0xE850, 0x1F00, 0xE840, 0x3200, 0xE7FE], regs)
    m4.step()
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    visited = False
    for _ in range(4):
        visited |= m4.get_regs().r[15] == handler
        if m4.get_regs().r[15] == m4_oracle.CODE + 8:
            break
        m4.step()
    assert visited, "the handler never ran"
    got = m4.get_regs()
    assert got.r[15] == m4_oracle.CODE + 8
    assert got.r[2] == 1, "the strex succeeded across an exception"
    assert m4.read_block(target, 4) == (0x11111111).to_bytes(4, "little")


def test_mrs_reads_q_and_ge_and_msr_writes_only_its_mask(m4):
    """Under Armv7E-M APSR carries Q and GE[3:0] as well as NZCV. Icicle reads
    neither through `MRS` and keeps neither across `MSR APSR_g`, so the
    `system` group holds only cases where they happened to be clear; these
    are the architecture's answers (B5.2.2, B5.2.3), which Unicorn gives too.
    The three `MSR` rows are the first case `parted` records for each mask."""
    regs = [0] * 16
    regs[1], regs[7], regs[10] = 0x41B75C1D, 0x89A4039C, 0x5A4CDC8C
    run_one(m4, [0xF3EF, 0x8000, 0xF3EF, 0x8206], regs, apsr=0x58050000)
    m4.step()
    m4.step()
    got = m4.get_regs()
    assert got.r[0] == 0x58050000, "mrs r0, apsr"
    assert got.r[2] == 0, "mrs r2, epsr: EPSR reads as zero"
    for halfwords, apsr, want in (
        ([0xF387, 0x8400], 0x480E0000, 0x48040000),   # msr apsr_g, r7
        ([0xF38A, 0x8800], 0xA00F0000, 0x580F0000),   # msr apsr_nzcvq, r10
        ([0xF381, 0x8C00], 0x30000000, 0x40070000),   # msr apsr_nzcvqg, r1
    ):
        run_one(m4, halfwords, regs, apsr=apsr)
        m4.step()
        assert m4.get_regs().apsr == want, f"{halfwords[0]:#x}: {m4.get_regs().apsr:#x}"


def test_mrs_reads_ipsr_in_a_handler(m4):
    """IPSR is the exception number in Handler mode, which neither oracle's
    single step can reach and icicle cannot read at all. A SysTick handler
    reading IPSR and xPSR sees 15 in both, with the flags beside it in xPSR."""
    vectors, handler = m4_oracle.SANDBOX, m4_oracle.SANDBOX + 0x400
    m4.write_word(SCB_VTOR, vectors)
    m4.write_word(vectors + 4 * 15, handler | 1)
    # mrs r0, ipsr; mrs r1, xpsr; mrs r2, apsr; b .
    for index, half in enumerate([0xF3EF, 0x8005, 0xF3EF, 0x8103,
                                  0xF3EF, 0x8200, 0xE7FE]):
        m4.write_halfword(handler + 2 * index, half)
    run_one(m4, [0xBF00, 0xE7FE], apsr=0x80000000)      # nop; b .
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    for _ in range(5):
        m4.step()
    got = m4.get_regs()
    assert got.r[15] == handler + 12, "the handler did not run to its b ."
    assert got.r[0] == 15
    assert got.r[1] == 0x80000000 | 15
    assert got.r[2] == 0x80000000


def test_msr_primask_holds_off_an_exception_and_mrs_reads_it(m4):
    """`MSR PRIMASK` is CMSIS's `__set_PRIMASK`, the restore half of every
    nested critical section; it masks exactly as `CPSID i` does."""
    vectors, handler = m4_oracle.SANDBOX, m4_oracle.SANDBOX + 0x400
    m4.write_word(SCB_VTOR, vectors)
    m4.write_word(vectors + 4 * 15, handler | 1)
    m4.write_halfword(handler, 0xE7FE)                  # b .
    regs = [0] * 16
    regs[0] = 1
    # msr primask, r0; mrs r1, primask; nop; nop; msr primask, r2; nop
    run_one(m4, [0xF380, 0x8810, 0xF3EF, 0x8110, 0xBF00, 0xBF00,
                 0xF382, 0x8810, 0xBF00], regs)
    m4.step()
    m4.step()
    assert m4.get_regs().r[1] == 1
    m4.write_word(SCB_ICSR, ICSR_PENDSTSET)
    m4.step()
    m4.step()
    assert m4.get_regs().r[15] == m4_oracle.CODE + 12, "taken under PRIMASK"
    m4.step()                                           # msr primask, r2 (0)
    m4.step()
    assert m4.get_regs().r[15] == handler, "not taken once PRIMASK cleared"


def test_every_wide_hint_retires_as_a_nop(m4):
    """`YIELD.W`, `WFE.W`, `WFI.W`, `SEV.W`, `DBG` and an unallocated hint do
    what the narrow hints do in `exec.cc`, for the reason given there: PC
    moves on and nothing else does. Icicle faults on every one of them and
    Unicorn on two, so no vector can."""
    regs = list(range(16))
    for low in (0x01, 0x02, 0x03, 0x04, 0xF0, 0x05, 0x7F):
        run_one(m4, [0xF3AF, 0x8000 | low], regs, apsr=0x58050000)
        before = m4.get_regs().as_list()
        m4.step()
        after = m4.get_regs().as_list()
        assert after[15] == before[15] + 4, hex(low)
        assert after[:15] == before[:15] and m4.get_regs().apsr == 0x58050000, hex(low)


def test_reset_goes_back_to_armv6m_and_armv6m_still_refuses_thumb2(cpu, abi):
    """A board that never asks for Armv7E-M must not get it: the profile is a
    property of the chip, and every Armv6-M board in this repository relies on
    a wide data-processing encoding being refused rather than run."""
    cpu.set_profile(abi.PROFILE_V7EM)
    cpu.set_itstate(0x08)
    cpu.reset()
    assert cpu.profile() == abi.PROFILE_V6M
    assert cpu.itstate() == 0
    # Reset is power-on and takes the memory map with it; put back the SRAM
    # the conftest fixture gave this test.
    cpu.add_region(0x20000000, 264 * 1024)

    cpu.set_profile(abi.PROFILE_V7EM)
    cpu.set_itstate(0x08)
    cpu.set_profile(abi.PROFILE_V6M)
    assert cpu.itstate() == 0, "switching profile must not carry an IT block"

    run_one(cpu, [0xEB01, 0x0002])  # add.w r0, r1, r2
    with pytest.raises(abi.Unimplemented):
        cpu.step()
    assert cpu.get_regs().r[15] == m4_oracle.CODE
    run_one(cpu, [0xBF00], apsr=0xF80F0000)
    assert cpu.get_regs().apsr == 0xF0000000, "Armv6-M has no Q and no GE"

    cpu.set_profile(abi.PROFILE_V7EM)
    run_one(cpu, [0xEB01, 0x0002], [0, 5, 7] + [0] * 13)
    cpu.step()
    assert cpu.get_regs().r[0] == 12
    assert cpu.get_regs().r[15] == m4_oracle.CODE + 4
    cpu.set_profile(abi.PROFILE_V6M)
