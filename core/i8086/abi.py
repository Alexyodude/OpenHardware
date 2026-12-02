#!/usr/bin/env python3
# OpenHardware - the Python side of the i8086 C ABI.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""ctypes binding for `core/i8086/abi.h`.

Three files describe one contract: `abi.h` declares it, `abi.cc` implements
it, and this mirrors it. They are kept together because the failure mode when
they drift is silent -- a field added on one side and not the other does not
fail to compile and does not fail to load, it reads the wrong bytes and
produces a register value that is merely wrong.

So the binding checks two things at load: the ABI version the library reports,
and `sizeof(I8086Registers)` against this module's mirror. Both are cheap, both
run once, and either failing is a clear error rather than a confusing one much
later.

    from core.i8086.abi import Cpu

    with Cpu() as cpu:
        cpu.write_block(0x00400, b"\\x90\\x90")
        cpu.regs.cs, cpu.regs.ip = 0x0040, 0x0000
"""

from __future__ import annotations

import ctypes
import pathlib
import sys

try:
    from tools.build_core import BuildError, ensure_built, library_path
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
    from tools.build_core import BuildError, ensure_built, library_path

#: Must match I8086_ABI_VERSION in abi.h.
ABI_VERSION = 10

#: Must match abi.h's field order exactly -- this is a struct mirror, and a
#: reordering here reads the wrong bytes. It does NOT need to match the
#: corpus's order: every crossing is by name, never positional.
REGISTER_NAMES = (
    "ax", "bx", "cx", "dx",
    "si", "di", "bp", "sp",
    "cs", "ds", "es", "ss",
    "ip", "flags",
)


class AbiError(Exception):
    """The library is missing, or does not match this binding."""


class Unimplemented(AbiError):
    """The core reached an opcode nobody has written yet."""


class HostFault(AbiError):
    """The core's own code faulted on the host, executing or decoding.

    A divide error or an access violation in the C++, which is a bug in the
    core and never in the program it was running. On Windows ctypes catches
    the structured exception around the foreign call and raises `OSError`;
    `Cpu.step` and `Cpu.decode` raise this from it. After a step the machine
    is left wherever the C++ was when it stopped -- IP already past the
    instruction if it faulted while executing, since `ExecuteOne` advances IP
    first -- which is a state no instruction produced, so nothing should step
    it again before a reset (OH-223).

    **Windows only.** On Linux the same fault is a signal, SIGFPE or SIGSEGV,
    that ctypes does not catch, and the process ends before this can be
    raised. OH-223's note records why nothing is done about that here.
    """

    def __init__(self, message: str, at: tuple[int, int] | None,
                 code: bytes, left: tuple[int, int] | None) -> None:
        super().__init__(message)
        #: CS:IP of the instruction the core was executing or decoding, or
        #: None if reading that back faulted as well.
        self.at = at
        #: The first `FAULT_BYTES` bytes there, or as many as were read
        #: before reading them faulted.
        self.code = code
        #: CS:IP as the core left it, or None if reading it faulted.
        self.left = left


#: What i8086_step returns. Mirrors i8086::StepStatus.
STEP_OK = 0
STEP_UNIMPLEMENTED = 1
STEP_HALTED = 2

#: How many bytes a `HostFault` shows from where its instruction began: the
#: longest 8086 instruction without a prefix -- opcode, ModRM, a 16-bit
#: displacement and a 16-bit immediate. A prefixed one can be longer, so the
#: message says "the first" of them rather than calling them the instruction.
FAULT_BYTES = 6

#: How ctypes words an access violation that WROTE (its SetException formats
#: "exception: access violation writing 0x..."). A wild write in the core may
#: have landed anywhere in this process, not only in the machine a reset puts
#: back, so a `HostFault` from one says to restart the process instead.
WILD_WRITE = "access violation writing"


class Registers(ctypes.Structure):
    """Mirror of `I8086Registers`. Order and width must match exactly."""

    _fields_ = [(name, ctypes.c_uint16) for name in REGISTER_NAMES]

    def as_dict(self) -> dict[str, int]:
        return {name: getattr(self, name) for name in REGISTER_NAMES}

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        inner = " ".join(f"{n}={getattr(self, n):04X}" for n in REGISTER_NAMES)
        return f"<Registers {inner}>"


#: 0=ES 1=CS 2=SS 3=DS 4=none, matching i8086::Segment in decode.h.
SEGMENT_NAMES = ("es", "cs", "ss", "ds", None)

#: i8086::Form, in declaration order. A caller cannot read `immediate`
#: correctly without knowing which of these applies.
FORM_NONE, FORM_MODRM, FORM_REL8, FORM_REL16, FORM_REG_IN_OPCODE = 0, 1, 2, 3, 4
FORM_IMM8, FORM_GROUP3, FORM_IMM16, FORM_MODRM_IMM = 5, 6, 7, 8
FORM_REG_IMM, FORM_MOFFS, FORM_FAR_POINTER = 9, 10, 11


class Decoded(ctypes.Structure):
    """Mirror of `I8086Decoded`. Padding is left to ctypes and the compiler,
    which agree by default -- and `i8086_decoded_size` proves it at load."""

    _fields_ = [
        ("opcode", ctypes.c_uint8),
        ("has_modrm", ctypes.c_uint8),
        ("mod", ctypes.c_uint8),
        ("reg", ctypes.c_uint8),
        ("rm", ctypes.c_uint8),
        ("displacement", ctypes.c_int16),
        ("segment_override", ctypes.c_uint8),
        ("length", ctypes.c_uint8),
        ("valid", ctypes.c_uint8),
        ("has_memory_operand", ctypes.c_uint8),
        ("ea_segment", ctypes.c_uint8),
        ("ea_offset", ctypes.c_uint16),
        ("ea_physical", ctypes.c_uint32),
        ("immediate", ctypes.c_int16),
        ("form", ctypes.c_uint8),
        ("repeat", ctypes.c_uint8),
        ("reg_in_opcode", ctypes.c_uint8),
        ("wide", ctypes.c_uint8),
    ]

    @property
    def repeat_name(self) -> str | None:
        """`rep` or `repne`, or None. The two prefixes are one mechanism, so
        which mnemonic is right depends on the opcode -- see FORM_* below."""
        return (None, "rep", "repne")[self.repeat]

    @property
    def override_name(self) -> str | None:
        """The segment a prefix asked for, or None if there was no prefix."""
        return SEGMENT_NAMES[self.segment_override]

    @property
    def segment_name(self) -> str | None:
        """The segment actually used for the memory operand, if any."""
        return SEGMENT_NAMES[self.ea_segment] if self.has_memory_operand else None

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        parts = [f"op={self.opcode:02X}", f"len={self.length}"]
        if self.has_modrm:
            parts.append(f"mod={self.mod} reg={self.reg} rm={self.rm}")
            parts.append(f"disp={self.displacement}")
        if self.has_memory_operand:
            parts.append(f"{self.segment_name}:{self.ea_offset:04X}={self.ea_physical:05X}")
        if self.override_name:
            parts.append(f"override={self.override_name}")
        return "<Decoded " + " ".join(parts) + ">"


_SIGNATURES = {
    "i8086_step": ([ctypes.c_void_p], ctypes.c_int),
    "i8086_step_entry": ([ctypes.c_void_p], ctypes.c_uint32),
    "i8086_opcode_info": ([ctypes.c_uint8], ctypes.c_int),
    "i8086_minimum_cycles": ([ctypes.c_uint8, ctypes.c_uint8], ctypes.c_uint32),
    "i8086_register_form_cycles": (
        [ctypes.c_char_p, ctypes.c_uint8, ctypes.c_uint8], ctypes.c_uint32,
    ),
    "i8086_decoded_size": ([], ctypes.c_uint32),
    "i8086_decode": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.POINTER(Decoded)],
        None,
    ),
    "i8086_abi_version": ([], ctypes.c_int),
    "i8086_regs_size": ([], ctypes.c_uint32),
    "i8086_memory_size": ([], ctypes.c_uint32),
    "i8086_new": ([], ctypes.c_void_p),
    "i8086_free": ([ctypes.c_void_p], None),
    "i8086_reset": ([ctypes.c_void_p], None),
    "i8086_get_regs": ([ctypes.c_void_p, ctypes.POINTER(Registers)], None),
    "i8086_set_regs": ([ctypes.c_void_p, ctypes.POINTER(Registers)], None),
    "i8086_read_byte": ([ctypes.c_void_p, ctypes.c_uint32], ctypes.c_uint8),
    "i8086_write_byte": ([ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint8], None),
    "i8086_read_word": ([ctypes.c_void_p, ctypes.c_uint32], ctypes.c_uint16),
    "i8086_write_word": ([ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint16], None),
    "i8086_write_block": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32],
        None,
    ),
    "i8086_read_block": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32],
        None,
    ),
    "i8086_clear_memory": ([ctypes.c_void_p], None),
    "i8086_physical": ([ctypes.c_uint16, ctypes.c_uint16], ctypes.c_uint32),
}

_library: ctypes.CDLL | None = None


def load(build_if_missing: bool = True) -> ctypes.CDLL:
    """Load the shared library once, checking it matches this binding."""
    global _library
    if _library is not None:
        return _library

    try:
        # Named explicitly: this file is the binding for one architecture,
        # and `core/` now holds more than one.
        path = (ensure_built("i8086") if build_if_missing
                else library_path("i8086"))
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
    # on one side still loads, and every read after it is off by two bytes.
    reported = library.i8086_abi_version()
    if reported != ABI_VERSION:
        raise AbiError(f"library ABI version {reported}, this binding expects {ABI_VERSION}")
    for label, reported, mirrored in (
        ("I8086Registers", library.i8086_regs_size(), ctypes.sizeof(Registers)),
        ("I8086Decoded", library.i8086_decoded_size(), ctypes.sizeof(Decoded)),
    ):
        if reported != mirrored:
            raise AbiError(
                f"{label} is {reported} bytes in the library and {mirrored} here; "
                f"the mirrors have drifted"
            )

    _library = library
    return library


def physical(segment: int, offset: int) -> int:
    """Segment:offset to a physical address, computed by the core itself."""
    return int(load().i8086_physical(segment & 0xFFFF, offset & 0xFFFF))


def memory_size() -> int:
    return int(load().i8086_memory_size())


class Cpu:
    """One processor and its megabyte, owned for the life of the object."""

    def __init__(self) -> None:
        self._lib = load()
        handle = self._lib.i8086_new()
        if not handle:
            raise AbiError("i8086_new returned null; allocation failed")
        self._handle = handle

    # -- lifetime ----------------------------------------------------------

    def close(self) -> None:
        if getattr(self, "_handle", None):
            self._lib.i8086_free(self._handle)
            self._handle = None

    def __enter__(self) -> Cpu:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def __del__(self) -> None:  # pragma: no cover - interpreter teardown
        try:
            self.close()
        except Exception:  # noqa: BLE001 - nothing useful to do while collecting
            pass

    def _check(self) -> int:
        if not self._handle:
            raise AbiError("this Cpu has been closed")
        return self._handle

    # -- state -------------------------------------------------------------

    def reset(self) -> None:
        self._lib.i8086_reset(self._check())

    @property
    def regs(self) -> Registers:
        out = Registers()
        self._lib.i8086_get_regs(self._check(), ctypes.byref(out))
        return out

    @regs.setter
    def regs(self, value: Registers) -> None:
        self._lib.i8086_set_regs(self._check(), ctypes.byref(value))

    def set_regs(self, **values: int) -> None:
        """Set named registers, leaving the rest as they are."""
        current = self.regs
        for name, value in values.items():
            if name not in REGISTER_NAMES:
                raise AbiError(f"no register {name!r}; known: {', '.join(REGISTER_NAMES)}")
            setattr(current, name, value & 0xFFFF)
        self.regs = current

    # -- memory ------------------------------------------------------------

    def read_byte(self, address: int) -> int:
        return int(self._lib.i8086_read_byte(self._check(), address & 0xFFFFF))

    def write_byte(self, address: int, value: int) -> None:
        self._lib.i8086_write_byte(self._check(), address & 0xFFFFF, value & 0xFF)

    def read_word(self, address: int) -> int:
        return int(self._lib.i8086_read_word(self._check(), address & 0xFFFFF))

    def write_word(self, address: int, value: int) -> None:
        self._lib.i8086_write_word(self._check(), address & 0xFFFFF, value & 0xFFFF)

    def write_block(self, address: int, data: bytes) -> None:
        """One call per block. A conformance case's `ram` can be thousands of
        bytes, and the corpus has hundreds of thousands of cases."""
        if not data:
            return
        buffer = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
        self._lib.i8086_write_block(self._check(), address & 0xFFFFF, buffer, len(data))

    def read_block(self, address: int, length: int) -> bytes:
        if length <= 0:
            return b""
        buffer = (ctypes.c_uint8 * length)()
        self._lib.i8086_read_block(self._check(), address & 0xFFFFF, buffer, length)
        return bytes(buffer)

    def clear_memory(self) -> None:
        self._lib.i8086_clear_memory(self._check())

    def decode(self, cs: int | None = None, ip: int | None = None) -> Decoded:
        """Decode the instruction at cs:ip without executing it.

        Defaults to the current CS:IP, which is what a disassembly view wants.

        A host fault in the core's decoder raises `HostFault`, chained from
        the `OSError` ctypes raised, naming where it was decoding.
        """
        current = self.regs
        where = (current.cs if cs is None else cs & 0xFFFF,
                 current.ip if ip is None else ip & 0xFFFF)
        out = Decoded()
        try:
            self._lib.i8086_decode(self._check(), *where, ctypes.byref(out))
        except OSError as fault:
            raise self._host_fault(fault, "decoding", where) from fault
        return out

    def step(self) -> bool:
        """Execute one instruction. Returns False once the processor has halted.

        An **unimplemented** opcode raises, and does not return a status: a
        caller that ignores a status code turns a missing opcode into a silent
        no-op, and a conformance case whose expected state happens to match
        would then pass.

        A **halt** returns False instead, because it is not an error. HLT is
        how a program says it has finished, and raising there would make every
        successful run look like a crash. Existing callers ignore the return
        value and are unaffected -- the corpus contains no HLT, since the
        instruction cannot be single-stepped on the capture rig.

        A **host fault** in the core raises `HostFault`, chained from the
        `OSError` ctypes raised, naming the instruction it was executing. The
        core moves IP past an instruction before executing it, so once it has
        faulted executing one, IP points at the next; `i8086_step_entry` is
        where the core recorded the step began, read only after a fault.
        """
        handle = self._check()
        try:
            status = self._lib.i8086_step(handle)
        except OSError as fault:
            raise self._host_fault(fault, "executing", None) from fault
        if status == STEP_HALTED:
            return False
        if status != STEP_OK:
            current = self.decode()
            raise Unimplemented(
                f"opcode {current.opcode:02X}h at "
                f"{self.regs.cs:04X}:{self.regs.ip:04X} is not implemented"
            )
        return True

    def _host_fault(self, fault: OSError, doing: str,
                    at: tuple[int, int] | None) -> HostFault:
        """The `HostFault` for `fault`, raised while `doing` -- "executing" or
        "decoding" -- the instruction at `at`, or for a step (`at` None) the
        one the core recorded the step began at.

        Each read back is its own call into the core, and a fault that wrecked
        more than one instruction could fault any of them: each that does is
        said, and what was read before it kept, rather than let a second
        `OSError` replace the one being described. The bytes are read the way
        the processor fetches them, wrapping inside CS.
        """
        failed: list[str] = []
        if at is None:
            try:
                entry = int(self._lib.i8086_step_entry(self._handle))
                at = (entry >> 16, entry & 0xFFFF)
            except OSError as unreadable:
                failed.append(f"where the step began ({unreadable})")
        code = bytearray()
        if at is not None:
            try:
                for offset in range(FAULT_BYTES):
                    code.append(self.read_byte(physical(at[0], at[1] + offset)))
            except OSError as unreadable:
                failed.append(f"the bytes there ({unreadable})")
        left: tuple[int, int] | None = None
        try:
            regs = self.regs
            left = (regs.cs, regs.ip)
        except OSError as unreadable:
            failed.append(f"the registers ({unreadable})")

        said = [f"i8086: the core faulted on the host ({fault}) {doing} "
                + (f"the instruction at {at[0]:04X}:{at[1]:04X}"
                   if at is not None else "an instruction")]
        if code:
            said.append(f"the first {len(code)} bytes there are "
                        f"{code.hex(' ').upper()}")
        if left is not None:
            said.append(f"CS:IP is now {left[0]:04X}:{left[1]:04X}")
        if failed:
            said.append(f"reading back {' and '.join(failed)} faulted as well")
        if WILD_WRITE in str(fault):
            after = ("a write in the core went astray, so this process may be "
                     "damaged beyond the machine: restart it rather than reset")
        elif doing == "executing":
            after = ("the machine stopped part-way through the instruction: "
                     "reset or load it before running again")
        else:
            after = "decoding changes nothing, so the machine is as it was"
        message = (f"{'; '.join(said)}. That is a bug in core/i8086, not in "
                   f"the program; {after}.")
        return HostFault(message, at, bytes(code), left)


def opcode_info(opcode: int) -> tuple[bool, bool]:
    """(implemented, has_modrm) for an opcode, from the core's own table."""
    bits = int(load().i8086_opcode_info(opcode & 0xFF))
    return bool(bits & 1), bool(bits & 2)


def minimum_cycles(length: int, queued: int) -> int:
    """The fewest clocks an instruction of `length` bytes can take, given a
    prefetch queue already holding `queued` of them.

    **A bound, not a count**, and the difference is the whole point --
    `core/i8086/timing.h` says why at length. The short version: this is the
    one part of 8088 timing derivable from the architecture rather than fitted
    to the oracle, so it is the one part the oracle can check rather than
    confirm.
    """
    return int(load().i8086_minimum_cycles(length & 0xFF, queued & 0xFF))


def register_form_cycles(code: bytes, queued: int) -> int | None:
    """Clocks for one register-form instruction, from Intel's own Table 2-21,
    counted as the SST8088 corpus counts them -- or None where no claim is
    made.

    `code` is exactly the instruction's bytes, one segment override included
    where there is one. None covers every memory operand, every
    data-dependent cost, every encoding Intel does not table, and a queue
    that holds the instruction but not the opcode after it;
    `core/i8086/timing.h` says why each is left out rather than guessed.
    """
    code = bytes(code)
    if not code or len(code) > 0xFF or queued < 0:
        return None
    # Clamped, not masked: 256 is a queue deeper than the part's, not an
    # empty one, and the core clamps anything above four the same way.
    cycles = int(load().i8086_register_form_cycles(code, len(code), min(queued, 0xFF)))
    return cycles or None


def opcode_is_wide(opcode: int) -> bool:
    """True when the opcode's operands are 16-bit."""
    return bool(int(load().i8086_opcode_info(opcode & 0xFF)) & 4)
