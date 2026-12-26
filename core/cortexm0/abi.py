#!/usr/bin/env python3
# OpenHardware - the Python side of the Cortex-M0+ C ABI.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""ctypes binding for `core/cortexm0/abi.h`.

Three files describe one contract: `abi.h` declares it, `abi.cc` implements it,
and this mirrors it. They are kept together because the failure mode when they
drift is silent -- a field added on one side and not the other neither fails to
compile nor fails to load, it reads the wrong bytes and produces a register
value that is merely wrong.

So the binding checks two things at load: the ABI version the library reports,
and `sizeof(CortexM0Registers)` against this module's mirror.

    from core.cortexm0.abi import Cpu

    with Cpu() as cpu:
        cpu.add_region(0x20000000, 0x1000)          # a board would do this
        cpu.write_halfword(0x20000000, 0x1840)      # ADDS r0, r0, r1
        cpu.set_regs([0] * 15 + [0x20000000], apsr=0)
        cpu.step()
"""

from __future__ import annotations

import ctypes
import pathlib
import sys
import typing

try:
    from tools.build_core import BuildError, ensure_built, library_path
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
    from tools.build_core import BuildError, ensure_built, library_path

#: Must match CORTEXM0_ABI_VERSION in abi.h.
#:
#: 13 adds no function and changes no struct -- it is bumped because the
#: library's *behaviour* changed, not its shape: a core with SysTick takes
#: exceptions where the previous one ran straight on. A stale library would
#: load without complaint and then quietly never deliver a tick, which is the
#: silent mismatch this number exists to turn into a message.
#:
#: 14 adds `cortexm0_step_entry` (OH-225).
#:
#: 15 adds the profile switch and ITSTATE (OH-64): `cortexm0_set_profile`,
#: `cortexm0_profile`, `cortexm0_itstate` and `cortexm0_set_itstate`.
#:
#: 16 adds the floating-point registers and step result 3 (OH-271):
#: `CortexM0FpRegisters`, `cortexm0_fp_regs_size`, `cortexm0_get_fp` and
#: `cortexm0_set_fp`.
#:
#: 17, like 13, changes behaviour and no shape (OH-310): SVC now takes SVCall
#: where it was refused, and the NVIC, PendSV and priority arbitration exist.
#: A stale library would still refuse every SVC an RTOS issues.
#:
#: 18 adds `cortexm0_map_compare` (OH-311): a counter's compare match sets an
#: event word and pends an NVIC line.
#:
#: 19 gives `cortexm0_map_counter` a `width` (OH-323): the count wraps at it,
#: as an nRF52 RTC's 24-bit COUNTER does.
#:
#: 20 adds `cortexm0_map_input` and `cortexm0_drive_input` (OH-274): a
#: register whose read answers each pin's level, the nRF52840's GPIO IN.
#:
#: 21, like 13 and 17, changes behaviour and no shape (OH-327): a keyed AIRCR
#: reset request stops with step result 4, `RESET_REQUESTED`, where it was 2.
#: A stale library would go on reporting `NVIC_SystemReset` as a missing
#: register.
#:
#: 22, like 21, changes behaviour (OH-325): a write that sets a compare's
#: gate while its event reads 1 pends the line, as a level on the part does.
#: A stale library would leave that interrupt to the next match. And a
#: compare whose word a board maps over after attaching does nothing until
#: the word is plain again (OH-326), where a stale one set a word nothing
#: reads and pended the line anyway. It also adds `cortexm0_map_overflow`
#: (OH-328): a counter's wrap sets an event word and pends an NVIC line;
#: and `cortexm0_map_masked` (OH-316): a word with a reset value that keeps
#: only its field.
#:
#: 23 adds the system registers (OH-366): `CortexM0SystemRegisters`,
#: `cortexm0_system_regs_size`, `cortexm0_get_system` and `cortexm0_set_system`
#: -- MSP, PSP, BASEPRI, FAULTMASK and CONTROL with SPSEL, which the FP
#: struct's FPCA-only `control` could not carry.
#:
#: 24 adds `cortexm0_map_counter_tasks` (OH-324): three words that start, stop
#: and clear a counter, an nRF52 RTC's TASKS_START, TASKS_STOP and TASKS_CLEAR.
#:
#: 25 adds `cortexm0_run` (OH-681): many steps in one call.
ABI_VERSION = 25

#: Must match cortexm0::Profile. Armv6-M is what `reset` restores.
PROFILE_V6M = 0
PROFILE_V7EM = 1

#: Must match cortexm0::WriteOp. Spelled at call sites rather than numbered.
WRITE_OPS = {"store": 0, "set": 1, "clear": 2, "xor": 3}

#: Must match cortexm0::StepResult and abi.h's documented return values.
OK = 0
UNIMPLEMENTED = 1
MEMORY_FAULT = 2
USAGE_FAULT = 3
RESET_REQUESTED = 4

#: CONTROL's bits as MRS reads them; nPRIV (bit 0) is not modelled.
CONTROL_SPSEL = 1 << 1
CONTROL_FPCA = 1 << 2
#: The Coprocessor Access Control Register; CP10 and CP11 are bits 23:20.
SCB_CPACR = 0xE000ED88

#: How many halfwords a `HostFault` shows from where its step began: the
#: longest encoding either profile decodes -- BL under Armv6-M, any Thumb-2
#: wide instruction under Armv7E-M -- is two.
FAULT_HALFWORDS = 2

#: How ctypes words an access violation that WROTE (its SetException formats
#: "exception: access violation writing 0x..."). A wild write in the core may
#: have landed anywhere in this process, not only in the machine a reload
#: replaces, so a `HostFault` from one says to restart the process instead.
WILD_WRITE = "access violation writing"


class AbiError(Exception):
    """The library is missing, or does not match this binding."""


class Unimplemented(AbiError):
    """The core reached an encoding nobody has written yet."""


def _in_32_bits(value: int) -> bool:
    """Whether `value` is one the C side's `uint32_t` can hold. ctypes passes
    any other as its low 32 bits without saying so, and the core then answers
    for an address nobody asked about (OH-562)."""
    return 0 <= value < 1 << 32


class MemoryFault(AbiError):
    """An access outside the modelled memory, or a fetch from a region that
    exists but is not executable."""


class UsageFault(AbiError):
    """A floating-point instruction while CPACR denies the FPU: the part's
    NOCP UsageFault, which this core stops at rather than takes (OH-271).
    Firmware that reaches it has not enabled the FPU -- `SystemInit` does, by
    writing CP10 and CP11 in CPACR."""


class ResetRequested(AbiError):
    """The firmware asked for a reset: a keyed AIRCR write setting
    SYSRESETREQ, VECTCLRACTIVE or VECTRESET, which is what CMSIS's
    `NVIC_SystemReset` does (OH-327).

    The core refuses the write and stops on it, PC on the store and AIRCR
    untouched, rather than restart an image no caller asked to restart or run
    on past a line the firmware expects never to return from (OH-312).
    Whether a board acts on it is the caller's decision.

    **A sibling of `MemoryFault`, not a kind of one.** It used to arrive as
    one, worded as an unmapped peripheral's access is, and a caller could tell
    the two apart only by parsing the text -- so `except MemoryFault` must not
    catch it."""


class HostFault(AbiError):
    """The core's own code faulted on the host during a step.

    A divide error or an access violation in the C++, which is a bug in the
    core and never in the firmware. On Windows ctypes catches the structured
    exception around the foreign call and raises `OSError`; `Cpu.step` raises
    this from it and `Cpu.run` returns it, so a caller that stops on
    `AbiError` -- `webui/api.py` does -- stops here too instead of losing the
    request. The machine is left
    part-way through the step, PC included, and should be loaded again rather
    than stepped (OH-225, after OH-223).

    A step is an instruction or, when SysTick is due, the exception entry that
    runs instead of one. Where it began is the same address either way: the
    instruction that ran, or the one the entry interrupted.

    **Windows only.** On Linux the same fault is a signal, SIGFPE or SIGSEGV,
    that ctypes does not catch, and the process ends before this can be
    raised. OH-223's note records why nothing is done about that here.
    """

    def __init__(self, message: str, at: int | None,
                 code: tuple[int, ...], left: int | None) -> None:
        super().__init__(message)
        #: The PC the step began at, or None if reading that back faulted.
        self.at = at
        #: The first `FAULT_HALFWORDS` halfwords there, or as many as were
        #: read before reading them faulted or the region ended.
        self.code = code
        #: The PC the core left, or None if reading it faulted.
        self.left = left


class Registers(ctypes.Structure):
    """Mirrors `CortexM0Registers`.

    Indexed rather than named, matching the corpus, which delivers `regs` as a
    16-element list. The i8086 binding crosses by name instead; the difference
    is deliberate and follows whichever shape the oracle uses, because that is
    the crossing where a transcription error would live.
    """

    _fields_ = [
        ("r", ctypes.c_uint32 * 16),
        ("apsr", ctypes.c_uint32),
    ]

    def as_list(self) -> list[int]:
        return list(self.r)


class FpRegisters(ctypes.Structure):
    """Mirrors `CortexM0FpRegisters`: S0-S31, FPSCR, and the FP extension's
    CONTROL bit, FPCA. The whole of CONTROL is `SystemRegisters`'s."""

    _fields_ = [
        ("s", ctypes.c_uint32 * 32),
        ("fpscr", ctypes.c_uint32),
        ("control", ctypes.c_uint32),
    ]


class SystemRegisters(ctypes.Structure):
    """Mirrors `CortexM0SystemRegisters`: both stack pointers, BASEPRI,
    FAULTMASK and CONTROL (SPSEL and FPCA)."""

    _fields_ = [
        ("msp", ctypes.c_uint32),
        ("psp", ctypes.c_uint32),
        ("basepri", ctypes.c_uint32),
        ("faultmask", ctypes.c_uint32),
        ("control", ctypes.c_uint32),
    ]


_SIGNATURES = {
    "cortexm0_abi_version": ([], ctypes.c_int),
    "cortexm0_regs_size": ([], ctypes.c_uint32),
    "cortexm0_new": ([], ctypes.c_void_p),
    "cortexm0_free": ([ctypes.c_void_p], None),
    "cortexm0_reset": ([ctypes.c_void_p], None),
    "cortexm0_get_regs": ([ctypes.c_void_p, ctypes.POINTER(Registers)], None),
    "cortexm0_set_regs": ([ctypes.c_void_p, ctypes.POINTER(Registers)], None),
    "cortexm0_read_word": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)],
        ctypes.c_int,
    ),
    "cortexm0_write_word": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], ctypes.c_int
    ),
    "cortexm0_write_halfword": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint16], ctypes.c_int
    ),
    "cortexm0_write_block": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8),
         ctypes.c_uint32],
        ctypes.c_int,
    ),
    "cortexm0_read_block": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8),
         ctypes.c_uint32],
        ctypes.c_int,
    ),
    "cortexm0_clear_memory": ([ctypes.c_void_p], None),
    "cortexm0_clear_registers": ([ctypes.c_void_p], None),
    "cortexm0_add_region": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int,
         ctypes.c_uint8],
        ctypes.c_int,
    ),
    "cortexm0_clear_regions": ([ctypes.c_void_p], None),
    "cortexm0_map_register": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], None
    ),
    "cortexm0_is_mapped": ([ctypes.c_void_p, ctypes.c_uint32], ctypes.c_int),
    "cortexm0_map_alias": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int,
         ctypes.c_int],
        None,
    ),
    "cortexm0_map_mirror": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int,
         ctypes.c_uint32],
        None,
    ),
    "cortexm0_map_field": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        None,
    ),
    "cortexm0_map_masked": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        None,
    ),
    "cortexm0_map_constant": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], None
    ),
    "cortexm0_map_stream": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        None,
    ),
    "cortexm0_stream": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8),
         ctypes.c_uint32],
        ctypes.c_uint32,
    ),
    "cortexm0_map_counter": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        None,
    ),
    "cortexm0_map_compare": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
         ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        ctypes.c_int,
    ),
    "cortexm0_map_overflow": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
         ctypes.c_uint32, ctypes.c_uint32],
        ctypes.c_int,
    ),
    "cortexm0_map_counter_tasks": (
        [ctypes.c_void_p] + [ctypes.c_uint32] * 4,
        ctypes.c_int,
    ),
    "cortexm0_map_input": (
        [ctypes.c_void_p] + [ctypes.c_uint32] * 10,
        None,
    ),
    "cortexm0_drive_input": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32],
        ctypes.c_int,
    ),
    "cortexm0_executed": ([ctypes.c_void_p], ctypes.c_uint64),
    "cortexm0_fp_regs_size": ([], ctypes.c_uint32),
    "cortexm0_get_fp": ([ctypes.c_void_p, ctypes.POINTER(FpRegisters)], None),
    "cortexm0_set_fp": ([ctypes.c_void_p, ctypes.POINTER(FpRegisters)], None),
    "cortexm0_system_regs_size": ([], ctypes.c_uint32),
    "cortexm0_get_system": ([ctypes.c_void_p, ctypes.POINTER(SystemRegisters)], None),
    "cortexm0_set_system": ([ctypes.c_void_p, ctypes.POINTER(SystemRegisters)], None),
    "cortexm0_step": ([ctypes.c_void_p], ctypes.c_int),
    "cortexm0_run": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)],
        ctypes.c_int,
    ),
    "cortexm0_step_entry": ([ctypes.c_void_p], ctypes.c_uint32),
    "cortexm0_set_profile": ([ctypes.c_void_p, ctypes.c_int], None),
    "cortexm0_profile": ([ctypes.c_void_p], ctypes.c_int),
    "cortexm0_itstate": ([ctypes.c_void_p], ctypes.c_uint32),
    "cortexm0_set_itstate": ([ctypes.c_void_p, ctypes.c_uint32], None),
    "cortexm0_fault_address": ([ctypes.c_void_p], ctypes.c_uint32),
    "cortexm0_fault_was_fetch": ([ctypes.c_void_p], ctypes.c_int),
    "cortexm0_in_range": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], ctypes.c_int
    ),
}

_library: ctypes.CDLL | None = None


def load(build_if_missing: bool = True) -> ctypes.CDLL:
    """Load the shared library once, checking it matches this binding."""
    global _library
    if _library is not None:
        return _library

    try:
        path = (ensure_built("cortexm0") if build_if_missing
                else library_path("cortexm0"))
    except BuildError as exc:
        raise AbiError(str(exc)) from exc
    if not path.is_file():
        raise AbiError(f"{path} is missing. Run: python tools/build_core.py")

    library = ctypes.CDLL(str(path))
    for name, (argtypes, restype) in _SIGNATURES.items():
        try:
            function = getattr(library, name)
        except AttributeError as exc:
            raise AbiError(
                f"{path.name} exports no {name!r}. The library is older than this "
                f"binding, or built from a different abi.h."
            ) from exc
        function.argtypes = argtypes
        function.restype = restype

    # Declaring argtypes is not enough on its own: a struct that gained a field
    # on one side still loads, and every read after it is off by four bytes.
    reported = library.cortexm0_abi_version()
    if reported != ABI_VERSION:
        raise AbiError(
            f"library ABI version {reported}, this binding expects {ABI_VERSION}"
        )
    reported_size = library.cortexm0_regs_size()
    if reported_size != ctypes.sizeof(Registers):
        raise AbiError(
            f"library says sizeof(CortexM0Registers) is {reported_size}, "
            f"this binding mirrors {ctypes.sizeof(Registers)}"
        )

    reported_size = library.cortexm0_fp_regs_size()
    if reported_size != ctypes.sizeof(FpRegisters):
        raise AbiError(
            f"library says sizeof(CortexM0FpRegisters) is {reported_size}, "
            f"this binding mirrors {ctypes.sizeof(FpRegisters)}"
        )

    reported_size = library.cortexm0_system_regs_size()
    if reported_size != ctypes.sizeof(SystemRegisters):
        raise AbiError(
            f"library says sizeof(CortexM0SystemRegisters) is {reported_size}, "
            f"this binding mirrors {ctypes.sizeof(SystemRegisters)}"
        )

    _library = library
    return library


class Cpu:
    """One Cortex-M0+, freed when the context exits."""

    def __init__(self, build_if_missing: bool = True) -> None:
        self._lib = load(build_if_missing)
        self._handle = self._lib.cortexm0_new()
        if not self._handle:
            raise AbiError("cortexm0_new returned null")

    def __enter__(self) -> Cpu:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        if self._handle:
            self._lib.cortexm0_free(self._handle)
            self._handle = None

    # --- state ------------------------------------------------------------

    def get_regs(self) -> Registers:
        out = Registers()
        self._lib.cortexm0_get_regs(self._handle, ctypes.byref(out))
        return out

    def set_regs(self, regs: list[int], apsr: int) -> None:
        if len(regs) != 16:
            raise AbiError(f"expected 16 registers, got {len(regs)}: {regs!r}")
        value = Registers()
        for index, entry in enumerate(regs):
            value.r[index] = entry & 0xFFFFFFFF
        value.apsr = apsr & 0xFFFFFFFF
        self._lib.cortexm0_set_regs(self._handle, ctypes.byref(value))

    def get_fp(self) -> FpRegisters:
        out = FpRegisters()
        self._lib.cortexm0_get_fp(self._handle, ctypes.byref(out))
        return out

    def set_fp(self, s: list[int], fpscr: int, control: int = 0) -> None:
        if len(s) != 32:
            raise AbiError(f"expected 32 single registers, got {len(s)}: {s!r}")
        value = FpRegisters()
        for index, entry in enumerate(s):
            value.s[index] = entry & 0xFFFFFFFF
        value.fpscr = fpscr & 0xFFFFFFFF
        value.control = control & 0xFFFFFFFF
        self._lib.cortexm0_set_fp(self._handle, ctypes.byref(value))

    def get_system(self) -> SystemRegisters:
        out = SystemRegisters()
        self._lib.cortexm0_get_system(self._handle, ctypes.byref(out))
        return out

    def set_system(self, msp: int, psp: int, basepri: int = 0,
                   faultmask: int = 0, control: int = 0) -> None:
        value = SystemRegisters(
            msp & 0xFFFFFFFF, psp & 0xFFFFFFFF, basepri & 0xFFFFFFFF,
            faultmask & 0xFFFFFFFF, control & 0xFFFFFFFF)
        self._lib.cortexm0_set_system(self._handle, ctypes.byref(value))

    def reset(self) -> None:
        self._lib.cortexm0_reset(self._handle)

    def set_profile(self, profile: int) -> None:
        """Decode for `PROFILE_V6M` or `PROFILE_V7EM`. Anything else raises.

        Checked here as well as in the library, which ignores an unknown
        value: a board asking for a profile that does not exist should hear
        about it, not run on whichever one the core already had.
        """
        if profile not in (PROFILE_V6M, PROFILE_V7EM):
            raise AbiError(f"no such profile: {profile!r}")
        self._lib.cortexm0_set_profile(self._handle, profile)

    def profile(self) -> int:
        return int(self._lib.cortexm0_profile(self._handle))

    def itstate(self) -> int:
        """EPSR's IT[7:0]: zero outside an IT block."""
        return int(self._lib.cortexm0_itstate(self._handle))

    def set_itstate(self, value: int) -> None:
        self._lib.cortexm0_set_itstate(self._handle, value & 0xFF)

    # --- memory -----------------------------------------------------------

    def read_word(self, address: int) -> int:
        out = ctypes.c_uint32()
        if not _in_32_bits(address) or not self._lib.cortexm0_read_word(
                self._handle, address, ctypes.byref(out)):
            raise MemoryFault(f"0x{address:08x} is outside the modelled memory")
        return out.value

    def write_word(self, address: int, value: int) -> None:
        if not _in_32_bits(address) or not self._lib.cortexm0_write_word(
                self._handle, address, value):
            raise MemoryFault(f"0x{address:08x} is outside the modelled memory")

    def write_halfword(self, address: int, value: int) -> None:
        if not _in_32_bits(address) or not self._lib.cortexm0_write_halfword(
                self._handle, address, value):
            raise MemoryFault(f"0x{address:08x} is outside the modelled memory")

    def write_block(self, address: int, data: bytes) -> None:
        buffer = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
        if not _in_32_bits(address) or not self._lib.cortexm0_write_block(
                self._handle, address, buffer, len(data)):
            raise MemoryFault(
                f"0x{address:08x}..0x{address + len(data):08x} leaves the modelled memory"
            )

    def read_block(self, address: int, length: int) -> bytes:
        buffer = (ctypes.c_uint8 * length)()
        if not _in_32_bits(address) or not self._lib.cortexm0_read_block(
                self._handle, address, buffer, length):
            raise MemoryFault(
                f"0x{address:08x}..0x{address + length:08x} leaves the modelled memory"
            )
        return bytes(buffer)

    def clear_memory(self) -> None:
        self._lib.cortexm0_clear_memory(self._handle)

    def clear_registers(self) -> None:
        """Forget every mapped register. Not implied by `clear_memory`."""
        self._lib.cortexm0_clear_registers(self._handle)

    def add_region(self, base: int, size: int, *, executable: bool = True,
                   fill: int = 0) -> None:
        """A readable, writable region at `base`. **The only way memory exists.**

        The core ships with none, so a board describes its whole map -- which
        is what lets an RP2040 put flash at 0x10000000 and a SAMD21 put it at
        zero over the same core.

        `executable=False` makes a fetch fault while data reads still answer,
        which a stub standing in for contents this project cannot ship needs.
        `fill` is what an untouched byte reads: pass 0xFF for flash, because
        that is what erased flash reads on a real part *and* because 0xFFFF is
        not a valid Thumb encoding, so running off into it stops the core
        instead of executing a million no-ops.
        """
        if not self._lib.cortexm0_add_region(
            self._handle, base, size, 1 if executable else 0, fill
        ):
            raise AbiError(
                f"a region already covers 0x{base:08x}..0x{base + size:08x}. "
                f"Overlapping regions are a mistake in a board description: "
                f"the lookup returns the first match, so the second one's "
                f"writes would go somewhere nothing reads."
            )

    def clear_regions(self) -> None:
        """Forget every region added by `add_region`. Flash and SRAM remain."""
        self._lib.cortexm0_clear_regions(self._handle)

    def map_register(self, address: int, value: int = 0) -> None:
        """Make one memory-mapped word respond, reads-as-written.

        Only what you register responds. Everything else still faults, which
        is what keeps a missing peripheral loud instead of turning a
        wait-for-ready poll into a silent hang.
        """
        self._lib.cortexm0_map_register(self._handle, address, value)

    def in_range(self, address: int, size: int = 4) -> bool:
        """Whether any region covers `address`. Mapped registers are not
        regions, so this is False for them."""
        return _in_32_bits(address) and _in_32_bits(size) and bool(
            self._lib.cortexm0_in_range(self._handle, address, size))

    def is_mapped(self, address: int) -> bool:
        return _in_32_bits(address) and bool(
            self._lib.cortexm0_is_mapped(self._handle, address))

    def map_alias(self, address: int, target: int, op: str, *,
                  readable: bool = True) -> None:
        """An address whose write applies `op` to `target`'s word.

        `op` is one of "store", "set", "clear", "xor" -- spelled rather than
        numbered, because a bare 2 at a call site is unreadable and the
        difference between clear and xor is a silent wrong answer.

        `readable=False` for a dedicated write-only register, which reads as
        zero on the part. A bus alias window is readable and returns the
        register it aliases; see the core's `map_alias` for why conflating the
        two answers wrongly rather than loudly.
        """
        try:
            code = WRITE_OPS[op]
        except KeyError:
            raise AbiError(
                f"unknown write op {op!r}; expected one of {sorted(WRITE_OPS)}"
            ) from None
        self._lib.cortexm0_map_alias(
            self._handle, address, target, code, 1 if readable else 0
        )

    def map_mirror(self, address: int, source: int, *, invert: bool = False,
                   mask: int = 0xFFFFFFFF) -> None:
        """An address whose read derives from `source`."""
        self._lib.cortexm0_map_mirror(
            self._handle, address, source, 1 if invert else 0, mask
        )

    def map_field(self, address: int, target: int, shift: int) -> None:
        """A register of its own whose bit 0 is bit `shift` of `target`.

        The nRF52840's `PIN_CNF[n]`, whose bit 0 is the port's `DIR` bit n
        seen from a second address. A write stores the word and copies bit 0
        into `target`; a read answers the word with bit 0 taken from
        `target`, so `DIRSET` and `PIN_CNF` each see what the other wrote. The
        core's `map_field` says why neither a mirror nor an alias can.
        """
        if not 0 <= shift < 32:
            raise AbiError(f"bit {shift} is not in a 32-bit register")
        self._lib.cortexm0_map_field(self._handle, address, target, shift)

    def map_masked(self, address: int, value: int, mask: int) -> None:
        """A word that resets to `value` and keeps only the bits of `mask`.

        A field register that reads zeros above its field, such as the
        nRF52840's TEMP A0: 12 bits, reset 0x326, so errata 66's write of
        0xFFFFF320 reads back 0x320. See the core's `map_masked`.

        Raises `AbiError`, mapping nothing, for a `value` with bits outside
        `mask`: a reset the field cannot hold is a board's typo, and masking
        it would answer a value the part's table does not print.
        """
        if value & ~mask & 0xFFFFFFFF:
            raise AbiError(
                f"reset {value:#010x} has bits {value & ~mask:#010x} outside "
                f"the field {mask:#010x}")
        self._lib.cortexm0_map_masked(self._handle, address, value, mask)

    def map_constant(self, address: int, value: int) -> None:
        """An address whose reads answer `value` and whose writes are ignored.

        A read-only status register. `map_mirror` cannot stand in for it: a
        mirror reads from a source register and a constant has none.
        """
        self._lib.cortexm0_map_constant(self._handle, address, value)

    def map_stream(self, address: int, *, enable: int, enable_mask: int) -> None:
        """An address whose writes append a byte to a captured stream.

        A UART's data register, where `map_register` would keep only the last
        character written. `enable`/`enable_mask` name the bit that has to be
        set for the bytes to be captured -- `UARTCR.UARTEN` on a PL011 --
        because a disabled transmitter sends nothing and a model without the
        gate lets firmware appear to print before it enabled the peripheral.
        """
        self._lib.cortexm0_map_stream(self._handle, address, enable, enable_mask)

    def map_counter(self, address: int, instructions_per_tick: int,
                    width: int = 32) -> None:
        """An address whose read answers `executed // instructions_per_tick`.

        A free-running counter such as the RP2040's TIMERAWL. A register that
        does not advance makes a busy-wait spin forever, and that hang cannot
        be made loud the way a missing register can: the address is modelled
        and the read does answer, it just never changes.

        `instructions_per_tick` is a stated approximation -- this core has no
        cycle model, so virtual time is counted in retired instructions. The
        board picks the number and says what it does not claim.

        The count wraps at `width` bits, the register's own: an nRF52 RTC's
        COUNTER is 24. Raises `ValueError`, mapping nothing, for a width
        outside 1..32 -- no bits never advances, and more is not a word.
        """
        if not 1 <= width <= 32:
            raise ValueError(f"a counter is 1 to 32 bits wide, not {width}")
        self._lib.cortexm0_map_counter(
            self._handle, address, instructions_per_tick, width
        )

    def map_compare(self, counter: int, *, compare: int, event: int, irq: int,
                    enable: int, enable_mask: int) -> None:
        """Make the `map_counter` at `counter` raise something at a value.

        When the count *becomes* the word at `compare`, `event`'s word is set
        to 1, and while `enable & enable_mask` is non-zero NVIC line `irq`
        pends -- an nRF52 RTC's CC[n], EVENTS_COMPARE[n] and INTEN. A CC
        written equal to the current count does not fire, as on the part.
        The line is a level, so setting the gate while the event reads 1
        pends it on that write.

        Raises `AbiError`, attaching nothing, when `counter` does not count,
        any of the three words is not a plain `map_register` word, or `irq`
        is past this profile's NVIC lines -- so set the profile first. One of
        the three mapped over afterwards leaves the compare doing nothing
        until a plain word is mapped back.
        """
        if not self._lib.cortexm0_map_compare(
            self._handle, counter, compare, event, irq, enable, enable_mask
        ):
            raise AbiError(
                f"no compare attached to 0x{counter:08x}: it must be a "
                f"map_counter address, compare/event/enable "
                f"(0x{compare:08x}/0x{event:08x}/0x{enable:08x}) plain "
                f"map_register words, and line {irq} one this profile's NVIC "
                f"has."
            )

    def map_overflow(self, counter: int, *, event: int, irq: int, enable: int,
                     enable_mask: int) -> None:
        """Make the `map_counter` at `counter` raise something at its wrap.

        When the count wraps to 0 at its width, `event`'s word is set to 1,
        and while `enable & enable_mask` is non-zero NVIC line `irq` pends --
        an nRF52 RTC's EVENTS_OVRFLW and INTEN.OVRFLW. A compare whose CC is
        0, so a level like one: setting the gate while the event reads 1
        pends the line on that write.

        Raises `AbiError`, attaching nothing, for the reasons `map_compare`
        gives, less the compare word an overflow does not have.
        """
        if not self._lib.cortexm0_map_overflow(
            self._handle, counter, event, irq, enable, enable_mask
        ):
            raise AbiError(
                f"no overflow attached to 0x{counter:08x}: it must be a "
                f"map_counter address, event/enable "
                f"(0x{event:08x}/0x{enable:08x}) plain map_register words, "
                f"and line {irq} one this profile's NVIC has."
            )

    def map_counter_tasks(self, counter: int, *, start: int, stop: int,
                          clear: int) -> None:
        """Give the `map_counter` at `counter` words that run and hold it.

        The counter stops at 0. A write of 1 to `start` runs it, to `stop`
        holds its value, and to `clear` sets it to 0, running or stopped as it
        was; a write of 0 does nothing and a read answers 0 -- an nRF52 RTC's
        TASKS_START, TASKS_STOP and TASKS_CLEAR. Its compares and overflow
        follow the count. A task an instruction stores acts once that
        instruction has been counted.

        Raises `AbiError`, binding nothing, when `counter` does not count or
        the words are not three addresses other than the counter's own.
        """
        if not self._lib.cortexm0_map_counter_tasks(
            self._handle, counter, start, stop, clear
        ):
            raise AbiError(
                f"no tasks bound to 0x{counter:08x}: it must be a map_counter "
                f"address, and start/stop/clear "
                f"(0x{start:08x}/0x{stop:08x}/0x{clear:08x}) three others."
            )

    def map_input(self, address: int, *, out: int, enable: int, pad_base: int,
                  pad_stride: int, pads: int, connect_mask: int,
                  connect_value: int, pull_mask: int, pull_up_value: int) -> None:
        """A read-only register whose read answers the level on each pin.

        For each pin `n` named in `pads`, its pad being the word at
        `pad_base + n * pad_stride`: 0 where `pad & connect_mask` is not
        `connect_value`, the input buffer disconnected; `out`'s bit where
        `enable`'s is set; what `drive_input` last said, where it drives the
        pin; 1 where `pad & pull_mask` is `pull_up_value`; 0 otherwise, which
        for a pin with no pull is a floating pin. The nRF52840's GPIO IN over
        PIN_CNF, whose INPUT connects when clear and whose PULL is a two-bit
        field. A pin outside `pads` reads 0. See `cpu.h` for every case.
        """
        self._lib.cortexm0_map_input(
            self._handle, address, out, enable, pad_base, pad_stride, pads,
            connect_mask, connect_value, pull_mask, pull_up_value,
        )

    def drive_input(self, address: int, *, driven: int, levels: int) -> None:
        """What the outside drives onto the pins of the input register at
        `address`: `driven` which pins, `levels` to what. Replaces the last
        call's whole statement, so a pin left out is driven by nothing.

        Refused, with the values, where `address` is no input register,
        where a mask does not fit the 32 bits the C side takes -- ctypes
        would pass `1 << 32` as 0, a drive of nothing said nowhere -- and
        where `levels` gives a level to a pin `driven` does not name, which
        the core would read past without a word.
        """
        for name, mask in (("driven", driven), ("levels", levels)):
            if not 0 <= mask <= 0xFFFFFFFF:
                raise AbiError(
                    f"{name} must fit in 32 bits, got {mask!r}: ctypes would "
                    f"pass it as {mask & 0xFFFFFFFF:#010x} without saying so")
        if levels & ~driven:
            raise AbiError(
                f"levels {levels:#010x} name pins driven {driven:#010x} does "
                f"not: {levels & ~driven:#010x} would be levels nothing drives")
        if not _in_32_bits(address) or not self._lib.cortexm0_drive_input(
                self._handle, address, driven, levels):
            raise AbiError(
                f"0x{address:08x} is no input register; map_input maps one")

    def executed(self) -> int:
        """Instructions retired since this core was created.

        Virtual time's only source, and an integer for the reason
        `rules/determinism.md` §3 gives: a float accumulator makes step size
        affect results.
        """
        return int(self._lib.cortexm0_executed(self._handle))

    def stream(self, address: int) -> bytes:
        """Everything written to a `map_stream` address, oldest first.

        Asked for its length first and read second, rather than guessing a
        buffer size.

        **The second call's return is discarded**, which this docstring said
        was "caught" until the OH-161 review read the next two lines. It is
        safe anyway, for a reason worth stating rather than implying: this
        core advances only when Python steps it, so nothing can write to the
        stream between the two calls. The C side does report the true length
        either way, which is what a caller sizing its own buffer needs.
        """
        if not _in_32_bits(address):
            return b""
        length = self._lib.cortexm0_stream(self._handle, address, None, 0)
        if length == 0:
            return b""
        buffer = (ctypes.c_uint8 * length)()
        self._lib.cortexm0_stream(self._handle, address, buffer, length)
        return bytes(buffer)

    # --- running ----------------------------------------------------------

    def step(self) -> None:
        """One instruction, or raise saying why not.

        Raising rather than returning a code, because every caller in this
        repository treats every non-zero result as a stop. The PC is untouched
        in each case, so the exception message can name the address and the
        caller can read the encoding back out of memory. Each result raises its
        own class, so a caller that wants to treat a reset request differently
        from a fault catches `ResetRequested` rather than reading a message.

        A host fault in the core raises `HostFault`, chained from the
        `OSError` ctypes raised. A closed Cpu is refused first: the core would
        fault on its null handle, and that is not a bug in the core.
        """
        if not self._handle:
            raise AbiError("this Cpu has been closed")
        try:
            result = self._lib.cortexm0_step(self._handle)
        except OSError as fault:
            raise self._host_fault(fault) from fault
        if result != OK:
            self._raise_for(result)

    def run(self, limit: int) -> tuple[int, AbiError | None]:
        """Up to `limit` steps in one call into the core: how many it took,
        and what stopped it, or None when it took them all (OH-681).

        The machine, the count and the error are what calling `step` that many
        times gives. The error is returned and not raised because the steps
        before it were taken, and a caller keeping time needs their number;
        for a `HostFault` too, whose step is not one of them.

        Nothing else may use this Cpu until it returns: ctypes lets other
        threads run during the call.
        """
        if not 0 <= limit < 1 << 32:
            raise AbiError(f"{limit} steps is not a count one run can take")
        if limit == 0:
            return 0, None
        taken = ctypes.c_uint32()
        try:
            if not self._handle:
                raise AbiError("this Cpu has been closed")
            try:
                result = self._lib.cortexm0_run(
                    self._handle, limit, ctypes.byref(taken))
            except OSError as fault:
                raise self._host_fault(fault) from fault
            if result != OK:
                self._raise_for(result)
        except AbiError as error:
            return taken.value, error
        return taken.value, None

    def _raise_for(self, result: int) -> typing.NoReturn:
        """Raise what a `result` other than OK says."""
        pc = self.get_regs().r[15]
        if result == UNIMPLEMENTED:
            raise Unimplemented(f"no implementation for the encoding at 0x{pc:08x}")
        if result == RESET_REQUESTED:
            raise ResetRequested(
                f"the firmware asked for a reset: a keyed write to AIRCR at "
                f"0x{self._lib.cortexm0_fault_address(self._handle):08x} by the "
                f"instruction at 0x{pc:08x}, which this core refuses rather "
                f"than acts on"
            )
        if result == USAGE_FAULT:
            # Two causes, told apart the way a fault handler would: CPACR.
            # Granted access means the instruction got past NOCP, so what
            # stopped it was its address -- no VFP load or store is permitted
            # to be unaligned.
            cp10 = (self.read_word(SCB_CPACR) >> 20) & 3
            if cp10 in (0b01, 0b11):
                raise UsageFault(
                    f"floating-point load or store at 0x{pc:08x} to an unaligned "
                    f"address (UNALIGNED UsageFault)"
                )
            raise UsageFault(
                f"floating-point instruction at 0x{pc:08x} with the FPU disabled "
                f"in CPACR (NOCP UsageFault)"
            )
        # The faulting address, not the PC. An earlier version said "fetch at
        # <pc> is outside the modelled SRAM" for every fault, which was wrong
        # twice over on the first real firmware it met: the fault was a *load*,
        # not a fetch, and the address it wanted was 0xD0000000 -- SIO, a
        # peripheral -- while the message pointed at an instruction sitting
        # happily in flash.
        where = self._lib.cortexm0_fault_address(self._handle)
        fetch = bool(self._lib.cortexm0_fault_was_fetch(self._handle))
        exists = bool(self._lib.cortexm0_in_range(self._handle, where, 2))
        # A fetch from a region that exists means the region refused to be
        # executed -- a jump into a stub -- and that sends the reader somewhere
        # entirely different from a missing memory map. Every other case is an
        # address nothing covers.
        why = ("is in a region that is not executable" if exists
               else "is outside the modelled memory")
        kind = "fetch" if fetch else "data access"
        raise MemoryFault(
            f"{kind} at 0x{where:08x} {why} (instruction at 0x{pc:08x})"
        )

    def _host_fault(self, fault: OSError) -> HostFault:
        """The `HostFault` for `fault`: the PC the step began at, the
        halfwords there, and where the core left the PC.

        The step advances PC before executing, so after a fault PC names the
        next instruction; `cortexm0_step_entry` is where the core recorded the
        step began, read only after a fault, so nothing is read per step.

        Each read back is its own call into the core, and a fault that wrecked
        more than one instruction could fault any of them: each that does is
        said, and what was read before it kept, rather than let a second
        `OSError` replace the one being described.
        """
        failed: list[str] = []
        at: int | None = None
        try:
            at = int(self._lib.cortexm0_step_entry(self._handle))
        except OSError as unreadable:
            failed.append(f"where the step began ({unreadable})")
        code: list[int] = []
        if at is not None:
            try:
                for address in range(at, at + 2 * FAULT_HALFWORDS, 2):
                    if not self.in_range(address, 2):
                        break
                    code.append(int.from_bytes(self.read_block(address, 2), "little"))
            except OSError as unreadable:
                failed.append(f"the halfwords there ({unreadable})")
        left: int | None = None
        try:
            left = int(self.get_regs().r[15])
        except OSError as unreadable:
            failed.append(f"the registers ({unreadable})")

        # Which a step was is not recorded, so both are named.
        said = [f"cortexm0: the core faulted on the host ({fault}) "
                + (f"in the step that began at 0x{at:08x}" if at is not None
                   else "in a step")
                + " -- the instruction there, or the exception entry a due "
                  "SysTick made in its place"]
        if code:
            said.append(f"the first {len(code)} halfwords there are "
                        + " ".join(f"0x{halfword:04x}" for halfword in code))
        if left is not None:
            said.append(f"the PC is now 0x{left:08x}")
        if failed:
            said.append(f"reading back {' and '.join(failed)} faulted as well")
        if WILD_WRITE in str(fault):
            after = ("a write in the core went astray, so this process may be "
                     "damaged beyond the machine: restart it rather than reload")
        else:
            after = ("the machine stopped part-way through the step: load the "
                     "image again before running it")
        message = (f"{'; '.join(said)}. That is a bug in core/cortexm0, not in "
                   f"the firmware; {after}.")
        return HostFault(message, at, tuple(code), left)
