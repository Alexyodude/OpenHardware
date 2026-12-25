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
import hashlib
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


def test_the_generator_still_draws_the_committed_vectors(monkeypatch):
    """`generate` draws whatever the decoder names, from one random stream, so
    a decoder that learns a name shifts every later case and the fixture stops
    coming out of its own tool: OH-285 did that with 63 names, and nobody knew
    until a regeneration (OH-552). Neither oracle is needed to see it. A
    stand-in for both knows the next committed case and nothing else, and one
    extra draw leaves it waiting for a case that never comes. The digest holds
    the draws after the last case, which no case can.

    A failure means the decoder or the generator changed. Put the new form in
    `UNVECTORED` if a group draws it, or regenerate the fixture on purpose, and
    take the new digest from the failure.
    """
    cases = load("vectors.json.gz")["cases"]
    reached = 0
    draws = hashlib.sha256()

    class Unicorn:
        def run(self, code, regs, apsr, steps, sandbox, *, to_end):
            nonlocal reached
            draws.update(repr((code.hex(), regs, apsr, steps)).encode())
            self.answer = None
            if reached < len(cases):
                case = cases[reached]
                if (case["code"], case["regs"], case["apsr"], case["steps"]) == (
                        code.hex(), regs, apsr, steps):
                    reached += 1
                    # What it stored stands in for the sandbox: `writes`, below,
                    # hands it back rather than search 32 KB for it each time.
                    self.answer = {**case["expect"], "unmodelled": 0,
                                   "sandbox": case["expect"]["writes"]}
            return self.answer

    unicorn = Unicorn()

    class Icicle:
        def run(self, code, regs, apsr, steps, sandbox):
            return unicorn.answer

    monkeypatch.setattr(m4_oracle, "UnicornM4", lambda: unicorn)
    monkeypatch.setattr(m4_oracle, "IcicleM4", Icicle)
    monkeypatch.setattr(m4_oracle, "writes", lambda before, after: after)
    kept, _ = m4_oracle.generate()
    assert reached == len(cases), (
        f"the draws part from the fixture after {reached} of {len(cases)} cases")
    assert kept == cases
    assert draws.hexdigest() == (
        "d711b2a62ea9d8c7f53a1712bb5c9101ce5de4df3f18bc2a1d0cfb36cbdc5da1")


def test_the_generator_leaves_the_dsp_and_wide_literal_forms_to_their_groups():
    """The replay above sees only the forms its seed happens to reach. The
    decoder names these for `generate` as well, whose random state holds
    neither Q and GE nor the bytes of the code page they read."""
    drawable = [form for form, (hw1, hw2, _) in m4_oracle.DSP_FORMS.items()
                if m4_oracle._named(hw1 | 1, hw2 | 0x0203)]
    assert not drawable
    for hw1 in (0xF85F, 0xF8DF):
        text, _ = m4_oracle.decode(hw1, m4_oracle.CODE, 0xF004,
                                   m4_oracle.Profile.V7EM)
        assert text.startswith("ldr.w\tpc, [pc"), text
        assert m4_oracle._named(hw1, 0xF004) is None, text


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


def test_clz_and_rbit_give_the_count_and_the_mirror(m4):
    """No vector, group or trace holds an `RBIT`, and the one `CLZ` in a trace
    never counts a zero word, which is the case that gives 32 (OH-567)."""
    for halfwords, value, want in (
            ([0xFAB1, 0xF081], 0, 32), ([0xFAB1, 0xF081], 0x00010000, 15),
            ([0xFAB1, 0xF081], 0x80000000, 0),
            ([0xFA91, 0xF0A1], 1, 0x80000000),
            ([0xFA91, 0xF0A1], 0x12345678, 0x1E6A2C48)):
        # r0 starts as none of the answers, so a write that never happens shows.
        run_one(m4, halfwords, [0xDEADBEEF, value] + [0] * 14)
        m4.step()
        assert m4.get_regs().r[0] == want, (halfwords, hex(value))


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
    system group: Armv7-M has no wide CPS, a SYSm no register is allocated to
    moves nothing either way, and an MSR mask is fixed by what it writes. The
    special registers themselves run since OH-288, and
    `test_special_registers.py` holds them.
    Of the DSP extension: SP or PC as any operand, the holes in its tables,
    and a long multiply into one register twice.
    """
    refused = {
        "str.w r0, [pc, #4] (no store to a literal)": [0xF8CF, 0x0004],
        "strd r0, r1, [pc, #4] (nor a pair)": [0xE9CF, 0x0101],
        "adr.w sp, #4": [0xF20F, 0x0D04],
        "cpsid.w i (no wide CPS in Armv7-M)": [0xF3AF, 0x8620],
        "mrs r0, SYSm 4 (unallocated)": [0xF3EF, 0x8004],
        "msr SYSm 4, r0 (unallocated)": [0xF380, 0x8804],
        "mrs sp, apsr": [0xF3EF, 0x8D00],
        "msr apsr, r0 with an empty mask": [0xF380, 0x8000],
        "msr ipsr_g, r0 (only _nzcvq without APSR)": [0xF380, 0x8405],
        "msr apsr_nzcvq, pc": [0xF38F, 0x8800],
        "clrex with option 0": [0xF3BF, 0x8F20],
        "misc control op 0 (undefined)": [0xF3BF, 0x8F0F],
        "udf.w #0": [0xF7F0, 0xA000],
        "a parallel op 3 (unallocated)": [0xFAB1, 0xF002],
        "a parallel prefix 3 (unallocated)": [0xFA91, 0xF032],
        "sadd16 r0, sp, r2": [0xFA9D, 0xF002],
        "qadd r0, r1, pc": [0xFA8F, 0xF081],
        "smmls with no accumulator (Ra = PC)": [0xFB61, 0xF002],
        "smlad with hw2[5] set": [0xFB21, 0x3022],
        "smlabb with hw2[7:6] set": [0xFB11, 0x30C2],
        "smlabb r0, r1, r2, sp": [0xFB11, 0xD002],
        "smlalbb r0, r0, r1, r2 (RdLo = RdHi)": [0xFBC1, 0x0082],
        "pkhbt with S set": [0xEAD1, 0x0002],
        "ssat sp, #8, r1": [0xF301, 0x0D07],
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
        refuses_untouched(m4, abi, name, halfwords)


def refuses_untouched(cpu, abi, name: str, halfwords: list[int]) -> None:
    run_one(cpu, halfwords, apsr=0x40000000)  # Z set: every eq holds
    # An IT is a step of its own; only what follows it is under test.
    if halfwords[0] & 0xFF00 == 0xBF00 and halfwords[0] & 0xF:
        cpu.step()
    before = list(cpu.get_regs().as_list()) + [cpu.get_regs().apsr,
                                               cpu.itstate()]
    with pytest.raises(abi.Unimplemented):
        cpu.step()
    after = list(cpu.get_regs().as_list()) + [cpu.get_regs().apsr,
                                              cpu.itstate()]
    assert after == before, f"{name}: refused, but the processor moved"


#: The special registers `m4_oracle.UNVECTORED` lists, by SYSm.
SPECIAL_SYSM = {"msp": 8, "psp": 9, "basepri": 17, "basepri_max": 18,
                "faultmask": 19, "control": 20}

#: An encoding for every entry in `m4_oracle.REFUSED`.
REFUSED_ENCODINGS = {
    "bkpt": [0xBE00],
    "udf": [0xDE00],
}

#: An encoding for every `MRS` and `MSR` `m4_oracle.UNVECTORED` lists, which
#: is keyed by name and so cannot carry one. MSR's mask is 0b10, the only one
#: a register other than APSR takes.
SPECIAL_ENCODINGS = {
    **{f"mrs {reg}": [0xF3EF, 0x8000 | sysm]
       for reg, sysm in SPECIAL_SYSM.items()},
    **{f"msr {reg}": [0xF380, 0x8800 | sysm]
       for reg, sysm in SPECIAL_SYSM.items()},
}


def refused_name(halfwords: list[int]) -> str:
    """What `m4_oracle` calls an encoding: the oracle's own mnemonic, or for
    MRS and MSR the special register moved, as its keys are written."""
    text, _ = m4_oracle.decode(halfwords[0], m4_oracle.CODE,
                               halfwords[1] if len(halfwords) > 1 else None,
                               m4_oracle.Profile.V7EM)
    word = m4_oracle.mnemonic(text)
    for reg in SPECIAL_SYSM:
        # r0 on the other side, so the refusal is the register's and not an
        # UNPREDICTABLE operand's.
        if text in (f"mrs\tr0, {reg}", f"msr\t{reg}, r0"):
            return f"{word} {reg}"
    return word


def test_every_entry_in_refused_is_refused_untouched(m4, abi):
    """`m4_oracle.REFUSED` keeps these out of the vectors, and its comment
    says this test reads it: a refusal the core stopped making would be in
    neither the vectors nor this file otherwise (OH-287). The generator must
    honour each key too (OH-363)."""
    assert set(REFUSED_ENCODINGS) == set(m4_oracle.REFUSED), (
        "REFUSED and this test's encodings name different instructions")
    for name, halfwords in REFUSED_ENCODINGS.items():
        decoded = refused_name(halfwords)
        assert decoded == name, f"{name}: the encoding decodes as {decoded}"
        assert m4_oracle._named(halfwords[0], 0) is None, (
            f"{name}: the generator would draw it")
        refuses_untouched(m4, abi, name, halfwords)


def test_the_special_register_moves_are_unvectored_and_the_core_runs_them(m4, abi):
    """MRS and MSR of MSP, PSP, BASEPRI, BASEPRI_MAX, FAULTMASK and CONTROL
    run since OH-288. Both oracles cannot state them -- icicle faults on all
    twelve, and the case state names none of the registers -- so they are in
    `UNVECTORED` with that reason, not in `REFUSED`, and the generator never
    draws them. `test_special_registers.py` holds what they do (OH-364)."""
    listed = {key for key in m4_oracle.UNVECTORED if key[:4] in ("mrs ", "msr ")}
    assert listed == set(SPECIAL_ENCODINGS), (
        "UNVECTORED and this test's encodings name different moves")
    assert not listed & set(m4_oracle.REFUSED)
    for name, halfwords in SPECIAL_ENCODINGS.items():
        decoded = refused_name(halfwords)
        assert decoded == name, f"{name}: the encoding decodes as {decoded}"
        assert m4_oracle._named(*halfwords) is None, (
            f"{name}: the generator would draw it")
        run_one(m4, halfwords, apsr=0x40000000)
        try:
            m4.step()
        except abi.Unimplemented:
            pytest.fail(f"{name}: refused, though the core has run it since OH-288")


def test_svc_is_unvectored_not_refused_and_the_generator_never_draws_it(m4, abi):
    """`REFUSED` called SVC an exception with no handler until OH-363 saw that
    the core has taken SVCall since OH-310. It is out of `REFUSED`, in
    `UNVECTORED` with the reason, and `_named` still keeps it out of the
    vectors, which is where both oracles give no state for it."""
    assert "svc" not in m4_oracle.REFUSED
    assert "svc" in m4_oracle.UNVECTORED
    assert m4_oracle._named(0xDF00, 0) is None
    assert m4_oracle._named(0xDF2A, 0) is None, "SVC with any immediate"
    # And a special-register move is refused whichever general register is on
    # the other side, not only the r0 the encodings above use.
    assert m4_oracle._named(0xF3EF, 0x8308) is None, "mrs r3, msp"
    assert m4_oracle._named(0xF383, 0x8814) is None, "msr control, r3"
    assert m4_oracle._named(0xF3EF, 0x8310) is not None, "mrs r3, primask runs"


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


#: APSR.Q, which the saturating forms set and nothing but `MSR` clears.
Q = 1 << 27


def run_dsp(cpu, halfwords: list[int], operands: dict[int, int],
            apsr: int = 0) -> tuple[int, int]:
    """One DSP instruction from `operands`, returning r0 and the APSR."""
    regs = [0] * 16
    for register, value in operands.items():
        regs[register] = value
    run_one(cpu, halfwords, regs, apsr=apsr)
    cpu.step()
    got = cpu.get_regs()
    return got.r[0], got.apsr


def check_dsp(cpu, rows) -> None:
    """Each row is a name, an instruction, its operands, the APSR it starts
    from, and the r0 and APSR the architecture's pseudocode gives."""
    for name, halfwords, operands, apsr, want, want_apsr in rows:
        got, got_apsr = run_dsp(cpu, halfwords, operands, apsr)
        assert (got, got_apsr) == (want, want_apsr), \
            f"{name}: r0 {got:#x}, apsr {got_apsr:#x}"


def test_the_saturating_arithmetic_saturates_and_sets_q(m4):
    """`QADD`, `QSUB` and their doubling forms, which icicle faults on, so
    the `dsp` group keeps no case of them. `QDADD` and `QDSUB` saturate the
    doubling first and the sum second, and either sets Q; Q is sticky, so a
    sum that does not saturate leaves a set Q set (A2.2.1, A8.8.120-125)."""
    check_dsp(m4, (
        # qadd r0, r1, r2 is Rm + Rn: r1 + r2
        ("qadd at the top", [0xFA82, 0xF081], {1: 0x7FFFFFFF, 2: 1}, 0,
         0x7FFFFFFF, Q),
        ("qadd keeps a set Q", [0xFA82, 0xF081], {1: 2, 2: 3}, Q, 5, Q),
        ("qadd leaves a clear Q", [0xFA82, 0xF081], {1: 2, 2: 3}, 0, 5, 0),
        ("qsub at the bottom", [0xFA82, 0xF0A1], {1: 0x80000000, 2: 1}, 0,
         0x80000000, Q),
        ("qdadd saturates the doubling", [0xFA82, 0xF091],
         {1: 0, 2: 0x40000000}, 0, 0x7FFFFFFF, Q),
        ("qdsub saturates the difference", [0xFA82, 0xF0B1],
         {1: 0, 2: 0xC0000000}, 0, 0x7FFFFFFF, Q),
    ))


def test_the_saturating_simd_forms_saturate_each_lane_and_leave_q(m4):
    """`QADD16`, `QSUB8`, `QASX` and `QSAX` clamp each lane on its own and,
    unlike `QADD`, never touch Q (QADD16 A8.8.121, QSUB8 A8.8.126);
    icicle faults on all four. The last two cross Rm's halves."""
    check_dsp(m4, (
        # qadd16 r0, r1, r2: the top lane clamps high, the bottom low
        ("qadd16", [0xFA91, 0xF012], {1: 0x7FFF8000, 2: 0x0001FFFF}, 0,
         0x7FFF8000, 0),
        # qsub8 r0, r1, r2: lanes 1-2, 0-1, 127-(-1) and -128-1
        ("qsub8", [0xFAC1, 0xF012], {1: 0x807F0001, 2: 0x01FF0102}, 0,
         0x807FFFFF, 0),
        ("qsub8 keeps a set Q", [0xFAC1, 0xF012], {1: 0x807F0001,
         2: 0x01FF0102}, Q, 0x807FFFFF, Q),
        # qasx r0, r1, r2: bottom 5-3, top 32767+1 clamps; QADD16's lanes
        # would give 6 at the bottom
        ("qasx", [0xFAA1, 0xF012], {1: 0x7FFF0005, 2: 0x00030001}, 0,
         0x7FFF0002, 0),
        # qsax r0, r1, r2: bottom 5+3, top -32768-1 clamps
        ("qsax", [0xFAE1, 0xF012], {1: 0x80000005, 2: 0x00030001}, 0,
         0x80000008, 0),
    ))


def test_the_word_by_halfword_multiplies_set_q_on_overflow(m4):
    """`SMLAWB` overflows only in its accumulate, which sets Q; `SMULWT`
    takes the top halfword and cannot overflow (A8.8.181, A8.8.190). Icicle
    faults on both."""
    check_dsp(m4, (
        # smlawb r0, r1, r2, r3: (r1 * r2[15:0]) >> 16, plus r3
        ("smlawb overflows", [0xFB31, 0x3002],
         {1: 0x7FFFFFFF, 2: 0x7FFF, 3: 0x7FFFFFFF}, 0, 0xBFFF7FFE, Q),
        ("smlawb", [0xFB31, 0x3002], {1: 0x10000, 2: 0xFFFF0003, 3: 4}, 0,
         7, 0),
        # smulwt r0, r1, r2: (r1 * r2[31:16]) >> 16
        ("smulwt", [0xFB31, 0xF012], {1: 0x80000000, 2: 0x80000000}, 0,
         0x40000000, 0),
        # smuad r0, r1, r2: the one dual product whose sum overflows
        ("smuad overflows", [0xFB21, 0xF002],
         {1: 0x80008000, 2: 0x80008000}, 0, 0x80000000, Q),
    ))


def test_the_sum_of_absolute_differences_is_unsigned_per_byte(m4):
    """`USAD8` and `USADA8`, which icicle faults on (A8.8.253-254)."""
    check_dsp(m4, (
        # usad8 r0, r1, r2: |0-255| + |255-0| + |16-8| + |128-128|
        ("usad8", [0xFB71, 0xF002], {1: 0x00FF1080, 2: 0xFF000880}, 0,
         518, 0),
        # usada8 r0, r1, r2, r3
        ("usada8", [0xFB71, 0x3002],
         {1: 0x00FF1080, 2: 0xFF000880, 3: 0x10}, 0, 534, 0),
    ))


def test_ssat_and_usat_saturate_and_never_clear_q(m4):
    """Icicle saturates `SSAT` and `USAT` to the wrong bound and clears Q
    when it does not saturate, which is what the `dsp` group parted on; these
    are the pseudocode's answers (A8.8.161-162, A8.8.244-245), which Unicorn
    gives too."""
    check_dsp(m4, (
        # ssat r0, #8, r1
        ("ssat high", [0xF301, 0x0007], {1: 0x100}, 0, 0x7F, Q),
        ("ssat low", [0xF301, 0x0007], {1: 0xFFFFFF00}, 0, 0xFFFFFF80, Q),
        ("ssat keeps a set Q", [0xF301, 0x0007], {1: 5}, Q, 5, Q),
        # ssat r0, #16, r1, asr #4
        ("ssat after asr", [0xF321, 0x100F], {1: 0x7FFFFFFF}, 0, 0x7FFF, Q),
        # usat r0, #8, r1
        ("usat below zero", [0xF381, 0x0008], {1: 0xFFFFFFFF}, 0, 0, Q),
        ("usat high", [0xF381, 0x0008], {1: 0x100}, 0, 0xFF, Q),
        ("usat keeps a set Q", [0xF381, 0x0008], {1: 0xFF}, Q, 0xFF, Q),
        # usat r0, #0, r1: every positive value saturates to nothing
        ("usat to no bits", [0xF381, 0x0000], {1: 5}, 0, 0, Q),
        # ssat16 r0, #8, r1 and usat16 r0, #8, r1, per lane
        ("ssat16", [0xF321, 0x0007], {1: 0x80000100}, 0, 0xFF80007F, Q),
        ("usat16", [0xF3A1, 0x0008], {1: 0x80000100}, 0, 0x000000FF, Q),
        ("usat16 in range", [0xF3A1, 0x0008], {1: 0x00FF0001}, Q,
         0x00FF0001, Q),
    ))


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
