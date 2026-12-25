#!/usr/bin/env python3
# OpenHardware - Armv7E-M execution vectors, from two emulators that share no code.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Generate the fixtures `tests/cortexm0/test_thumb2_exec.py` checks the core against.

## Why two oracles, and why these two

OH-50 stopped the Cortex-M4 work at the decoder for one reason: there was no
execution oracle on this machine, and an interpreter checked only against tests
its own author wrote is the evidence this repository declines to produce. The
ticket that followed it, OH-64, asks for "an oracle that is not QEMU alone".

* **Unicorn 2.1.4** is QEMU's TCG front end with the system emulation cut away.
  It is the obvious oracle and it is the QEMU lineage, so on its own it is
  exactly what the ticket rules out.
* **icicle-emu 0.0.11** is not a QEMU at all. It executes Ghidra's SLEIGH
  processor specification for Thumb-2 -- a separate team writing a separate
  description of the same manual, in a separate language, for a decompiler.

**A case is kept only where both agree**, on every register, all four flags
and every byte of the sandbox. Where they disagree the case is dropped and
counted rather than adjudicated, for the reason `docs/architectures.md` 4.2
gives: two oracles that differ say *that* one is wrong, not which. The counts
are printed, so a run that agrees on suspiciously little is visible.

Both are **tool dependencies, never runtime ones**, and the output is
committed, so the test runs on a machine that has neither -- the same
arrangement `tools/sweep_thumb2.py` has with objdump.

    pip install unicorn==2.1.4 icicle-emu==0.0.11
    python -m tools.m4_oracle               # regenerate everything
    python -m tools.m4_oracle --survey      # which mnemonics, how often agreed
    python -m tools.m4_oracle --only groups # one fixture; repeatable

## What each oracle got wrong about the other's assumptions

Measured on this machine, and each one shaped the generator below:

* **Unicorn does not count an `IT` as an instruction.** QEMU folds it into the
  instruction it governs, so `count=2` from an `IT` runs three. IT-block cases
  therefore run Unicorn to an *end address*, which is exact because nothing
  inside a generated block branches.
* **Unicorn fetches ahead.** A one-instruction run that branches off the code
  page faults on the fetch of the target, which no Cortex-M4 does. A fetch
  hook maps the page it wanted, empty, and the count stops the run before
  anything there executes.
* **Unicorn ignores execute-only pages**; icicle honours them. A load from the
  code page therefore disagrees and drops out, which is the right result for a
  reason of its own: the test's core would read whatever bytes it happened to
  hold there. The groups' fixture (OH-272) maps it readable instead, filled
  with `code_byte`, which is what lets it hold the literal loads.
* **Where they part on the groups is in the fixture**: `groups.json.gz` keeps,
  per form, how many cases faulted in which emulator or disagreed, and the
  first disagreement with both answers. On the literal group icicle swaps
  LDRD (literal)'s two registers, dereferences what LDRSB/LDRSH (literal)
  loaded, and faults on PLI and on PLD of an unmapped address; the tests
  hold the ARM's answer for each by hand.
* **icicle caches what it decoded, by address, across rewrites.** Writing a
  new instruction where an old one was, even after unmapping and remapping
  the page, runs the *old* one -- measured: three different `adds r0, #n`
  in turn all added 1. Only `reset()` drops the cache, and it unmaps
  everything with it, so every case rebuilds the map from nothing. That
  costs 2 ms; a new instance would cost 0.1 s.
* **icicle refuses a write to an execute-only page** -- SelfModifyingCode --
  so the code page is mapped writable, filled, and only then protected.

## Layout, which the test rebuilds exactly

    CODE     0x20001000  4 KB   the instructions under test
    SANDBOX  0x20008000  32 KB  data, filled with `sandbox_byte`

Nothing else is mapped, so an access anywhere else faults in both oracles and
the case is dropped. The fill is a function of the address rather than zeros,
because a load that returned zero from the wrong address would agree with a
load that returned zero from the right one.
"""

from __future__ import annotations

import argparse
import collections
import pathlib
import random
import struct
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from core.cortexm0.disasm import Profile, decode  # noqa: E402
from tools import fixture_gz  # noqa: E402

OUT = REPO / "tests" / "cortexm0" / "m4"

#: The blink is the nRF52840 board's evidence as well as a trace, and
#: `tools/check_board_claims.py` requires the image a `FIRMWARE_VERIFIED` test
#: names to sit beside that test -- so it lives with the board test, and the
#: trace records where, relative to the repository, rather than beside `OUT`.
BLINK = REPO / "tests" / "webui" / "nrf52840" / "blink.bin"

CODE = 0x20001000
CODE_SIZE = 0x1000
SANDBOX = 0x20008000
SANDBOX_SIZE = 0x8000

#: Fixed, so the committed fixture is reproducible from the tool. Changing it
#: is a regeneration, and the diff says so. So is a new name in the decoder that
#: `generate` can draw, which shifts every later case:
#: `test_the_generator_still_draws_the_committed_vectors` fails on one.
SEED = 0x4D34

#: Per-mnemonic cap on kept cases. Uniform sampling of the encoding space
#: weights a form by how many bits its operands have, which is not how often it
#: is wrong: `ldr.w` would outnumber `clz` a hundred to one. Capping per
#: mnemonic spreads the vectors across the decoder's groups instead. Sixty
#: rather than more because the fixture is committed: at 120 it was the largest
#: test file in the repository, twice the AVR corpus, for operands that are
#: random either way.
PER_MNEMONIC = 60

#: How many candidates to try before giving up on filling the caps. A bound,
#: so a mnemonic the oracles never agree on cannot hang the run.
ATTEMPTS = 400_000

#: Mnemonics the core refuses under Armv7E-M, each with the reason, and which
#: the generator therefore never emits. **The test reads this table too**: an
#: encoding here must come back `Unimplemented`, so "not covered by vectors"
#: and "refused" are one list and cannot drift apart.
REFUSED: dict[str, str] = {
    # BKPT and UDF stop the Armv6-M core and say why in exec.cc; an Armv7-M
    # part takes them exactly as an Armv6-M one does, so nothing about the
    # wider profile changes that answer. SVC is not here: the core has taken
    # SVCall since OH-310, and `UNVECTORED` says why no vector holds it.
    **{m: "enters an exception this project has no handler for" for m in (
        "bkpt", "udf",
    )},
}

#: Wide encodings the core refuses whose mnemonic is also a narrow one it runs,
#: so they cannot go in `REFUSED`.
WIDE_REFUSED: dict[str, str] = {
    "blx": "the immediate form switches to ARM state, which Armv7-M lacks",
    **{m: "Armv7-M has no wide CPS: the encoding is UNDEFINED, and both "
          "oracles fault on it" for m in ("cpsid", "cpsie")},
}

#: Mnemonics the core *executes* that are kept out of the vectors anyway, each
#: because a single step in these two oracles cannot show what it did. Most are
#: the Armv6-M core's own code path, unchanged, and that core's tests cover
#: them; the exclusives are the `exclusive` group's, and the DSP extension the
#: `dsp` group's, in `GROUPS`.
UNVECTORED: dict[str, str] = {
    "svc": "enters SVCall, which ends both oracles' runs rather than a step "
           "(each returns no state for it, measured); the core takes it since "
           "OH-310 and its own tests hold the entry",
    # The DSP extension joins below, beside `DSP_FORMS`, which names its forms.
    **{m: "a lone step starts on whatever monitor the case before left; "
          "the exclusive group runs each after a CLREX instead" for m in (
        "ldrex", "ldrexb", "ldrexh", "strex", "strexb", "strexh", "clrex",
    )},
    **{m: "waits for an event, which ends an oracle's run rather than a step; "
          "narrow or wide, the core retires it as a NOP"
       for m in ("wfi", "wfe", "sev", "yield", "dbg")},
    **{m: "changes PRIMASK, which neither oracle's state here compares"
       for m in ("cpsid", "cpsie")},
    # `MRS` and `MSR` of the registers the core banks or masks since OH-288,
    # keyed by what they move because the mnemonic alone is `mrs` for forms
    # that are vectored: `_named` reads the register out of the disassembly
    # through `_special_register_key`. Measured for all twelve: Unicorn runs
    # each, icicle faults on each, so no case could be kept where both agree;
    # and a case here carries no initial MSP, PSP, BASEPRI, FAULTMASK or
    # CONTROL, which Unicorn would take from the case before. The core's own
    # tests hold them, by hand, in tests/cortexm0/test_special_registers.py.
    **{f"{op} {reg}": "icicle faults on it and the case state cannot say the "
       "register it reads or writes (OH-288)"
       for op in ("mrs", "msr")
       for reg in ("msp", "psp", "basepri", "basepri_max", "faultmask", "control")},
}

#: Never inside a generated `IT` block. A branch may legally be the *last*
#: instruction of one, but then the block's end address is not where Unicorn
#: stops, and the single-instruction cases cover every branch anyway.
CONTROL = frozenset({"b", "bl", "bx", "blx", "cbz", "cbnz", "tbb", "tbh"})


def sandbox_byte(address: int) -> int:
    """What the untouched sandbox holds at `address`. Imported by the test."""
    return ((address * 0x9E3779B1) >> 13) & 0xFF


def sandbox_image() -> bytes:
    return bytes(sandbox_byte(SANDBOX + i) for i in range(SANDBOX_SIZE))


def mnemonic(text: str) -> str:
    """The bare operation: `ldr.w r0, [r1]` -> `ldr`, `itte ls` -> `it`.

    Width suffixes go, and so does a flag-setting `s` only where the decoder
    puts one on a mnemonic that also exists without it -- `adds` and `add` are
    one family for coverage, as are `muls` and `mul`.
    """
    word = text.split()[0].split(".")[0]
    if word.startswith("it") and set(word[2:]) <= {"t", "e"}:
        return "it"
    return word


def _family(text: str) -> str:
    word = mnemonic(text)
    for base in ("ands", "bics", "orrs", "orns", "eors", "adds", "adcs",
                 "sbcs", "subs", "rsbs", "movs", "mvns", "lsls", "lsrs",
                 "asrs", "rors", "rrxs", "muls", "negs"):
        if word == base:
            return base[:-1]
    return word


def _conditionless(word: str) -> str:
    # `ldrls` inside an IT block is `ldr`. The two-letter codes are stripped
    # only where what remains is itself a word the table knows, so `bls` is a
    # `b` and `cls` is not invented.
    for code in ("eq", "ne", "cs", "cc", "mi", "pl", "vs", "vc", "hi", "ls",
                 "ge", "lt", "gt", "le", "hs", "lo"):
        if word.endswith(code) and len(word) > 2:
            return word[:-2]
    return word


def _random_registers(rng: random.Random, regime: int) -> list[int]:
    """r0-r12 and LR. SP and PC are set by the caller.

    Two regimes, because one cannot serve both halves of the instruction set.
    Uniformly random values exercise the arithmetic and send nearly every
    load and store off the map. The second puts each register either near the
    middle of the sandbox -- far enough in that an imm12 offset either way, or
    a 16-register `stmdb`, stays inside -- or at a small integer that an
    index or a shift count would be.
    """
    out = []
    for _ in range(14):
        if regime == 0:
            out.append(rng.getrandbits(32))
        elif rng.getrandbits(1):
            out.append(SANDBOX + 0x2000 + rng.randrange(0x4000))
        else:
            out.append(rng.choice((0, 1, 2, 3, 4, 7, 8, 31, 32, 33, 0xFF,
                                   0xFFFFFFFF, 0x80000000, 0x7FFFFFFF,
                                   rng.randrange(64))))
    return out


def initial_state(rng: random.Random) -> tuple[list[int], int]:
    regime = rng.getrandbits(1)
    low = _random_registers(rng, regime)
    regs = low[:13] + [SANDBOX + 0x4000 + 4 * rng.randrange(0x400), low[13], CODE]
    apsr = rng.getrandbits(4) << 28
    return regs, apsr


# --- the encodings --------------------------------------------------------


def _special_register_key(text: str) -> str | None:
    """`mrs msp` for `mrs\tr3, msp` and `msr control` for `msr\tcontrol, r0`:
    the key `UNVECTORED` lists a special-register move under, whichever general
    register the other side names. None for any other text."""
    word, _, operands = text.partition("\t")
    if word not in ("mrs", "msr"):
        return None
    sides = [side.strip() for side in operands.split(",")]
    if len(sides) != 2:
        return None
    return f"{word} {sides[1] if word == 'mrs' else sides[0]}"


def _named(hw1: int, hw2: int) -> tuple[str, int] | None:
    text, width = decode(hw1, CODE, hw2, Profile.V7EM)
    if text.startswith((".word", ".short")):
        return None
    if _special_register_key(text) in UNVECTORED:
        return None
    word = _conditionless(mnemonic(text))
    for name in {word, mnemonic(text)}:
        if name in REFUSED or name in UNVECTORED:
            return None
        if width == 4 and name in WIDE_REFUSED:
            return None
    if width == 4 and (_unpredictable_pc(word, text) or "[pc" in text):
        # A wide literal is the `literal` group's, which lays the page it
        # reads. `_unpredictable_pc` drops every one but `ldr.w pc, [pc, #n]`.
        return None
    if width == 4 and word in TWICE_NAMED and (hw1 ^ hw2) & 0xF:
        return None
    if _writes_back_over_itself(word, text):
        return None
    if _two_destinations_alike(word, text):
        return None
    return text, width


# Wide forms that write two registers at once. Naming one register for both
# is UNPREDICTABLE, and unlike the write-back forms above the oracles do NOT
# disagree on these -- both keep the second write -- so no survey found them.
# The interpreter running against these vectors did, by refusing all 17 that
# had been kept: agreement between two emulators on an UNPREDICTABLE form is
# a shared choice, not the architecture, and is not something to test against.
TWO_DESTINATIONS = frozenset({"ldrd", "smull", "umull", "smlal", "umlal"})


def _two_destinations_alike(word: str, text: str) -> bool:
    if word not in TWO_DESTINATIONS:
        return False
    operands = text.split(None, 1)[1].split(",")
    first, second = (_registers(part) for part in operands[:2])
    return first == second


# Wide forms that carry Rm in both halfwords. The architecture calls a
# mismatch UNPREDICTABLE, and the two oracles prove it by reading different
# copies: on `fa91 f389` icicle reversed r1 and Unicorn r9. The decoder prints
# the first halfword's, which is what objdump does.
TWICE_NAMED = frozenset({"clz", "rbit", "rev", "rev16", "revsh"})


def _writes_back_over_itself(word: str, text: str) -> bool:
    """A write-back to a base register the same instruction loads or stores.

    `ldrd r2, r3, [r3], #-432` both loads r3 and writes the incremented base
    into it, and `stmia.w sp!, {..}` with the base in its own list stores a
    value the architecture does not fix. Both are UNPREDICTABLE (or UNKNOWN,
    for the narrow `stmia` whose base is not the lowest listed), and the
    oracles disagreed on every family of them the second survey drew.
    """
    if not ("!" in text or "], #" in text):
        return False
    operands = text.split(None, 1)[1] if " " in text or "\t" in text else ""
    if word.startswith(("ldm", "stm")):
        base, _, listed = operands.partition("!")
    else:
        listed, _, address = operands.partition("[")
        base = address.split(",")[0].split("]")[0]
    named = _registers(base)
    return bool(named) and named <= _registers(listed)


def _registers(listing: str) -> set[str]:
    """The register names in an operand list. The decoder writes no ranges."""
    names = {part.strip(" {}") for part in listing.split(",")}
    return {ALIASES.get(n, n) for n in names if n}


# The disassembler's names for r9-r12, so a base and a list compare as one.
ALIASES = {"sb": "r9", "sl": "r10", "fp": "r11", "ip": "r12"}


def _unpredictable_pc(word: str, text: str) -> bool:
    """A wide form naming PC where the architecture leaves the result open.

    The decoder names these, because objdump does and a disassembler's job is
    to say what the bits are. But `orn pc, r1, r2` or `asr.w r5, pc, pc` is
    UNPREDICTABLE, and two oracles agreeing on one says only that they made the
    same choice. The forms that are *defined* stay in: a load into PC, which is
    how `pop.w` returns, and a load list that ends in PC. A store list holding
    PC is UNPREDICTABLE and goes.
    """
    head, _, tail = text.partition("{")
    listed, _, after = tail.partition("}")
    if word.startswith("stm") and "pc" in listed:
        return True
    rest = head + after
    if "pc" not in rest:
        return False
    operands = rest.split(None, 1)[1] if len(rest.split(None, 1)) > 1 else ""
    return not (word == "ldr" and operands.startswith("pc,"))


def random_instruction(rng: random.Random, *, wide: bool | None = None,
                       in_it: bool = False) -> tuple[bytes, str] | None:
    """One named instruction as `(bytes, text)`, or None if the draw missed.

    Wide 60% of the time. The narrow set is smaller and every draw of it names
    something, so a lower share still fills its caps, and a higher one starved
    the wide register-group forms the first survey found thin.
    """
    if wide is None:
        wide = rng.random() < 0.6
    if wide:
        hw1 = 0xE800 + rng.randrange(0x1800)
        hw2 = rng.getrandbits(16)
    else:
        hw1 = rng.getrandbits(16)
        hw2 = 0
    named = _named(hw1, hw2)
    if named is None:
        return None
    text, width = named
    if (width == 4) != wide:
        return None
    if in_it:
        word = _conditionless(mnemonic(text))
        if word in CONTROL or word == "it" or "pc" in text:
            return None
    data = struct.pack("<HH", hw1, hw2) if width == 4 else struct.pack("<H", hw1)
    return data, text


def mutate(rng: random.Random, code: bytes) -> tuple[bytes, str] | None:
    """A wide encoding near `code`: each bit below the top five flipped at 1/8.

    Uniform draws reach a mnemonic in proportion to how much of the encoding
    space it owns, and `sdiv`, `rbit` and `clz` own almost none -- the first
    full survey kept zero, zero and two of them. Flipping a few bits of one
    that already decoded mostly lands on the same instruction with other
    operands, which is what fills the cap. The top five bits stay, so the
    result is still wide; the decoder still names it or it is dropped, so no
    encoding gets in that a uniform draw could not have produced.
    """
    hw1, hw2 = struct.unpack("<HH", code)
    word = (hw1 << 16) | hw2
    for bit in range(27):
        if rng.random() < 0.125:
            word ^= 1 << bit
    hw1, hw2 = word >> 16, word & 0xFFFF
    named = _named(hw1, hw2)
    if named is None or named[1] != 4:
        return None
    return struct.pack("<HH", hw1, hw2), named[0]


def random_it_block(rng: random.Random) -> tuple[bytes, str, int] | None:
    """An `IT` and the instructions it governs, as `(bytes, text, steps)`.

    `firstcond` never AL: `it al` with an else arm is UNPREDICTABLE, and with
    none it is a no-op that the single-instruction cases cover.
    """
    firstcond = rng.randrange(14)
    mask = 1 + rng.randrange(15)
    count = 4 - ((mask & -mask).bit_length() - 1)
    head = 0xBF00 | (firstcond << 4) | mask
    text, _ = decode(head, CODE, None, Profile.V7EM)
    data = struct.pack("<H", head)
    parts = [text]
    for _ in range(count):
        for _ in range(64):
            drawn = random_instruction(rng, in_it=True)
            if drawn is not None:
                break
        else:
            return None
        data += drawn[0]
        parts.append(drawn[1])
    return data, "; ".join(parts), 1 + count


# --- the oracles ----------------------------------------------------------


class UnicornM4:
    def __init__(self) -> None:
        import unicorn
        from unicorn import arm_const

        self._u = unicorn
        self._a = arm_const
        self.uc = unicorn.Uc(unicorn.UC_ARCH_ARM,
                             unicorn.UC_MODE_THUMB | unicorn.UC_MODE_MCLASS)
        self.uc.ctl_set_cpu_model(arm_const.UC_CPU_ARM_CORTEX_M4)
        self.uc.mem_map(CODE, CODE_SIZE, unicorn.UC_PROT_ALL)
        self.uc.mem_map(SANDBOX, SANDBOX_SIZE,
                        unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE)
        self._extra: list[int] = []
        self.uc.hook_add(unicorn.UC_HOOK_MEM_FETCH_UNMAPPED, self._map_target)
        a = arm_const
        self._regs = [getattr(a, f"UC_ARM_REG_R{i}") for i in range(13)] + [
            a.UC_ARM_REG_SP, a.UC_ARM_REG_LR, a.UC_ARM_REG_PC]
        self._singles = [getattr(a, f"UC_ARM_REG_S{i}") for i in range(32)]
        # **CONTROL.FPCA has to be set by an FP instruction, not by a write.**
        # With it clear, a context's first FP instruction loads FPSCR's AHP,
        # DN, FZ and RMode from FPDSCR -- zero -- over the ones a case drew.
        # QEMU decides that when it translates, from flags a `reg_write` of
        # CONTROL does not refresh -- measured: FPSCR read back zero after a
        # `vmrs` with CONTROL written as 4 -- so one `vmov.f32 s0, s0` is run
        # here, and FPCA stays set for every case after it.
        self.uc.mem_write(CODE, struct.pack("<HH", 0xEEB0, 0x0A40))
        self.uc.emu_start(CODE | 1, 0xFFFFFFFE, count=1)

    def _map_target(self, uc, access, address, size, value, data) -> bool:
        # See the module docstring: QEMU translates the branch target before
        # the count stops it, and a Cortex-M4 does not fetch there at all. The
        # page is mapped no-access-but-execute and empty, and is unmapped
        # again after the case.
        page = address & ~0xFFF
        if page in self._extra or len(self._extra) > 4:
            return False
        uc.mem_map(page, 0x1000, self._u.UC_PROT_EXEC | self._u.UC_PROT_READ)
        self._extra.append(page)
        return True

    def run(self, code: bytes, regs: list[int], apsr: int, steps: int,
            sandbox: bytes, *, to_end: bool, page: bytes | None = None,
            fp: tuple[list[int], int] | None = None) -> dict | None:
        """One case, from `regs[15]`. `page`, where given, is the whole code
        page and `code` already sits in it; see `code_page`."""
        uc, a = self.uc, self._a
        for extra in self._extra:
            uc.mem_unmap(extra, 0x1000)
        self._extra.clear()
        if page is None:
            uc.mem_write(CODE, b"\xff" * CODE_SIZE)
            uc.mem_write(CODE, code)
        else:
            uc.mem_write(CODE, page)
        # The same trap as icicle's, in QEMU's form: a translation block
        # outlives a write to the bytes it was translated from. Without this
        # every single-instruction case ran the *previous* case's code.
        uc.ctl_remove_cache(CODE, CODE + CODE_SIZE)
        uc.mem_write(SANDBOX, sandbox)
        for reg, value in zip(self._regs, regs, strict=True):
            uc.reg_write(reg, value)
        uc.reg_write(a.UC_ARM_REG_XPSR, apsr | (1 << 24))
        # A write to XPSR leaves GE as the last case left it -- measured: GE
        # set by one `msr` survived into every case after it -- so Q and GE
        # are written again through the one register that reaches both.
        uc.reg_write(a.UC_ARM_REG_APSR_NZCVQG, apsr)
        if fp is not None:
            singles, fpscr = fp
            for reg, value in zip(self._singles, singles, strict=True):
                uc.reg_write(reg, value)
            uc.reg_write(a.UC_ARM_REG_FPSCR, fpscr)
        start = regs[15]
        try:
            if to_end:
                uc.emu_start(start | 1, start + len(code))
            else:
                uc.emu_start(start | 1, 0xFFFFFFFE, count=steps)
        except self._u.UcError:
            return None
        xpsr = uc.reg_read(a.UC_ARM_REG_XPSR)
        out = [uc.reg_read(reg) & 0xFFFFFFFF for reg in self._regs]
        out[15] &= ~1
        extra = {} if fp is None else {
            "s": [uc.reg_read(reg) & 0xFFFFFFFF for reg in self._singles],
            "fpscr": uc.reg_read(a.UC_ARM_REG_FPSCR) & 0xFFFFFFFF,
        }
        return {
            **extra,
            "regs": out,
            "apsr": xpsr & 0xF0000000,
            # Q is bit 27 and GE 19:16. A case that set either is one the core
            # cannot represent; REFUSED keeps the known ones out, this catches
            # any the table missed.
            "unmodelled": xpsr & 0x080F0000,
            "sandbox": bytes(uc.mem_read(SANDBOX, SANDBOX_SIZE)),
        }


class IcicleM4:
    FLAGS = (("NG", 31), ("ZR", 30), ("CY", 29), ("OV", 28))
    GE = (("GE1", 16), ("GE2", 17), ("GE3", 18), ("GE4", 19))

    def __init__(self) -> None:
        import icicle

        self._i = icicle
        self.ic = icicle.Icicle("thumbv7em", jit=False)
        self._names = [f"r{i}" for i in range(13)] + ["sp", "lr", "pc"]

    def run(self, code: bytes, regs: list[int], apsr: int, steps: int,
            sandbox: bytes, *, page: bytes | None = None,
            fp: tuple[list[int], int] | None = None) -> dict | None:
        ic, protect = self.ic, self._i.MemoryProtection
        ic.reset()
        ic.mem_map(CODE, CODE_SIZE, protect.ReadWrite)
        if page is None:
            ic.mem_write(CODE, b"\xff" * CODE_SIZE)
            ic.mem_write(CODE, code)
            ic.mem_protect(CODE, CODE_SIZE, protect.ExecuteOnly)
        else:
            ic.mem_write(CODE, page)
            ic.mem_protect(CODE, CODE_SIZE, protect.ExecuteRead)
        ic.mem_map(SANDBOX, SANDBOX_SIZE, protect.ReadWrite)
        ic.mem_write(SANDBOX, sandbox)
        # A fresh instance reads contextreg as zero; that is where SLEIGH keeps
        # the IT state, so a case that faulted mid-block cannot leak into the
        # next one.
        ic.reg_write("contextreg", 0)
        ic.reg_write("Q", (apsr >> 27) & 1)
        for name, bit in self.GE:
            ic.reg_write(name, (apsr >> bit) & 1)
        for name, value in zip(self._names, regs, strict=True):
            # **Without the Thumb bit.** icicle takes the PC as an address and
            # faults ExecUnaligned on an odd one; Unicorn wants the bit set.
            ic.reg_write(name, value & ~1 if name == "pc" else value)
        for name, bit in self.FLAGS:
            ic.reg_write(name, (apsr >> bit) & 1)
        if fp is not None:
            singles, fpscr = fp
            for index, value in enumerate(singles):
                ic.reg_write(f"s{index}", value)
            ic.reg_write("fpscr", fpscr)
        status = ic.step(steps)
        if status != self._i.RunStatus.InstructionLimit:
            return None
        out = [ic.reg_read(name) & 0xFFFFFFFF for name in self._names]
        out[15] &= ~1
        flags = 0
        for name, bit in self.FLAGS:
            flags |= (ic.reg_read(name) & 1) << bit
        extra = {} if fp is None else {
            "s": [ic.reg_read(f"s{i}") & 0xFFFFFFFF for i in range(32)],
            "fpscr": ic.reg_read("fpscr") & 0xFFFFFFFF,
        }
        unmodelled = (ic.reg_read("Q") & 1) << 27
        for name, bit in self.GE:
            unmodelled |= (ic.reg_read(name) & 1) << bit
        return {
            **extra,
            "regs": out,
            "apsr": flags,
            "unmodelled": unmodelled,
            "sandbox": bytes(ic.mem_read(SANDBOX, SANDBOX_SIZE)),
        }


def writes(before: bytes, after: bytes) -> list[list]:
    """Changed sandbox bytes as `[address, "hex"]` runs."""
    runs: list[list] = []
    index = 0
    while index < len(before):
        if before[index] == after[index]:
            index += 1
            continue
        start = index
        while index < len(before) and before[index] != after[index]:
            index += 1
        runs.append([SANDBOX + start, after[start:index].hex()])
    return runs


# --- generation -----------------------------------------------------------


def generate(attempts: int = ATTEMPTS, per_mnemonic: int = PER_MNEMONIC,
             seed: int = SEED) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    uni, ice = UnicornM4(), IcicleM4()
    sandbox = sandbox_image()
    kept: list[dict] = []
    per: collections.Counter[str] = collections.Counter()
    tried: collections.Counter[str] = collections.Counter()
    why: collections.Counter[str] = collections.Counter()
    # Per family, so a survey says WHICH mnemonics the oracles split on and
    # not only how often: a disagreement concentrated in one family is an
    # UNPREDICTABLE form the filter has not learnt, spread thin it is noise.
    why_by: dict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter)
    # Wide encodings that decoded, per family, for `mutate` to start from.
    seeds: dict[str, list[bytes]] = collections.defaultdict(list)

    for _ in range(attempts):
        thin = [k for k, found in seeds.items() if per[k] < per_mnemonic]
        if thin and rng.random() < 0.5:
            near = mutate(rng, rng.choice(seeds[rng.choice(thin)]))
            if near is None:
                continue
            code, text = near
            steps = 1
            key = _family(text)
        elif rng.random() < 0.15:
            drawn = random_it_block(rng)
            if drawn is None:
                continue
            code, text, steps = drawn
            key = "it"
        else:
            single = random_instruction(rng)
            if single is None:
                continue
            code, text = single
            steps = 1
            key = _family(text)
        if per[key] >= per_mnemonic:
            continue
        if len(code) == 4 and steps == 1 and len(seeds[key]) < 64:
            seeds[key].append(code)
        tried[key] += 1
        regs, apsr = initial_state(rng)
        theirs = uni.run(code, regs, apsr, steps, sandbox, to_end=steps > 1)
        ours = ice.run(code, regs, apsr, steps, sandbox)
        reason = None
        if theirs is None or ours is None:
            reason = "faulted in " + ("both" if theirs is ours else
                                      "unicorn" if theirs is None else "icicle")
        elif theirs["unmodelled"] or ours["unmodelled"]:
            reason = "set Q or GE"
        elif (theirs["regs"], theirs["apsr"], theirs["sandbox"]) != (
                ours["regs"], ours["apsr"], ours["sandbox"]):
            reason = "disagreed"
        if reason is not None:
            why[reason] += 1
            why_by[key][reason] += 1
            continue
        per[key] += 1
        kept.append({
            "text": text,
            "code": code.hex(),
            "steps": steps,
            "regs": regs,
            "apsr": apsr,
            "expect": {
                "regs": theirs["regs"],
                "apsr": theirs["apsr"],
                "writes": writes(sandbox, theirs["sandbox"]),
            },
        })
    stats = {"kept": dict(per), "tried": dict(tried), "dropped": dict(why),
             "dropped_by": {k: dict(v) for k, v in why_by.items()}}
    return kept, stats


# --- floating point (OH-271) ----------------------------------------------
#
# The disassembler does not name a VFP encoding, so `random_instruction` never
# draws one, and the integer vectors above are unchanged by any of this. FP
# cases are drawn from `FP_FORMS` instead: each a fixed encoding with the bits
# that name its operands left to the draw.
#
# What the oracles were measured to disagree on, and so what these vectors
# cannot hold -- `tests/cortexm0/test_vfp.py` holds it by hand, from the ARM:
#
# * **icicle sets no cumulative flag.** IOC, DZC, OFC, UFC, IXC and IDC are
#   never raised, so FPSCR is compared on `FP_COMPARED` only: NZCV and the
#   control bits, which neither oracle changes except by VMSR.
# * **icicle ignores RMode, FZ and DN.** A case that draws them is kept only
#   where its result did not depend on them.
# * **icicle's default NaN is the x86 one, 0xFFC00000**, so every invalid
#   operation drops out.
# * **icicle cannot execute VCVTR, nor VCVT between float and fixed point**
#   -- it faulted on all 980 fixed-point draws -- so neither is a form here.
#
# Two more that are icicle's own and cost a form nothing but draws, since a
# case is kept only where the oracles agree: it writes only the low halfword
# of Rt in `VMOV Dd[x], Rt`, and it stores a VSTMDB's registers in reverse,
# where the ARM puts the lowest-numbered at the lowest address. It also
# faults on a VLDM of 28 singles or more, and on every PC-relative VLDR run in
# the one-instruction page, because `IcicleM4` maps a page with no `page=`
# execute-only. `generate_fp_literal` gives that form the readable code page
# the groups use (OH-297), so it is in the vectors; the hand-written case
# `test_vldr_literal_reads_from_the_aligned_pc` still pins one value.
#
# And one they agree on and the ARM does not: **neither faults an unaligned
# VLDR, VSTR, VLDM or VSTM**. Each reads and writes through MemA, and ARM
# DDI0403E A3.2.1 lists all of them among the accesses that are always an
# UNALIGNED UsageFault, whatever CCR.UNALIGN_TRP says. So a base register that
# is not word aligned is never drawn: two oracles agreeing is not evidence
# where the architecture says otherwise.

#: FPSCR's bits both oracles keep: NZCV, AHP, DN, FZ and RMode.
FP_COMPARED = 0xF7C00000

#: The S registers' starting values before a case overrides its operands:
#: thirty-two different normal numbers, so an instruction that read or wrote
#: the wrong register disagrees -- the FP counterpart of `sandbox_byte`.
def fp_fill(index: int) -> int:
    return 0x3F800000 + 0x00012345 * (index + 1)


#: Operand fields, as bit masks over `hw1 << 16 | hw2`.
_D = 1 << 22
_VN = 0xF << 16
_VD = 0xF << 12
_N = 1 << 7
_M = 1 << 5
_VM = 0xF

#: `(name, word, free, kind)`: the encoding with every operand bit clear, the
#: bits the draw sets, and what the operands hold. `kind` is one of
#: `dp3` (Sd, Sn, Sm numbers), `dp2` (Sd, Sm), `zero` (Sd only), `int`
#: (Sm an integer), `half` (Sm two binary16), `imm`, and `mem`/`move` (no FP
#: operand to draw).
FP_FORMS: list[tuple[str, int, int, str]] = [
    *[(name, word, _D | _VN | _VD | _N | _M | _VM, "dp3") for name, word in (
        ("vmla.f32", 0xEE000A00), ("vmls.f32", 0xEE000A40),
        ("vnmls.f32", 0xEE100A00), ("vnmla.f32", 0xEE100A40),
        ("vmul.f32", 0xEE200A00), ("vnmul.f32", 0xEE200A40),
        ("vadd.f32", 0xEE300A00), ("vsub.f32", 0xEE300A40),
        ("vdiv.f32", 0xEE800A00),
        ("vfnms.f32", 0xEE900A00), ("vfnma.f32", 0xEE900A40),
        ("vfma.f32", 0xEEA00A00), ("vfms.f32", 0xEEA00A40),
    )],
    *[(name, word, _D | _VD | _M | _VM, "dp2") for name, word in (
        ("vmov.f32", 0xEEB00A40), ("vabs.f32", 0xEEB00AC0),
        ("vneg.f32", 0xEEB10A40), ("vsqrt.f32", 0xEEB10AC0),
        ("vcmp.f32", 0xEEB40A40), ("vcmpe.f32", 0xEEB40AC0),
        ("vcvt.s32.f32", 0xEEBD0AC0), ("vcvt.u32.f32", 0xEEBC0AC0),
    )],
    ("vcvtb.f16.f32", 0xEEB30A40, _D | _VD | _M | _VM, "dp2"),
    ("vcvtt.f16.f32", 0xEEB30AC0, _D | _VD | _M | _VM, "dp2"),
    ("vcvtb.f32.f16", 0xEEB20A40, _D | _VD | _M | _VM, "half"),
    ("vcvtt.f32.f16", 0xEEB20AC0, _D | _VD | _M | _VM, "half"),
    ("vcvt.f32.s32", 0xEEB80AC0, _D | _VD | _M | _VM, "int"),
    ("vcvt.f32.u32", 0xEEB80A40, _D | _VD | _M | _VM, "int"),
    ("vcmp.f32 #0", 0xEEB50A40, _D | _VD, "zero"),
    ("vcmpe.f32 #0", 0xEEB50AC0, _D | _VD, "zero"),
    ("vmov.f32 #imm", 0xEEB00A00, _D | _VN | _VD | _VM, "imm"),
    ("vldr.32", 0xED100A00, (1 << 23) | _D | _VN | _VD | 0xFF, "mem"),
    ("vstr.32", 0xED000A00, (1 << 23) | _D | _VN | _VD | 0xFF, "mem"),
    ("vldr.64", 0xED100B00, (1 << 23) | _VN | _VD | 0xFF, "mem"),
    ("vstr.64", 0xED000B00, (1 << 23) | _VN | _VD | 0xFF, "mem"),
    # The multiples' imm8 is a count and drawn as one; see `_fp_multiple`.
    ("vldmia.32", 0xEC900A00, (1 << 21) | _D | _VN | _VD, "mem"),
    ("vstmia.32", 0xEC800A00, (1 << 21) | _D | _VN | _VD, "mem"),
    ("vldmdb.32", 0xED300A00, _D | _VN | _VD, "mem"),
    ("vstmdb.32", 0xED200A00, _D | _VN | _VD, "mem"),
    ("vldmia.64", 0xEC900B00, (1 << 21) | _VN | _VD, "mem"),
    ("vstmia.64", 0xEC800B00, (1 << 21) | _VN | _VD, "mem"),
    ("vldmdb.64", 0xED300B00, _VN | _VD, "mem"),
    ("vstmdb.64", 0xED200B00, _VN | _VD, "mem"),
    ("vmov core,s", 0xEE000A10, (1 << 20) | _VN | _VD | _N, "move"),
    ("vmov 2core,2s", 0xEC400A10, (1 << 20) | _VN | _VD | _M | _VM, "move"),
    ("vmov 2core,d", 0xEC400B10, (1 << 20) | _VN | _VD | _VM, "move"),
    ("vmov core,scalar", 0xEE000B10, (1 << 21) | (1 << 20) | _VN | _VD, "move"),
    ("vmrs", 0xEEF10A10, _VD, "move"),
    ("vmsr", 0xEEE10A10, _VD, "move"),
]

#: Values an operand is drawn from a quarter of the time: the zeros, ones and
#: infinities, quiet and signalling NaNs with payloads, the denormal and normal
#: extremes, and the integers at the edges of what VCVT saturates to.
FP_SPECIAL = (
    0x00000000, 0x80000000, 0x3F800000, 0xBF800000, 0x3F000000, 0x40000000,
    0x7F800000, 0xFF800000, 0x7FC00000, 0xFFC00000, 0x7FC12345, 0x7F800001,
    0xFFA00000, 0x00000001, 0x807FFFFF, 0x00400000, 0x00800000, 0x80800000,
    0x7F7FFFFF, 0xFF7FFFFF, 0x4F000000, 0xCF000000, 0x4F800000, 0x4B000000,
    0x3EFFFFFF, 0x3F7FFFFF, 0x34000000, 0x0C000000, 0x72000000,
)


def _fp_value(rng: random.Random) -> int:
    pick = rng.random()
    if pick < 0.25:
        return rng.choice(FP_SPECIAL)
    if pick < 0.75:
        # A number near one: exponent within thirty octaves, any mantissa,
        # where the arithmetic is ordinary and both oracles have to round.
        return ((rng.getrandbits(1) << 31) | ((127 + rng.randint(-30, 30)) << 23)
                | rng.getrandbits(23))
    return rng.getrandbits(32)


def _int_value(rng: random.Random) -> int:
    if rng.random() < 0.3:
        return rng.choice((0, 1, 0xFFFFFFFF, 0x7FFFFFFF, 0x80000000, 0x8000,
                           0xFFFF, 0x00FFFFFF, 0x01000001, 0xFFFF8000))
    return rng.getrandbits(rng.choice((8, 16, 24, 32)))


def _fp_multiple(rng: random.Random, word: int) -> int | None:
    """Give a VLDM/VSTM a count that fits: single registers end at S31,
    doubles at D15, and at most sixteen doubles."""
    if word & 0x100:
        first = (word >> 12) & 0xF
        count = rng.randint(1, 16 - first)
        return word | (2 * count)
    first = _single(word, 12, 22)
    count = rng.randint(1, 32 - first)
    return word | count


def _fp_refused(name: str, word: int) -> bool:
    """The draws the ARM calls UNPREDICTABLE, which the core refuses and the
    oracles may well agree on -- so they are never cases."""
    rn = (word >> 16) & 0xF
    rt = (word >> 12) & 0xF
    if name in ("vstr.32", "vstr.64") and rn == 15:
        return True
    if name.startswith(("vldm", "vstm")) and rn == 15:
        return True
    if name in ("vmov core,s", "vmov core,scalar", "vmsr") and rt in (13, 15):
        return True
    if name == "vmrs" and rt == 13:
        return True
    if name.startswith("vmov 2core"):
        if rt in (13, 15) or rn in (13, 15):
            return True
        if word & (1 << 20) and rt == rn:
            return True
        if name == "vmov 2core,2s" and ((word & 0xF) << 1 | (word >> 5) & 1) == 31:
            return True
    return False


def _single(word: int, field: int, low_bit: int) -> int:
    return ((word >> field) & 0xF) << 1 | (word >> low_bit) & 1


def random_fp_case(rng: random.Random) -> tuple | None:
    """One FP case as `(name, code, regs, apsr, singles, fpscr)`, or None if
    the draw was UNPREDICTABLE or an unaligned access (see the section's
    head)."""
    name, word, free, kind = rng.choice(FP_FORMS)
    word |= rng.getrandbits(32) & free
    if name.startswith(("vldm", "vstm")):
        word = _fp_multiple(rng, word)
    if _fp_refused(name, word):
        return None
    regs, apsr = initial_state(rng)
    rn = (word >> 16) & 0xF
    if kind == "mem" and rn != 15:
        if rng.random() < 0.85:
            # Word aligned and in the sandbox, so the access is one both
            # oracles make rather than a fault that ends their run.
            regs[rn] = SANDBOX + 0x2000 + 4 * rng.randrange(0x1000)
        if regs[rn] & 3:
            return None
    singles = [fp_fill(i) for i in range(32)]
    d = _single(word, 12, 22)
    n = _single(word, 16, 7)
    m = _single(word, 0, 5)
    if kind == "dp3":
        for index in (d, n, m):
            singles[index] = _fp_value(rng)
    elif kind in ("dp2", "zero"):
        singles[d] = _fp_value(rng)
        if kind == "dp2":
            singles[m] = _fp_value(rng)
    elif kind == "int":
        singles[m] = _int_value(rng)
    elif kind == "half":
        singles[m] = rng.getrandbits(32)
    fpscr = (rng.getrandbits(4) << 28) | (rng.getrandbits(8) & 0x9F)
    if rng.random() < 0.2:
        fpscr |= rng.getrandbits(32) & 0x07C00000
    code = struct.pack("<HH", word >> 16, word & 0xFFFF)
    return name, code, regs, apsr, singles, fpscr


#: Kept cases per form. Lower than `PER_MNEMONIC` because each carries its
#: operands, and there are more forms than the decoder has FP mnemonics.
FP_PER_FORM = 40


def generate_fp(attempts: int = 60_000, per_form: int = FP_PER_FORM,
                seed: int = SEED) -> tuple[list[dict], dict]:
    rng = random.Random(seed)
    uni, ice = UnicornM4(), IcicleM4()
    sandbox = sandbox_image()
    kept: list[dict] = []
    per: collections.Counter[str] = collections.Counter()
    tried: collections.Counter[str] = collections.Counter()
    why: collections.Counter[str] = collections.Counter()
    why_by: dict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter)
    for _ in range(attempts):
        drawn = random_fp_case(rng)
        if drawn is None:
            continue
        name, code, regs, apsr, singles, fpscr = drawn
        if per[name] >= per_form:
            continue
        tried[name] += 1
        theirs = uni.run(code, regs, apsr, 1, sandbox, to_end=False,
                         fp=(singles, fpscr))
        ours = ice.run(code, regs, apsr, 1, sandbox, fp=(singles, fpscr))
        reason = None
        if theirs is None or ours is None:
            reason = "faulted in " + ("both" if theirs is ours else
                                      "unicorn" if theirs is None else "icicle")
        elif (theirs["regs"], theirs["apsr"], theirs["sandbox"], theirs["s"],
              theirs["fpscr"] & FP_COMPARED) != (
                ours["regs"], ours["apsr"], ours["sandbox"], ours["s"],
                ours["fpscr"] & FP_COMPARED):
            reason = "disagreed"
        if reason is not None:
            why[reason] += 1
            why_by[name][reason] += 1
            continue
        per[name] += 1
        fill = [fp_fill(i) for i in range(32)]
        kept.append({
            "text": name,
            "code": code.hex(),
            "regs": regs,
            "apsr": apsr,
            # Only what differs from `fp_fill`, as `[index, value]`, so a case
            # carries its operands and not thirty-two numbers.
            "s": [[i, v] for i, v in enumerate(singles) if v != fill[i]],
            "fpscr": fpscr,
            "expect": {
                "regs": theirs["regs"],
                "apsr": theirs["apsr"],
                "writes": writes(sandbox, theirs["sandbox"]),
                "s": [[i, v] for i, v in enumerate(theirs["s"]) if v != singles[i]],
                "fpscr": theirs["fpscr"] & FP_COMPARED,
            },
        })
    stats = {"kept": dict(per), "tried": dict(tried), "dropped": dict(why),
             "dropped_by": {k: dict(v) for k, v in why_by.items()}}
    return kept, stats


# The PC-relative VLDR has a draw of its own and a seed of its own, because
# the one above gives it no chance of agreement: `generate_fp`'s cases are as
# they were with or without it.


def draw_fp_literal(rng: random.Random) -> tuple:
    """`VLDR Sd|Dd, [PC, #+/-imm8*4]` at a halfword-aligned start in the page.

    Halfword-aligned, because `Align(PC, 4)` differs from `PC` only at a start
    two bytes past a word, and that is the half of the arithmetic the one
    hand-written case (`test_vldr_literal_reads_from_the_aligned_pc`, at a
    word-aligned PC) cannot reach. Both signs, since U picks add or subtract
    from the aligned PC. The target is whatever `code_page` holds there; one
    that falls off the page faults in both oracles and the case is dropped.
    """
    up, double = rng.getrandbits(1), rng.getrandbits(1)
    d_bit, vd, imm8 = rng.getrandbits(1), rng.randrange(16), rng.randrange(256)
    word = (0xED1F0A00 | up << 23 | d_bit << 22 | vd << 12 | imm8
            | (0x100 if double else 0))
    name = f"vldr.{64 if double else 32} pc{'+' if up else '-'}"
    regs, apsr = initial_state(rng)
    singles = [fp_fill(i) for i in range(32)]
    fpscr = (rng.getrandbits(4) << 28) | (rng.getrandbits(8) & 0x9F)
    code = struct.pack("<HH", word >> 16, word & 0xFFFF)
    return name, code, regs, apsr, singles, fpscr, _anywhere(rng, len(code))


def generate_fp_literal(attempts: int = 4_000, per_form: int = FP_PER_FORM,
                        seed: int = SEED) -> tuple[list[dict], dict]:
    """The PC-relative VLDR cases both oracles agree on, with their `at`.

    Each runs with the readable code page of `code_page`, as the groups do
    (OH-272); a case carries `at` so the test rebuilds that page and not the
    one-instruction page the other FP cases run in. They are appended after
    `generate_fp`'s, which are not moved.
    """
    rng = random.Random(f"{seed}:fp_literal")
    uni, ice = UnicornM4(), IcicleM4()
    sandbox = sandbox_image()
    kept: list[dict] = []
    per: collections.Counter[str] = collections.Counter()
    why: collections.Counter[str] = collections.Counter()
    why_by: dict[str, collections.Counter[str]] = collections.defaultdict(
        collections.Counter)
    tried: collections.Counter[str] = collections.Counter()
    for _ in range(attempts):
        name, code, regs, apsr, singles, fpscr, at = draw_fp_literal(rng)
        if per[name] >= per_form:
            continue
        tried[name] += 1
        regs[15] = at
        page = code_page(code, at)
        theirs = uni.run(code, regs, apsr, 1, sandbox, to_end=False,
                         page=page, fp=(singles, fpscr))
        ours = ice.run(code, regs, apsr, 1, sandbox, page=page,
                       fp=(singles, fpscr))
        reason = None
        if theirs is None or ours is None:
            reason = "faulted in " + ("both" if theirs is ours else
                                      "unicorn" if theirs is None else "icicle")
        elif (theirs["regs"], theirs["apsr"], theirs["sandbox"], theirs["s"],
              theirs["fpscr"] & FP_COMPARED) != (
                ours["regs"], ours["apsr"], ours["sandbox"], ours["s"],
                ours["fpscr"] & FP_COMPARED):
            reason = "disagreed"
        if reason is not None:
            why[reason] += 1
            why_by[name][reason] += 1
            continue
        per[name] += 1
        kept.append({
            "text": name,
            "code": code.hex(),
            "at": at,
            "regs": regs,
            "apsr": apsr,
            "s": [],
            "fpscr": fpscr,
            "expect": {
                "regs": theirs["regs"],
                "apsr": theirs["apsr"],
                "writes": writes(sandbox, theirs["sandbox"]),
                "s": [[i, v] for i, v in enumerate(theirs["s"]) if v != singles[i]],
                "fpscr": theirs["fpscr"] & FP_COMPARED,
            },
        })
    stats = {"kept": dict(per), "tried": dict(tried), "dropped": dict(why),
             "dropped_by": {k: dict(v) for k, v in why_by.items()}}
    return kept, stats


# --- the groups OH-64 refused (OH-272) ------------------------------------
#
# Each group is vectored by a draw of its own rather than by `generate`'s,
# for two reasons. The decoder named none of their wide forms when the groups
# were made, so a uniform draw never reached them, and each draw below builds
# its encodings from the Armv7-M ARM's field layout and writes its own text. It
# names them since OH-285, and `_named` keeps out those `generate` would draw.
# And some need what `generate`'s layout forbids: a code page that can be read,
# a start that is not the page's first byte.
#
# They go to their own fixture, `groups.json.gz`, so adding a group leaves
# `vectors.json.gz` alone, and each group draws from its own seed, so adding
# one leaves every other group's cases as they were too.


def code_byte(address: int) -> int:
    """What the code page holds around a group's instruction. Imported by the
    test. Not `sandbox_byte`, so a load from the wrong page cannot pass."""
    return ((address * 0x85EBCA77) >> 11) & 0xFF


def code_page(code: bytes, at: int) -> bytes:
    """The whole code page for a group case: `code` at `at`, `code_byte` around it."""
    page = bytearray(code_byte(CODE + i) for i in range(CODE_SIZE))
    page[at - CODE:at - CODE + len(code)] = code
    return bytes(page)


def _anywhere(rng: random.Random, length: int) -> int:
    """A halfword-aligned start inside the code page with room for `length`."""
    return CODE + 2 * rng.randrange((CODE_SIZE - length) // 2)


def _signed(up: int, offset: int) -> str:
    return f"#{'' if up else '-'}{offset}"


#: `LDR<size> Rt, [PC, #+/-imm12]`, T2 of each, by its first halfword with U
#: clear. U is bit 7 of that halfword.
LITERAL_LOADS = {"ldr.w": 0xF85F, "ldrb.w": 0xF81F, "ldrh.w": 0xF83F,
                 "ldrsb.w": 0xF91F, "ldrsh.w": 0xF93F}


def draw_literal(rng: random.Random) -> tuple | None:
    """A PC-relative load or ADR, narrow or wide, anywhere in the code page.

    Anywhere, because both halves of the arithmetic matter: `Align(PC, 4)`
    differs from `PC` only at a start two bytes past a word, and a negative
    offset can only land inside the page from a start well into it. Rt = PC
    is kept in the byte and halfword forms, where it is a preload hint and
    not a load, and in the word form, where it is a branch; the oracles
    decide what each does.
    """
    kind = rng.randrange(8)
    if kind == 0:
        rt, imm8 = rng.randrange(8), rng.randrange(256)
        code = struct.pack("<H", 0x4800 | rt << 8 | imm8)
        text, form = f"ldr r{rt}, [pc, #{4 * imm8}]", "ldr"
    elif kind == 1:
        rd, imm8 = rng.randrange(8), rng.randrange(256)
        code = struct.pack("<H", 0xA000 | rd << 8 | imm8)
        text, form = f"adr r{rd}, #{4 * imm8}", "adr"
    elif kind == 2:
        up, rt, rt2 = rng.getrandbits(1), rng.randrange(15), rng.randrange(15)
        if rt == rt2:
            return None    # UNPREDICTABLE
        imm8 = rng.randrange(256)
        code = struct.pack("<HH", 0xE95F | up << 7, rt << 12 | rt2 << 8 | imm8)
        text, form = f"ldrd r{rt}, r{rt2}, [pc, {_signed(up, 4 * imm8)}]", "ldrd"
    elif kind == 3:
        sub, rd = rng.getrandbits(1), rng.randrange(15)
        if rd == 13:
            return None    # UNPREDICTABLE
        imm12 = rng.randrange(4096)
        hw1 = (0xF2AF if sub else 0xF20F) | (imm12 >> 11) << 10
        hw2 = ((imm12 >> 8) & 7) << 12 | rd << 8 | (imm12 & 0xFF)
        code = struct.pack("<HH", hw1, hw2)
        text, form = f"adr.w r{rd}, {_signed(not sub, imm12)}", "adr.w"
    else:
        name = rng.choice(sorted(LITERAL_LOADS))
        up, rt, imm12 = rng.getrandbits(1), rng.randrange(16), rng.randrange(4096)
        code = struct.pack("<HH", LITERAL_LOADS[name] | up << 7, rt << 12 | imm12)
        text, form = f"{name} r{rt}, [pc, {_signed(up, imm12)}]", name
        if rt == 15:
            form = {"ldr.w": "ldr.w pc", "ldrb.w": "pld", "ldrsb.w": "pli"}.get(
                name, name + " pc (hint)")
            text = text.replace("r15", "pc")
    return code, text, form, _anywhere(rng, len(code))


def draw_table(rng: random.Random) -> tuple | None:
    """`TBB [Rn, Rm]` or `TBH [Rn, Rm, LSL #1]`, with the table either after
    the instruction (Rn = PC, which is how GCC lays out a switch) or in the
    sandbox. The index is drawn small enough that the entry is mapped; the
    entry itself is whatever the page holds there, so the target is anywhere
    up to 510 bytes, or 128 KB, on -- the oracles decide where."""
    half = rng.getrandbits(1)
    rm = rng.choice([r for r in range(15) if r != 13])
    index = rng.randrange(256)
    width = 2 if half else 1
    if rng.getrandbits(1):
        rn, base = 15, None
        at = CODE + 2 * rng.randrange((CODE_SIZE - 4 - 256 * width) // 2)
    else:
        rn = rng.choice([r for r in range(15) if r not in (13, rm)])
        base = SANDBOX + rng.randrange(SANDBOX_SIZE - 256 * width)
        at = _anywhere(rng, 4)
    name = "tbh" if half else "tbb"
    code = struct.pack("<HH", 0xE8D0 | rn, 0xF000 | half << 4 | rm)
    where = "pc" if rn == 15 else f"r{rn}"
    text = f"{name} [{where}, r{rm}{', lsl #1' if half else ''}]"
    regs = {rm: index} if base is None else {rm: index, rn: base}
    return code, text, f"{name} [{'pc' if rn == 15 else 'rn'}]", at, {"regs": regs}


#: `CLREX`, which starts every exclusive case so each one opens on a clear
#: monitor whatever ran before it.
CLREX = struct.pack("<HH", 0xF3BF, 0x8F2F)

#: The exclusives' suffix by size in bytes.
EXCLUSIVE_SIZES = {1: "b", 2: "h", 4: ""}


def _ldrex(size: int, rt: int, rn: int, imm8: int) -> bytes:
    if size == 4:
        return struct.pack("<HH", 0xE850 | rn, rt << 12 | 0xF00 | imm8)
    return struct.pack("<HH", 0xE8D0 | rn, rt << 12 | 0xF0F | (0x40 if size == 1 else 0x50))


def _strex(size: int, rd: int, rt: int, rn: int, imm8: int) -> bytes:
    if size == 4:
        return struct.pack("<HH", 0xE840 | rn, rt << 12 | rd << 8 | imm8)
    return struct.pack("<HH", 0xE8C0 | rn, rt << 12 | 0xF00 | (0x40 if size == 1 else 0x50) | rd)


def draw_exclusive(rng: random.Random) -> tuple | None:
    """A short run on the exclusive monitor, after a `CLREX` that clears it.

    Four shapes at each size: an `LDREX` alone; a `STREX` with nothing marked,
    which fails and writes nothing; an `LDREX` and a `STREX` to what it
    marked, which succeeds; and the same pair with a `CLREX` between, which
    fails. A `STREX` to anything other than what was marked is not drawn:
    its outcome is IMPLEMENTATION DEFINED, or UNPREDICTABLE at another size,
    and the core refuses it rather than pick.
    """
    size = rng.choice(sorted(EXCLUSIVE_SIZES))
    suffix = EXCLUSIVE_SIZES[size]
    rn, rt, rd, loaded = rng.sample([r for r in range(15) if r != 13], 4)
    imm8 = rng.randrange(256) if size == 4 else 0
    base = SANDBOX + size * rng.randrange((SANDBOX_SIZE - 4 * imm8 - 4) // size)
    load = _ldrex(size, loaded, rn, imm8)
    store = _strex(size, rd, rt, rn, imm8)
    shape = rng.randrange(4)
    if shape == 0:
        code, form = CLREX + load, f"ldrex{suffix}"
    elif shape == 1:
        code, form = CLREX + store, f"strex{suffix} (nothing marked)"
    elif shape == 2:
        code, form = CLREX + load + store, f"ldrex{suffix}; strex{suffix}"
    else:
        code, form = CLREX + load + CLREX + store, f"ldrex{suffix}; clrex; strex{suffix}"
    offset = f", #{4 * imm8}" if imm8 else ""
    text = form.replace(f"ldrex{suffix}", f"ldrex{suffix} r{loaded}, [r{rn}{offset}]").replace(
        f"strex{suffix}", f"strex{suffix} r{rd}, r{rt}, [r{rn}{offset}]", 1)
    text = "clrex; " + text
    return (code, text, form, _anywhere(rng, len(code)),
            {"steps": len(code) // 4, "regs": {rn: base}})


#: Bits of xPSR a group case compares: N Z C V Q and GE[3:0].
GROUP_PSR = 0xF80F0000

#: What `MRS` and `MSR` name by SYSm, of what the core runs.
SYSM = {0: "apsr", 1: "iapsr", 2: "eapsr", 3: "xpsr", 5: "ipsr", 6: "epsr",
        7: "iepsr", 16: "primask"}

#: `MSR`'s mask field by the suffix that names it.
MSR_MASKS = {2: "_nzcvq", 1: "_g", 3: "_nzcvqg"}

#: Every form `draw_system` draws, each as its first halfword and the fixed
#: bits of its second, so each is drawn equally often whatever its operands.
SYSTEM_FORMS = {
    **{name: (0xF3BF, 0x8F00 | op << 4) for name, op in
       (("dsb", 4), ("dmb", 5), ("isb", 6))},
    "nop.w": (0xF3AF, 0x8000),
    **{f"mrs {reg}": (0xF3EF, 0x8000 | sysm) for sysm, reg in SYSM.items()},
    **{f"msr {reg}{MSR_MASKS[mask] if sysm < 4 else ''}":
       (0xF380, 0x8000 | mask << 10 | sysm)
       for sysm, reg in SYSM.items()
       for mask in (MSR_MASKS if sysm < 4 else (2,))},
}


def draw_system(rng: random.Random) -> tuple | None:
    """One of the miscellaneous-control group: a barrier with any option,
    `NOP.W`, or `MRS` or `MSR` on xPSR or PRIMASK, from a PSR whose Q and GE
    are drawn too, since `MRS APSR` reads them and `MSR` writes them.

    The forms only one oracle runs are drawn all the same, so `parted` says
    which: icicle has no IPSR, no PRIMASK, and keeps only some bits of an
    `MSR APSR`. The architecture decides those, and the hand tests hold its
    answer.
    """
    form = rng.choice(sorted(SYSTEM_FORMS))
    hw1, hw2 = SYSTEM_FORMS[form]
    regs: dict[int, int] = {}
    if form in ("dsb", "dmb", "isb"):
        option = rng.randrange(16)
        hw2 |= option
        text = f"{form} #{option}"
    elif form.startswith("mrs"):
        rd = rng.choice([r for r in range(15) if r != 13])
        hw2 |= rd << 8
        text = f"mrs r{rd}, {form[4:]}"
    elif form.startswith("msr"):
        rn = rng.choice([r for r in range(15) if r != 13])
        hw1 |= rn
        text = f"msr {form[4:]}, r{rn}"
        regs[rn] = rng.getrandbits(32)
    else:
        text = form
    return (struct.pack("<HH", hw1, hw2), text, form, _anywhere(rng, 4),
            {"regs": regs, "apsr": rng.getrandbits(32) & GROUP_PSR})


#: The parallel additions and subtractions, by prefix: hw2[6:4].
PARALLEL_FLAVOURS = {"s": 0, "q": 1, "sh": 2, "u": 4, "uq": 5, "uh": 6}

#: ... and by operation: hw1[6:4].
PARALLEL_OPS = {"add8": 0, "add16": 1, "asx": 2, "sub8": 4, "sub16": 5, "sax": 6}

#: The halfword and word multiplies, A5.3.17, as op1 and hw2[5:4]; Ra = PC
#: is the form without an accumulator.
DSP_MULTIPLIES = {
    **{f"smla{x}{y}": (1, n << 1 | m) for n, x in enumerate("bt")
       for m, y in enumerate("bt")},
    "smlad": (2, 0), "smladx": (2, 1), "smlawb": (3, 0), "smlawt": (3, 1),
    "smlsd": (4, 0), "smlsdx": (4, 1), "smmla": (5, 0), "smmlar": (5, 1),
    "smmls": (6, 0), "smmlsr": (6, 1), "usada8": (7, 0),
}

#: ... and each one's form with no accumulator, by the name that has one.
#: `SMMLS` has none.
DSP_PRODUCTS = {
    "smlabb": "smulbb", "smlabt": "smulbt", "smlatb": "smultb", "smlatt": "smultt",
    "smlad": "smuad", "smladx": "smuadx", "smlawb": "smulwb", "smlawt": "smulwt",
    "smlsd": "smusd", "smlsdx": "smusdx", "smmla": "smmul", "smmlar": "smmulr",
    "usada8": "usad8",
}

#: The long multiplies Armv7E-M adds, A5.3.18, as op1 and hw2[7:4].
DSP_LONG = {
    **{f"smlal{x}{y}": (4, 0b1000 | n << 1 | m) for n, x in enumerate("bt")
       for m, y in enumerate("bt")},
    "smlald": (4, 0b1100), "smlaldx": (4, 0b1101),
    "smlsld": (5, 0b1100), "smlsldx": (5, 0b1101), "umaal": (6, 0b0110),
}

#: Every DSP form, each with its two halfwords' fixed bits and the order its
#: operand fields are written in: Rd, Rn, Rm and, for some, Ra or a second
#: destination.
DSP_FORMS: dict[str, tuple[int, int, str]] = {
    **{prefix + op: (0xFA80 | code << 4, 0xF000 | flavour << 4, "dnm")
       for prefix, flavour in PARALLEL_FLAVOURS.items()
       for op, code in PARALLEL_OPS.items()},
    **{name: (0xFA80, 0xF080 | kind << 4, "dmn")
       for kind, name in enumerate(("qadd", "qdadd", "qsub", "qdsub"))},
    "sel": (0xFAA0, 0xF080, "dnm"),
    "ssat": (0xF300, 0x0000, "sat"), "usat": (0xF380, 0x0000, "sat"),
    "ssat16": (0xF320, 0x0000, "sat16"), "usat16": (0xF3A0, 0x0000, "sat16"),
    "pkhbt": (0xEAC0, 0x0000, "pkh"), "pkhtb": (0xEAC0, 0x0020, "pkh"),
    **{name: (0xFB00 | op << 4, kind << 4, "dnma")
       for name, (op, kind) in DSP_MULTIPLIES.items()},
    **{DSP_PRODUCTS[name]: (0xFB00 | op << 4, 0xF000 | kind << 4, "dnm")
       for name, (op, kind) in DSP_MULTIPLIES.items() if name in DSP_PRODUCTS},
    **{name: (0xFB80 | op << 4, kind << 4, "lhnm")
       for name, (op, kind) in DSP_LONG.items()},
}

# All of them, from the table the `dsp` group draws by, and not the ones the
# decoder happened to name: a hand list of four was, so when the decoder learnt
# the rest (OH-285) `generate` drew them and the fixture stopped coming out of
# this file (OH-552).
UNVECTORED.update({m: "the dsp group draws it, from a PSR that holds Q and GE, "
                      "which the random PSR never does" for m in DSP_FORMS})

#: Operands that make a saturating or overflowing form do so, drawn a third
#: of the time beside uniform words.
EDGES = (0, 1, 0x7FFF, 0x8000, 0x7FFF7FFF, 0x80008000, 0x7F7F7F7F,
         0x80808080, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF)


def draw_dsp(rng: random.Random) -> tuple | None:
    """One instruction of the DSP extension, from a PSR whose Q and GE are
    drawn too: `SEL` reads GE, the S and U forms write it, and the saturating
    forms set Q, which is sticky, so a case starting with Q set shows a form
    that must not clear it.

    Icicle faults on the Q-prefixed SIMD forms, `QADD` and its kin, `SMLAW`
    and `USAD8`, and saturates `SSAT` and `USAT` wrongly; `parted` keeps the
    record and the hand tests the architecture's answer.
    """
    form = rng.choice(sorted(DSP_FORMS))
    hw1, hw2, layout = DSP_FORMS[form]
    usable = [r for r in range(15) if r != 13]
    regs: dict[int, int] = {}

    def value() -> int:
        return rng.choice(EDGES) if rng.randrange(3) == 0 else rng.getrandbits(32)

    if layout in ("sat", "sat16", "pkh"):
        rd, rn = rng.choice(usable), rng.choice(usable)
        hw1 |= rn
        hw2 |= rd << 8
        regs[rn] = value()
        if layout == "sat":
            shift_right = rng.randrange(2)
            amount = rng.randrange(1 if shift_right else 0, 32)
            sat = rng.randrange(32)
            hw1 |= shift_right << 5
            hw2 |= (amount >> 2) << 12 | (amount & 3) << 6 | sat
            width = sat if form == "usat" else sat + 1
            shift = f", {'asr' if shift_right else 'lsl'} #{amount}" if amount else ""
            text = f"{form} r{rd}, #{width}, r{rn}{shift}"
        elif layout == "sat16":
            sat = rng.randrange(16)
            hw2 |= sat
            text = f"{form} r{rd}, #{sat if form == 'usat16' else sat + 1}, r{rn}"
        else:
            rm = rng.choice(usable)
            amount = rng.randrange(32)
            hw2 |= (amount >> 2) << 12 | (amount & 3) << 6 | rm
            regs[rm] = value()
            shift = f"lsl #{amount}" if form == "pkhbt" else f"asr #{amount or 32}"
            text = f"{form} r{rd}, r{rn}, r{rm}, {shift}"
    elif layout == "lhnm":
        low, high = rng.sample(usable, 2)
        rn, rm = rng.choice(usable), rng.choice(usable)
        hw1 |= rn
        hw2 |= low << 12 | high << 8 | rm
        for r in (low, high, rn, rm):
            regs[r] = value()
        text = f"{form} r{low}, r{high}, r{rn}, r{rm}"
    else:
        rd, rn, rm = (rng.choice(usable) for _ in range(3))
        hw1 |= rn
        hw2 |= rd << 8 | rm
        for r in (rn, rm):
            regs[r] = value()
        first, second = (rm, rn) if layout == "dmn" else (rn, rm)
        text = f"{form} r{rd}, r{first}, r{second}"
        if layout == "dnma":
            ra = rng.choice(usable)
            hw2 |= ra << 12
            regs[ra] = value()
            text += f", r{ra}"
    return (struct.pack("<HH", hw1, hw2), text, form, _anywhere(rng, 4),
            {"regs": regs, "apsr": rng.getrandbits(32) & GROUP_PSR})


#: Each group: its draw, and how many cases each form keeps. The DSP group
#: keeps a third as many per form, having more forms than the rest together.
GROUPS: dict[str, tuple] = {
    "literal": (draw_literal, PER_MNEMONIC),
    "table": (draw_table, PER_MNEMONIC),
    "exclusive": (draw_exclusive, PER_MNEMONIC),
    "system": (draw_system, PER_MNEMONIC),
    "dsp": (draw_dsp, PER_MNEMONIC // 3),
}


def _differs(theirs: dict, ours: dict) -> dict:
    """Where two oracles' answers to one case part, compactly."""
    out: dict = {}
    for index, (u, i) in enumerate(zip(theirs["regs"], ours["regs"])):
        if u != i:
            out[f"r{index}"] = [u, i]
    upsr = theirs["apsr"] | theirs["unmodelled"]
    ipsr = ours["apsr"] | ours["unmodelled"]
    if upsr != ipsr:
        out["psr"] = [upsr, ipsr]
    if theirs["sandbox"] != ours["sandbox"]:
        out["sandbox"] = [writes(sandbox_image(), theirs["sandbox"]),
                          writes(sandbox_image(), ours["sandbox"])]
    return out


def generate_group(name: str, attempts: int = 20_000) -> dict:
    """One group's cases, and a record of where the two oracles parted.

    The record is the point as much as the cases: a form the oracles never
    agree on is one the vectors cannot hold, and `parted` says so with the
    first case each disagreement was seen on, both answers beside it, so the
    next person can see which emulator is wrong without rerunning anything.
    """
    draw, cap = GROUPS[name]
    rng = random.Random(f"{SEED}:{name}")
    uni, ice = UnicornM4(), IcicleM4()
    sandbox = sandbox_image()
    cases: list[dict] = []
    kept: collections.Counter[str] = collections.Counter()
    parted: dict[str, dict] = {}
    for _ in range(attempts):
        drawn = draw(rng)
        if drawn is None:
            continue
        code, text, form, at = drawn[:4]
        setup = drawn[4] if len(drawn) > 4 else {}
        steps = setup.get("steps", 1)
        if kept[form] >= cap:
            continue
        regs, apsr = initial_state(rng)
        apsr = setup.get("apsr", apsr)
        for index, value in setup.get("regs", {}).items():
            regs[index] = value
        regs[15] = at
        page = code_page(code, at)
        theirs = uni.run(code, regs, apsr, steps, sandbox, to_end=False, page=page)
        ours = ice.run(code, regs, apsr, steps, sandbox, page=page)
        if theirs is None or ours is None:
            reason = "faulted in " + ("both" if theirs is ours else
                                      "unicorn" if theirs is None else "icicle")
            detail = None
        else:
            detail = _differs(theirs, ours)
            reason = "disagreed" if detail else None
        if reason is not None:
            seen = parted.setdefault(form, {})
            seen[reason] = seen.get(reason, 0) + 1
            if detail and "first" not in seen:
                seen["first"] = {"text": text, "code": code.hex(), "at": at,
                                 "regs": regs, "apsr": apsr,
                                 "unicorn, icicle": detail}
            continue
        kept[form] += 1
        cases.append({
            "text": text, "code": code.hex(), "at": at, "steps": steps,
            "regs": regs, "apsr": apsr,
            "expect": {
                "regs": theirs["regs"],
                "apsr": (theirs["apsr"] | theirs["unmodelled"]) & GROUP_PSR,
                "writes": writes(sandbox, theirs["sandbox"]),
            },
        })
    return {"cases": cases, "kept": dict(kept), "parted": parted}


# --- lockstep traces of whole images --------------------------------------


def lockstep(image: bytes, load: int, entry: int, sp: int,
             regions: list[tuple[int, int]], budget: int,
             fp: bool = False) -> list[list[int]]:
    """Run a whole image in both oracles and return the agreed states.

    Each state is `r0..r15` then the flags, after one more instruction than
    the last; with `fp`, then S0-S31 and FPSCR masked to `FP_COMPARED`, as
    the vectors compare it. icicle supplies every state; Unicorn is stepped
    alongside and must agree wherever its step boundaries fall, which is
    everywhere except directly after an `IT` (see the module docstring). Any disagreement is a
    hard stop rather than a dropped case: a trace is one program, and one
    wrong step makes the rest of it meaningless.

    The run ends at `budget` or at the first instruction that branches to
    itself, which is where a bare-metal `for (;;) {}` parks.
    """
    import icicle
    import unicorn
    from unicorn import arm_const as a

    uc = unicorn.Uc(unicorn.UC_ARCH_ARM, unicorn.UC_MODE_THUMB | unicorn.UC_MODE_MCLASS)
    uc.ctl_set_cpu_model(a.UC_CPU_ARM_CORTEX_M4)
    ic = icicle.Icicle("thumbv7em", jit=False)
    for base, size in regions:
        uc.mem_map(base, size, unicorn.UC_PROT_ALL)
        ic.mem_map(base, size, icicle.MemoryProtection.ExecuteReadWrite)
    if fp:
        # An FP image opens the CPACR gate itself, as `SystemInit` does. Both
        # oracles start with the gate open and neither reads it from memory,
        # so the store only needs somewhere to land; the core here is the one
        # that begins shut and is held to opening it.
        uc.mem_map(0xE000E000, 0x1000, unicorn.UC_PROT_READ | unicorn.UC_PROT_WRITE)
        ic.mem_map(0xE000E000, 0x1000, icicle.MemoryProtection.ReadWrite)
    uc.mem_write(load, image)
    ic.mem_write(load, image)
    uregs = [getattr(a, f"UC_ARM_REG_R{i}") for i in range(13)] + [
        a.UC_ARM_REG_SP, a.UC_ARM_REG_LR, a.UC_ARM_REG_PC]
    inames = [f"r{i}" for i in range(13)] + ["sp", "lr", "pc"]
    start = [0] * 13 + [sp, 0, entry & ~1]
    for reg, value in zip(uregs, start, strict=True):
        uc.reg_write(reg, value)
    uc.reg_write(a.UC_ARM_REG_XPSR, 1 << 24)
    for name, value in zip(inames, start, strict=True):
        ic.reg_write(name, value)

    def ice_state() -> list[int]:
        flags = 0
        for name, bit in IcicleM4.FLAGS:
            flags |= (ic.reg_read(name) & 1) << bit
        out = [ic.reg_read(n) & 0xFFFFFFFF for n in inames] + [flags]
        if fp:
            out += [ic.reg_read(f"s{i}") & 0xFFFFFFFF for i in range(32)]
            out.append(ic.reg_read("fpscr") & FP_COMPARED)
        return out

    def uni_state() -> list[int]:
        out = [uc.reg_read(r) & 0xFFFFFFFF for r in uregs]
        out[15] &= ~1
        out.append(uc.reg_read(a.UC_ARM_REG_XPSR) & 0xF0000000)
        if fp:
            out += [uc.reg_read(getattr(a, f"UC_ARM_REG_S{i}")) & 0xFFFFFFFF
                    for i in range(32)]
            out.append(uc.reg_read(a.UC_ARM_REG_FPSCR) & FP_COMPARED)
        return out

    trace: list[list[int]] = []
    while len(trace) < budget:
        pc = uc.reg_read(a.UC_ARM_REG_PC) & ~1
        uc.emu_start(pc | 1, 0xFFFFFFFE, count=1)
        want = uni_state()
        # Up to five: Unicorn can run an IT and all four instructions it
        # covers as one step, as it does on the probe's `itte ls`.
        for _ in range(5):
            if ic.step(1) != icicle.RunStatus.InstructionLimit:
                raise RuntimeError(f"icicle stopped at 0x{ice_state()[15]:08x}")
            state = ice_state()
            trace.append(state)
            if state[15] == want[15]:
                break
        if state != want:
            raise RuntimeError(
                f"the oracles disagree after step {len(trace)}:\n"
                f"  unicorn {[hex(v) for v in want]}\n"
                f"  icicle  {[hex(v) for v in state]}"
            )
        if want[15] == pc:
            break
    return trace


#: Where the probe's `_start` is; see `image_traces`.
PROBE_ENTRY = 0x10128


def image_traces() -> dict[str, dict]:
    """The probe, the hard-float probe and the nRF52840 blink, each as a
    lockstep trace."""
    out = {}
    probe = (OUT / "probe.bin").read_bytes()
    # `_start` is the probe's LAST function, not its first: `probe.ld` keeps
    # `.text.start` first, and GCC puts `_start` in plain `.text` without
    # `-ffunction-sections`. The binary carries no symbols, so the address is
    # pinned here and checked: it must be the `push` that opens a function.
    # A rebuild that moved it fails here rather than tracing from the middle
    # of `accumulate`.
    entry = PROBE_ENTRY - 0x10000
    if probe[entry + 1] != 0xB5:
        raise RuntimeError(f"no push at the probe's _start, 0x{PROBE_ENTRY:x}")
    out["probe"] = {
        "image": "tests/cortexm0/m4/probe.bin", "load": 0x10000, "entry": PROBE_ENTRY,
        "sp": 0x20010000,
        "regions": [[0x10000, 0x10000], [0x20000000, 0x10000],
                    [0x50000000, 0x1000]],
        "trace": lockstep(probe, 0x10000, PROBE_ENTRY, 0x20010000,
                          [(0x10000, 0x10000), (0x20000000, 0x10000),
                           (0x50000000, 0x1000)], 20_000),
    }
    # The hard-float counterpart. `_start` is its first byte; see `fprobe.c`.
    out["fprobe"] = {
        "image": "tests/cortexm0/m4/fprobe.bin", "load": 0x10000, "entry": 0x10000,
        "sp": 0x20010000, "fp": True,
        "regions": [[0x10000, 0x10000], [0x20000000, 0x10000]],
        "trace": lockstep((OUT / "fprobe.bin").read_bytes(), 0x10000, 0x10000,
                          0x20010000, [(0x10000, 0x10000), (0x20000000, 0x10000)],
                          20_000, fp=True),
    }
    blink = BLINK.read_bytes()
    sp, entry = struct.unpack_from("<II", blink)
    out["blink"] = {
        "image": BLINK.relative_to(REPO).as_posix(), "load": 0, "entry": entry & ~1, "sp": sp,
        "regions": [[0, 0x10000], [0x20000000, 0x40000], [0x50000000, 0x1000]],
        "trace": lockstep(blink, 0, entry, sp,
                          [(0, 0x10000), (0x20000000, 0x40000),
                           (0x50000000, 0x1000)], 4_000),
    }
    return out


def versions() -> dict[str, str]:
    import importlib.metadata as metadata

    return {"unicorn": metadata.version("unicorn"),
            "icicle-emu": metadata.version("icicle-emu")}


def _dump(path: pathlib.Path, payload: object) -> None:
    # A regeneration that changed nothing shows no diff because the file is left
    # alone when its decompressed JSON is unchanged, not because the compressor
    # repeats itself: deflate's bytes differ from one zlib build to the next.
    wrote = fixture_gz.dump(path, payload)
    print(f"{'wrote' if wrote else 'unchanged'} {path}")


def _report(stats: dict, survey: bool) -> None:
    width = max(len(k) for k in stats["tried"]) if stats["tried"] else 4
    for key in sorted(stats["tried"]):
        lost = stats["dropped_by"].get(key, {})
        print(f"  {key:<{width}}  kept {stats['kept'].get(key, 0):>4}"
              f" of {stats['tried'][key]:>5}"
              + (f"  {lost}" if lost and survey else ""))
    print(f"kept {sum(stats['kept'].values())} cases; dropped {stats['dropped']}")


#: What `--only` can name, in the order a full run writes them.
OUTPUTS = ("vectors", "fp_vectors", "traces", "groups")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--survey", action="store_true",
                        help="print per-mnemonic agreement and write nothing")
    parser.add_argument("--attempts", type=int, default=ATTEMPTS)
    parser.add_argument("--only", choices=OUTPUTS, action="append",
                        help="regenerate just this fixture (repeatable)")
    args = parser.parse_args(argv)
    header = {"generator": "tools/m4_oracle.py", "seed": SEED,
              "oracles": versions(),
              "layout": {"code": CODE, "code_size": CODE_SIZE,
                         "sandbox": SANDBOX, "sandbox_size": SANDBOX_SIZE}}
    only = args.only or list(OUTPUTS)

    if "vectors" in only:
        cases, stats = generate(args.attempts)
        _report(stats, args.survey)
        if not args.survey:
            _dump(OUT / "vectors.json.gz", {**header, "cases": cases})
    if "fp_vectors" in only:
        cases, stats = generate_fp()
        _report(stats, args.survey)
        literal, literal_stats = generate_fp_literal()
        _report(literal_stats, args.survey)
        cases += literal
        if not args.survey:
            _dump(OUT / "fp_vectors.json.gz", {**header, "cases": cases})
    if "traces" in only and not args.survey:
        _dump(OUT / "traces.json.gz", {**header, "images": image_traces()})
    if "groups" in only and not args.survey:
        write_groups(header)
    return 0


def write_groups(header: dict) -> None:
    """`groups.json.gz`: each group's cases, what it kept, where it parted."""
    groups = {}
    for name in GROUPS:
        groups[name] = generate_group(name)
        print(f"  {name}: kept {groups[name]['kept']}")
        for form, seen in sorted(groups[name]["parted"].items()):
            print(f"    {form}: {({k: v for k, v in seen.items() if k != 'first'})}")
    _dump(OUT / "groups.json.gz", {**header, "psr": GROUP_PSR, "groups": groups})


if __name__ == "__main__":
    raise SystemExit(main())
