#!/usr/bin/env python3
# OpenHardware - the Python side of the AVR C ABI.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""ctypes binding for `core/avr/abi.h`.

The same three-files-one-contract arrangement the other cores keep, and the
same reason: a shape agreed twice drifts silently, so the binding checks the
version the library reports before running anything.

**Every accessor names its address space.** This machine has two that overlap,
so `read_data(0x0100)` and `read_program(0x0100)` are different locations and
neither name is a default. See `core/avr/cpu.h`.

    from core.avr.abi import Cpu

    with Cpu() as cpu:
        cpu.configure(program_words=16 * 1024, data_bytes=0x0900)
        cpu.write_program_block(0, image)
        cpu.step()
"""

from __future__ import annotations

import ctypes
import pathlib
import sys
from collections.abc import Sequence
import typing

try:
    from tools.build_core import BuildError, ensure_built, library_path
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
    from tools.build_core import BuildError, ensure_built, library_path

#: Must match AVR_ABI_VERSION in abi.h.
ABI_VERSION = 20

#: Must match avr::StepResult.
OK = 0
UNIMPLEMENTED = 1
MEMORY_FAULT = 2

#: SREG bits, as the datasheet numbers them.
FLAGS = {"C": 0, "Z": 1, "N": 2, "V": 3, "S": 4, "H": 5, "T": 6, "I": 7}

#: `in`/`out` take an address 0x20 lower than a data access to the same
#: register. The single most likely off-by-something in an AVR model, so it is
#: named here as well as in the C.
IO_BASE = 0x20

#: The bits of ADMUX that pick what is converted: REFS1:0 and MUX3:0. Must match
#: avr::kAdcSelection, as the two below must match kAdcSelections and
#: kAdcNoAnswer.
ADC_SELECTION = 0xCF
ADC_SELECTIONS = 256
ADC_NO_ANSWER = 0xFFFF

#: The largest code ten bits hold.
ADC_MAX_CODE = 0x3FF

#: The least data a machine can have: SREG, at 0x5F, is the last register the
#: core uses without being asked. `kSmallestData` in cpu.h.
SMALLEST_DATA = 0x60
#: `kLargestData` and `kLargestProgram`, there.
LARGEST_DATA = 0x10000
LARGEST_PROGRAM = 1 << 22

#: How many registers `in` and `out` reach.
IO_SIZE = 0x40

#: How many program words a `HostFault` shows from where its step began: the
#: longest AVR instruction (LDS, STS, JMP, CALL) is two.
FAULT_WORDS = 2

#: How ctypes words an access violation that WROTE (its SetException formats
#: "exception: access violation writing 0x..."). A wild write in the core may
#: have landed anywhere in this process, not only in the machine a reload
#: replaces, so a `HostFault` from one says to restart the process instead.
WILD_WRITE = "access violation writing"


class AbiError(Exception):
    """The library is missing, or does not match this binding."""


class Unimplemented(AbiError):
    """An encoding this core does not implement. The machine is untouched."""


class MemoryFault(AbiError):
    """A refused access: outside the sized space, or one a peripheral cannot
    answer."""


class HostFault(AbiError):
    """The core's own code faulted on the host while executing an instruction.

    A divide error or an access violation in the C++, which is a bug in the
    core and never in the firmware. On Windows ctypes catches the structured
    exception around the foreign call and raises `OSError`; `Cpu.step` raises
    this from it and `Cpu.run` returns it, so a caller that stops on
    `AbiError` -- `webui/api.py` does -- stops here too instead of losing the
    request. The machine is left
    part-way through an instruction, PC included, and should be loaded again
    rather than stepped (OH-223).

    **Windows only.** On Linux the same fault is a signal, SIGFPE or SIGSEGV,
    that ctypes does not catch, and the process ends before this can be
    raised. OH-223's note records why nothing is done about that here.
    """

    def __init__(self, message: str, at: int | None,
                 code: tuple[int, ...], left: int | None) -> None:
        super().__init__(message)
        #: The word the step began at, or None if reading that back faulted.
        self.at = at
        #: The first `FAULT_WORDS` program words there, or as many as were
        #: read before reading them faulted or program memory ended.
        self.code = code
        #: The word the core left the PC at, or None if reading it faulted.
        self.left = left


_SIGNATURES = {
    "avr_abi_version": ([], ctypes.c_int),
    "avr_new": ([], ctypes.c_void_p),
    "avr_free": ([ctypes.c_void_p], None),
    "avr_reset": ([ctypes.c_void_p], None),
    "avr_configure": ([ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint32], None),
    "avr_map_timer16": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32]
        + [ctypes.c_uint16, ctypes.c_uint8] * 2,
        ctypes.c_int,
    ),
    "avr_map_compare_timer": (
        [ctypes.c_void_p] + [ctypes.c_uint16] * 7 + [ctypes.c_uint32] * 3
        + [ctypes.POINTER(ctypes.c_uint16)]
        + [ctypes.c_uint16, ctypes.c_uint8] * 2,
        ctypes.c_int,
    ),
    "avr_map_usart": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint8, ctypes.c_uint8],
        ctypes.c_int,
    ),
    "avr_usart_output": (
        [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32],
        ctypes.c_uint32,
    ),
    "avr_map_twi": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint16, ctypes.c_uint32],
        ctypes.c_int,
    ),
    "avr_map_watchdog": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint32,
         ctypes.c_uint32, ctypes.c_int],
        ctypes.c_int,
    ),
    "avr_map_port": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16],
        ctypes.c_int,
    ),
    "avr_drive_port": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint8, ctypes.c_uint8],
        ctypes.c_int,
    ),
    "avr_map_eeprom": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint16, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
         ctypes.c_uint32],
        ctypes.c_int,
    ),
    "avr_hold_port": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint8, ctypes.c_uint8,
         ctypes.c_uint8],
        ctypes.c_int,
    ),
    "avr_map_adc": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint32],
        ctypes.c_int,
    ),
    "avr_hold_adc": (
        [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint16)], ctypes.c_int
    ),
    "avr_map_adc_pad": (
        [ctypes.c_void_p, ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint8],
        ctypes.c_int,
    ),
    "avr_map_spi": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint16,
         ctypes.c_uint16, ctypes.c_uint8, ctypes.c_uint32],
        ctypes.c_int,
    ),
    "avr_spi_output": (
        [ctypes.c_void_p, ctypes.POINTER(ctypes.c_uint8), ctypes.c_uint32],
        ctypes.c_uint32,
    ),
    "avr_map_external_interrupt": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint8,
         ctypes.c_uint32, ctypes.c_uint16, ctypes.c_uint8, ctypes.c_uint16],
        ctypes.c_int,
    ),
    "avr_map_pin_change": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint8,
         ctypes.c_uint32, ctypes.c_uint16, ctypes.c_uint16, ctypes.c_uint8],
        ctypes.c_int,
    ),
    "avr_interrupt_inhibited": ([ctypes.c_void_p], ctypes.c_int),
    "avr_program_words": ([ctypes.c_void_p], ctypes.c_uint32),
    "avr_data_bytes": ([ctypes.c_void_p], ctypes.c_uint32),
    "avr_read_program": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint16)],
        ctypes.c_int,
    ),
    "avr_write_program": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_uint16], ctypes.c_int
    ),
    "avr_read_data": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.POINTER(ctypes.c_uint8)],
        ctypes.c_int,
    ),
    "avr_write_data": (
        [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint8], ctypes.c_int
    ),
    "avr_write_program_block": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint8),
         ctypes.c_uint32],
        ctypes.c_int,
    ),
    "avr_reg": ([ctypes.c_void_p, ctypes.c_uint8], ctypes.c_uint8),
    "avr_set_reg": ([ctypes.c_void_p, ctypes.c_uint8, ctypes.c_uint8], None),
    "avr_sreg": ([ctypes.c_void_p], ctypes.c_uint8),
    "avr_sp": ([ctypes.c_void_p], ctypes.c_uint16),
    "avr_pc": ([ctypes.c_void_p], ctypes.c_uint32),
    "avr_set_pc": ([ctypes.c_void_p, ctypes.c_uint32], None),
    "avr_executed": ([ctypes.c_void_p], ctypes.c_uint64),
    "avr_step": ([ctypes.c_void_p], ctypes.c_int),
    "avr_run": (
        [ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(ctypes.c_uint32)],
        ctypes.c_int,
    ),
    "avr_step_entry": ([ctypes.c_void_p], ctypes.c_uint32),
    "avr_fault_address": ([ctypes.c_void_p], ctypes.c_uint32),
    "avr_fault_was_program": ([ctypes.c_void_p], ctypes.c_int),
    "avr_fault_reason": ([ctypes.c_void_p], ctypes.c_char_p),
}

_library: ctypes.CDLL | None = None


def load(build_if_missing: bool = True) -> ctypes.CDLL:
    """Load the shared library once, checking it matches this binding."""
    global _library
    if _library is not None:
        return _library

    try:
        path = ensure_built("avr") if build_if_missing else library_path("avr")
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
                f"{path.name} exports no {name!r}. The library is older than "
                f"this binding, or built from a different abi.h."
            ) from exc
        function.argtypes = argtypes
        function.restype = restype

    reported = library.avr_abi_version()
    if reported != ABI_VERSION:
        raise AbiError(
            f"library ABI version {reported}, this binding expects {ABI_VERSION}"
        )

    _library = library
    return library


class Cpu:
    """One AVR, freed when the context exits."""

    def __init__(self, build_if_missing: bool = True) -> None:
        self._lib = load(build_if_missing)
        self._handle = self._lib.avr_new()
        if not self._handle:
            raise AbiError("avr_new returned null")

    def __enter__(self) -> Cpu:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def close(self) -> None:
        if self._handle:
            self._lib.avr_free(self._handle)
            self._handle = None

    # --- the two spaces ---------------------------------------------------

    def configure(self, program_words: int, data_bytes: int) -> None:
        """Size program and data memory.

        `program_words` counts 16-bit WORDS, because that is what the PC
        counts. An ATmega328P is 16,384 words of flash and 0x0900 bytes of data
        -- the latter covering the register file, the IO window and 2 KB of
        SRAM, which is why it is one span rather than three.
        """
        if not (0 <= program_words <= LARGEST_PROGRAM
                and SMALLEST_DATA <= data_bytes <= LARGEST_DATA):
            raise AbiError(
                f"cannot size a machine with {program_words} words of program "
                f"and {data_bytes} bytes of data: an AVR has at most "
                f"{LARGEST_PROGRAM} words, and from {SMALLEST_DATA} bytes, "
                f"which SREG needs, to {LARGEST_DATA}"
            )
        self._lib.avr_configure(self._handle, program_words, data_bytes)

    def map_compare_timer(
        self,
        *,
        counter: int,
        control_a: int,
        control_b: int,
        compare_a: int,
        compare_b: int,
        flag: int,
        enable: int,
        compare_a_vector: int,
        compare_b_vector: int,
        overflow_vector: int,
        prescalers: Sequence[int],
        pad_a: tuple[int, int] = (0, 0),
        pad_b: tuple[int, int] = (0, 0),
    ) -> None:
        """Give the machine an 8-bit timer. Call after `configure`, which
        drops it; one whose counter is already mapped is replaced.

        Keyword-only, because ten integers in a row is ten chances to swap two
        of them and every one would be a plausible address. `counter` to
        `enable` are DATA addresses and the vectors are WORD addresses -- the
        two spaces overlap on this machine, so neither name is a default.

        `prescalers` is instructions per tick for each of the eight values of
        the clock select bits, 0 where they stop the counter. `pad_a` and
        `pad_b` are where OCnA and OCnB are read, each a PINx address and the
        pad's bit mask in it; a mask of 0 is a pad that is not wired up.
        """
        addresses = (counter, control_a, control_b, compare_a, compare_b,
                     flag, enable)
        pads = (*pad_a, *pad_b)
        vectors = (compare_a_vector, compare_b_vector, overflow_vector)
        # Checked here as well as in C, for the reason `map_port` gives.
        inside = (all(0 <= address < self.data_bytes
                      for address in (*addresses, pad_a[0], pad_b[0]))
                  and all(0 <= mask <= 0xFF for mask in (pad_a[1], pad_b[1]))
                  and all(0 <= word < self.program_words for word in vectors)
                  and len(prescalers) == 8
                  and all(0 <= count <= 0xFFFF for count in prescalers))
        if not inside or not self._lib.avr_map_compare_timer(
                self._handle, *addresses, *vectors,
                (ctypes.c_uint16 * 8)(*prescalers), *pads):
            raise AbiError(
                f"cannot map an 8-bit timer with registers "
                f"{[f'0x{address:04x}' for address in addresses]} in "
                f"{self.data_bytes} bytes of data, vectors "
                f"{[f'0x{word:04x}' for word in vectors]} in "
                f"{self.program_words} words of program, and prescalers "
                f"{list(prescalers)}, which must be eight, each 0 or a power "
                f"of two, and pads read at 0x{pad_a[0]:04x} mask "
                f"0x{pad_a[1]:02x} and 0x{pad_b[0]:04x} mask 0x{pad_b[1]:02x}"
            )

    def map_timer16(
        self,
        *,
        registers: int,
        flag: int,
        enable: int,
        capture_vector: int,
        compare_a_vector: int,
        compare_b_vector: int,
        overflow_vector: int,
        pad_a: tuple[int, int] = (0, 0),
        pad_b: tuple[int, int] = (0, 0),
    ) -> None:
        """Give the machine a 16-bit timer. Call after `configure`.

        `registers` is the DATA address of TCCRnA, which the rest of the block
        follows. `flag` and `enable` are DATA addresses too, and the vectors
        are WORD addresses. The pads and the keywords are as in
        `map_compare_timer`.
        """
        # Checked here as well as in C, for the reason `map_port` gives.
        inside = (all(0 <= address < self.data_bytes
                      for address in (registers, flag, enable, pad_a[0], pad_b[0]))
                  and all(0 <= mask <= 0xFF for mask in (pad_a[1], pad_b[1]))
                  and all(0 <= vector < self.program_words for vector in (
                      capture_vector, compare_a_vector, compare_b_vector,
                      overflow_vector)))
        if not inside or not self._lib.avr_map_timer16(
                self._handle, registers, flag, enable, capture_vector,
                compare_a_vector, compare_b_vector, overflow_vector,
                *pad_a, *pad_b):
            raise AbiError(
                f"cannot map a 16-bit timer with registers=0x{registers:04x}, "
                f"flag=0x{flag:04x}, enable=0x{enable:04x} in "
                f"{self.data_bytes} bytes of data, vectors "
                f"0x{capture_vector:04x}, 0x{compare_a_vector:04x}, "
                f"0x{compare_b_vector:04x} and 0x{overflow_vector:04x} in "
                f"{self.program_words} words of program, and pads read at "
                f"0x{pad_a[0]:04x} mask 0x{pad_a[1]:02x} and "
                f"0x{pad_b[0]:04x} mask 0x{pad_b[1]:02x}"
            )

    def map_usart(
        self,
        *,
        data: int,
        status: int,
        control: int,
        enable_bit: int,
        ready_mask: int,
    ) -> None:
        """Give the machine a USART. Call after `configure`, which drops it.

        Keyword-only for the reason `map_compare_timer` is.
        UCSRnC is taken to be at `status` + 2 and has to fit as well.
        """
        # Checked here as well as in C, for the reason `map_port` gives.
        inside = (all(0 <= address < self.data_bytes
                      for address in (data, status, control))
                  and 0 <= enable_bit <= 7 and 0 <= ready_mask <= 0xFF)
        if not inside or not self._lib.avr_map_usart(
                self._handle, data, status, control, enable_bit, ready_mask):
            raise AbiError(
                f"cannot map a usart with data=0x{data:04x}, "
                f"status=0x{status:04x}, control=0x{control:04x} in "
                f"{self.data_bytes} bytes of data, enable_bit={enable_bit}, "
                f"ready_mask=0x{ready_mask:02x}"
            )

    def usart_output(self) -> bytes:
        """Everything transmitted, oldest byte first.

        Asked for its length first and read second rather than guessing a
        buffer size: the C side returns the true length either way, so output
        that grew between the two calls is caught by the second call's own
        return rather than silently truncated. Same arrangement as
        `core.cortexm0.abi.Cpu.stream`.
        """
        return self._sent(self._lib.avr_usart_output)

    def _sent(self, output) -> bytes:
        length = output(self._handle, None, 0)
        if length == 0:
            return b""
        buffer = (ctypes.c_uint8 * length)()
        output(self._handle, buffer, length)
        return bytes(buffer)

    def map_twi(
        self,
        *,
        status: int,
        address: int,
        data: int,
        control: int,
        vector: int,
    ) -> None:
        """Give the machine a TWI on an empty bus. Call after `configure`.

        TWSR, TWAR, TWDR and TWCR as DATA addresses, and `vector` as a WORD
        address. Keyword-only for the reason `map_compare_timer` is.
        """
        # Checked here as well as in C, for the reason `map_port` gives.
        inside = all(0 <= register < self.data_bytes
                     for register in (status, address, data, control))
        if (not inside or not 0 <= vector < self.program_words
                or not self._lib.avr_map_twi(
                    self._handle, status, address, data, control, vector)):
            raise AbiError(
                f"cannot map a TWI with status=0x{status:04x}, "
                f"address=0x{address:04x}, data=0x{data:04x}, "
                f"control=0x{control:04x} in {self.data_bytes} bytes of data, "
                f"vector=0x{vector:04x} in {self.program_words} words of "
                f"program: each must be inside it and no two registers the same"
            )

    def map_watchdog(self, *, control: int, status: int, vector: int,
                     instructions: int, bootloader_clears: bool = False) -> None:
        """Give the machine a watchdog. Call after `configure`.

        `control` is WDTCSR and `status` is MCUSR, both DATA addresses;
        `vector` is a WORD address. `instructions` is the shortest time-out.
        `bootloader_clears` makes a restart leave both registers at zero, as
        Optiboot does; without it WDRF and WDE read set, as on a bare chip.
        """
        # Checked here for `map_port`'s reason: ctypes cuts each to its width.
        inside = (all(0 <= address < min(self.data_bytes, 0x1_0000)
                      for address in (control, status))
                  and 0 <= vector < self.program_words
                  and 0 < instructions <= 0xFFFF_FFFF)
        if not inside or not self._lib.avr_map_watchdog(
                self._handle, control, status, vector, instructions,
                bootloader_clears):
            raise AbiError(
                f"cannot map a watchdog with control=0x{control:04x}, "
                f"status=0x{status:04x} in {self.data_bytes} bytes of data, "
                f"vector=0x{vector:04x} in {self.program_words} words of "
                f"program, instructions={instructions}"
            )

    def map_port(self, *, pin: int, direction: int, output: int) -> None:
        """Make PINx read the level on each pin. Call after `configure`.

        All three are DATA addresses: PINx, DDRx and PORTx. Keyword-only for
        the reason `map_compare_timer` is.
        """
        # Checked here as well as in C, because ctypes keeps the low 16 bits
        # of an address and C would be asked about a different one.
        inside = all(0 <= address < self.data_bytes
                     for address in (pin, direction, output))
        if not inside or not self._lib.avr_map_port(
                self._handle, pin, direction, output):
            raise AbiError(
                f"cannot map a port with pin=0x{pin:04x}, "
                f"direction=0x{direction:04x}, output=0x{output:04x} in "
                f"{self.data_bytes} bytes of data: each must be inside it and "
                f"no two the same, after `configure`"
            )

    def drive_port(self, pin: int, *, driven: int, levels: int) -> None:
        """Hold the pins set in `driven` at their bits of `levels`.

        `pin` is the PINx address the port was mapped by. A bit clear in
        `driven` is a pin held at no level, so each call is a whole statement
        of the levels. It survives `reset`. A voltage from `hold_port` is a
        statement of its own, and decides a pin that has both.
        """
        if not (0 <= driven <= 0xFF and 0 <= levels <= 0xFF):
            raise AbiError(
                f"a port is eight pins: driven=0x{driven:x}, "
                f"levels=0x{levels:x}"
            )
        # The bounds check is `map_port`'s, for the same reason.
        if not 0 <= pin < self.data_bytes or not self._lib.avr_drive_port(
                self._handle, pin, driven, levels):
            raise AbiError(f"no port is mapped with pin=0x{pin:04x}")

    def map_eeprom(
        self,
        *,
        control: int,
        data: int,
        address_low: int,
        address_high: int,
        vector: int,
        write_steps: int,
        split_steps: int,
        size: int,
    ) -> None:
        """Give the machine `size` erased bytes of EEPROM. Call after `configure`.

        The registers are DATA addresses and `vector` is a WORD address.
        `write_steps` is how many instructions an erase and write takes, and
        `split_steps` how many either takes alone. The cells survive `reset`.
        Keyword-only for the reason `map_compare_timer` is.
        """
        # Checked here as well as in C for the reason `map_port` gives.
        inside = (
            all(0 <= address < self.data_bytes
                for address in (control, data, address_low, address_high))
            and 0 <= vector < self.program_words
            and all(0 < count < 1 << 32
                    for count in (write_steps, split_steps, size))
        )
        if not inside or not self._lib.avr_map_eeprom(
                self._handle, control, data, address_low, address_high,
                vector, write_steps, split_steps, size):
            raise AbiError(
                f"cannot map an EEPROM with control=0x{control:04x}, "
                f"data=0x{data:04x}, address_low=0x{address_low:04x}, "
                f"address_high=0x{address_high:04x} in {self.data_bytes} bytes "
                f"of data, vector=0x{vector:04x} in {self.program_words} words "
                f"of program, write_steps={write_steps}, "
                f"split_steps={split_steps}, size={size}: each register must "
                f"be inside and no two the same, and the size a power of two "
                f"up to 65536"
            )

    def hold_port(self, pin: int, *, held: int, high: int, low: int) -> None:
        """Say the pins set in `held` are at a voltage, reading as given.

        A held pin in neither `high` nor `low` is between the input levels, and
        reads as an open pin does. `hold_adc` has what each converts to. A whole
        statement that survives `reset`, apart from `drive_port`'s: a pin named
        by both is at its voltage.
        """
        if not 0 <= held <= 0xFF or high & low or (high | low) & ~held:
            raise AbiError(
                f"a port is eight pins, and one held at a voltage reads high, "
                f"low or neither: held=0x{held:x}, high=0x{high:x}, "
                f"low=0x{low:x}"
            )
        # The bounds check is `map_port`'s, for the same reason.
        if not 0 <= pin < self.data_bytes or not self._lib.avr_hold_port(
                self._handle, pin, held, high, low):
            raise AbiError(f"no port is mapped with pin=0x{pin:04x}")

    def map_adc(self, *, data: int, control: int, mux: int, vector: int) -> None:
        """Give the machine an ADC. Call after `configure`, which drops it.

        `data` is ADCL and ADCH is the byte after it; `control` is ADCSRA and
        ADCSRB is the byte after it; `mux` is ADMUX. All are DATA addresses, and
        `vector` is a WORD address. Until `hold_adc` says what is on the pins,
        no selection has an answer.
        """
        # The bounds check is `map_port`'s, for the same reason.
        inside = (all(0 <= address < self.data_bytes
                      for address in (data, control, mux))
                  and 0 <= vector < self.program_words)
        if not inside or not self._lib.avr_map_adc(
                self._handle, data, control, mux, vector):
            raise AbiError(
                f"cannot map an ADC with data=0x{data:04x} and the byte after "
                f"it, control=0x{control:04x} and the byte after it, "
                f"mux=0x{mux:04x} in {self.data_bytes} bytes of data, "
                f"vector=0x{vector:04x} in {self.program_words} words of "
                f"program: each must be inside its space and no two registers "
                f"the same"
            )

    def hold_adc(self, codes: typing.Mapping[int, int]) -> None:
        """Say what the ADC converts each selection to.

        Keyed by the REFS and MUX bits of ADMUX. Each call says everything: a
        selection left out has no answer, and starting a conversion on it raises
        `MemoryFault` with the reason. It survives `reset`. A channel
        `map_adc_pad` gave a pad uses its code only as that says.
        """
        table = (ctypes.c_uint16 * ADC_SELECTIONS)(
            *[ADC_NO_ANSWER] * ADC_SELECTIONS)
        for selection, code in codes.items():
            if selection & ~ADC_SELECTION or not 0 <= code <= ADC_MAX_CODE:
                raise AbiError(
                    f"ADMUX selection 0x{selection:x} cannot convert to {code}: "
                    f"a selection is REFS1:0 and MUX3:0 only, and a code is 0 "
                    f"to {ADC_MAX_CODE}"
                )
            table[selection] = code
        if not self._lib.avr_hold_adc(self._handle, table):
            raise AbiError("no ADC is mapped")

    def map_adc_pad(self, channel: int, *, pin: int, bit: int) -> None:
        """Say that `channel`, MUX3:0, converts this bit of the port at `pin`.

        It then converts its `hold_adc` code only while `hold_port` holds the
        pin and the program does not drive it, and otherwise the level the pin
        reads. Call after `map_adc`, which drops every one.
        """
        # Checked here as well as in C, for the reason `map_port` gives.
        inside = (0 <= channel <= 0x0F and 0 <= bit <= 7
                  and 0 <= pin < self.data_bytes)
        if not inside or not self._lib.avr_map_adc_pad(
                self._handle, channel, pin, bit):
            raise AbiError(
                f"cannot give ADC channel {channel} bit {bit} of a port with "
                f"pin=0x{pin:04x}: the ADC and the port must be mapped, the "
                f"channel 0 to 15 and the bit 0 to 7"
            )

    def map_spi(
        self,
        *,
        control: int,
        status: int,
        data: int,
        miso_pin: int,
        miso_bit: int,
        vector: int,
    ) -> None:
        """Give the machine an SPI master. Call after `map_port`.

        `miso_pin` is the PINx address of the port MISO is on, `miso_bit` its
        bit there, and `vector` a WORD address. Keyword-only for the reason
        `map_compare_timer` is.
        """
        # Checked here as well as in C for `map_port`'s reason, and the bit
        # because ctypes keeps only the low 8 of it.
        inside = all(0 <= address < self.data_bytes
                     for address in (control, status, data, miso_pin))
        if (not inside or not 0 <= miso_bit <= 7
                or not 0 <= vector < self.program_words
                or not self._lib.avr_map_spi(
                    self._handle, control, status, data, miso_pin, miso_bit,
                    vector)):
            raise AbiError(
                f"cannot map an spi with control=0x{control:04x}, "
                f"status=0x{status:04x}, data=0x{data:04x} in "
                f"{self.data_bytes} bytes of data, with miso bit {miso_bit} "
                f"of pin=0x{miso_pin:04x} and vector=0x{vector:04x} in "
                f"{self.program_words} words of program: each must be inside "
                f"it, no two registers the same, and the pin a mapped port's"
            )

    def spi_output(self) -> bytes:
        """Every byte the SPI has sent, read as `usart_output` is."""
        return self._sent(self._lib.avr_spi_output)

    def map_external_interrupt(
        self,
        *,
        flag: int,
        enable: int,
        bit: int,
        vector: int,
        pin: int,
        pin_bit: int,
        sense: int,
    ) -> None:
        """Make one pin raise INT0 or INT1. Call after its port's `map_port`.

        `flag`, `enable`, `pin` and `sense` are DATA addresses -- EIFR, EIMSK,
        PINx and EICRA -- and `vector` is a WORD address.
        """
        self._map_interrupt(
            self._lib.avr_map_external_interrupt,
            data=(flag, enable, pin, sense), bits=(bit, pin_bit),
            vector=vector,
            arguments=(flag, enable, bit, vector, pin, pin_bit, sense),
        )

    def map_pin_change(
        self,
        *,
        flag: int,
        enable: int,
        bit: int,
        vector: int,
        pin: int,
        mask: int,
        last_bit: int,
    ) -> None:
        """Make a port's pins raise its pin change interrupt, either edge.

        `mask` is the PCMSKn that names the pins watched, and `last_bit` the
        highest bit it has: those past it read zero. `flag` and `enable` are
        PCIFR and PCICR, and the rest is `map_external_interrupt`'s.
        """
        self._map_interrupt(
            self._lib.avr_map_pin_change,
            data=(flag, enable, pin, mask), bits=(bit, last_bit),
            vector=vector,
            arguments=(flag, enable, bit, vector, pin, mask, last_bit),
        )

    def _map_interrupt(self, call, *, data: tuple[int, ...],
                       bits: tuple[int, ...], vector: int,
                       arguments: tuple[int, ...]) -> None:
        # The bounds are checked here for `map_port`'s reason: ctypes would
        # hand C a different number.
        inside = (all(0 <= address < self.data_bytes for address in data)
                  and all(0 <= bit <= 7 for bit in bits)
                  and 0 <= vector < self.program_words)
        if not inside or not call(self._handle, *arguments):
            raise AbiError(
                f"cannot map an interrupt with data addresses "
                f"{', '.join(f'0x{address:04x}' for address in data)} in "
                f"{self.data_bytes} bytes, bits {bits}, vector=0x{vector:04x} "
                f"in {self.program_words} words of program: each must be in "
                f"range and the pin a mapped port's"
            )

    @property
    def interrupt_inhibited(self) -> bool:
        """True while the instruction that set I protects the next one.

        One instruction runs after that one before an interrupt can be taken.
        Exposed so a test can ask for the rule itself: without it, showing the
        rule takes a second source left pending while a handler returns.
        """
        return bool(self._lib.avr_interrupt_inhibited(self._handle))

    @property
    def program_words(self) -> int:
        return int(self._lib.avr_program_words(self._handle))

    @property
    def data_bytes(self) -> int:
        return int(self._lib.avr_data_bytes(self._handle))

    # These check what ctypes would cut to the argument's width, and the core
    # checks the rest against the size of the space.

    def read_program(self, address: int) -> int:
        out = ctypes.c_uint16()
        if not 0 <= address < 1 << 32 or not self._lib.avr_read_program(
                self._handle, address, ctypes.byref(out)):
            raise MemoryFault(self._fault_message(address, program=True))
        return int(out.value)

    def write_program(self, address: int, value: int) -> None:
        if not 0 <= value <= 0xFFFF:
            raise AbiError(f"0x{value:x} does not fit in a word of program")
        if not 0 <= address < 1 << 32 or not self._lib.avr_write_program(
                self._handle, address, value):
            raise MemoryFault(self._fault_message(address, program=True))

    def write_program_block(self, address: int, data: bytes) -> None:
        """Load a compiled image. `data` is little-endian words, which is what
        avr-objcopy emits, and an odd length is refused rather than rounded."""
        if len(data) % 2:
            raise AbiError(
                f"a program image is whole words: {len(data)} bytes is half of "
                f"one, and which half is a question this cannot answer"
            )
        buffer = (ctypes.c_uint8 * len(data)).from_buffer_copy(data)
        if not 0 <= address < 1 << 32 or not self._lib.avr_write_program_block(
                self._handle, address, buffer, len(data)):
            raise MemoryFault(
                f"{len(data)} bytes at word {address} does not fit in "
                f"{self.program_words} words of program memory"
            )

    def read_data(self, address: int) -> int:
        out = ctypes.c_uint8()
        if not 0 <= address <= 0xFFFF or not self._lib.avr_read_data(
                self._handle, address, ctypes.byref(out)):
            raise MemoryFault(self._fault_message(address, program=False))
        return int(out.value)

    def write_data(self, address: int, value: int) -> None:
        if not 0 <= value <= 0xFF:
            raise AbiError(f"0x{value:x} does not fit in a byte of data")
        if not 0 <= address <= 0xFFFF or not self._lib.avr_write_data(
                self._handle, address, value):
            raise MemoryFault(self._fault_message(address, program=False))

    def read_io(self, address: int) -> int:
        """A register by its `in`/`out` address rather than its data address."""
        return self.read_data(self._io_address(address))

    def write_io(self, address: int, value: int) -> None:
        self.write_data(self._io_address(address), value)

    def _io_address(self, address: int) -> int:
        if not 0 <= address < IO_SIZE:
            raise MemoryFault(
                f"0x{address:02x} is outside the {IO_SIZE} registers `in` and "
                f"`out` reach"
            )
        return IO_BASE + address

    # --- state ------------------------------------------------------------

    # Checked here for `map_port`'s reason: ctypes would cut each number to
    # its argument's width and the core would be asked about a different one.
    # The core answers 0 past r31, which would pass for a register's value.

    def reg(self, index: int) -> int:
        self._check_register(index)
        return int(self._lib.avr_reg(self._handle, index))

    def set_reg(self, index: int, value: int) -> None:
        self._check_register(index)
        if not 0 <= value <= 0xFF:
            raise AbiError(f"0x{value:x} does not fit in a register")
        self._lib.avr_set_reg(self._handle, index, value)

    def _check_register(self, index: int) -> None:
        if not 0 <= index < 32:
            raise AbiError(f"no register {index}: this machine has r0 to r31")

    @property
    def sreg(self) -> int:
        return int(self._lib.avr_sreg(self._handle))

    def flag(self, name: str) -> bool:
        """One SREG flag by letter -- `cpu.flag("Z")`."""
        try:
            bit = FLAGS[name]
        except KeyError:
            raise AbiError(
                f"unknown flag {name!r}; expected one of {sorted(FLAGS)}"
            ) from None
        return bool(self.sreg & (1 << bit))

    @property
    def sp(self) -> int:
        return int(self._lib.avr_sp(self._handle))

    @property
    def pc(self) -> int:
        """In WORDS, as the machine counts it."""
        return int(self._lib.avr_pc(self._handle))

    @pc.setter
    def pc(self, value: int) -> None:
        # A PC past the end of the program is allowed: the step that fetches
        # from it is what refuses.
        if not 0 <= value < 1 << 32:
            raise AbiError(f"0x{value:x} does not fit in the PC")
        self._lib.avr_set_pc(self._handle, value)

    def executed(self) -> int:
        return int(self._lib.avr_executed(self._handle))

    def reset(self) -> None:
        self._lib.avr_reset(self._handle)

    # --- running ----------------------------------------------------------

    def step(self) -> None:
        """One instruction, or raise saying why not.

        On `Unimplemented` the machine is untouched, PC included, so the
        message can name the word that stopped it -- and on a variable-length
        encoding that matters more than on Arm, because resuming from the wrong
        offset runs a program nobody wrote.

        A host fault in the core raises `HostFault`, chained from the
        `OSError` ctypes raised. A closed Cpu is refused first: the core would
        fault on its null handle, and that is not a bug in the core.
        """
        if not self._handle:
            raise AbiError("this Cpu has been closed")
        try:
            result = self._lib.avr_step(self._handle)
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
                result = self._lib.avr_run(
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
        if result == UNIMPLEMENTED:
            at = self.pc
            raise Unimplemented(
                f"no implementation for 0x{self.read_program(at):04x} at word "
                f"0x{at:04x} (byte 0x{at * 2:04x})"
            )
        address = int(self._lib.avr_fault_address(self._handle))
        program = bool(self._lib.avr_fault_was_program(self._handle))
        raise MemoryFault(self._fault_message(address, program))

    def _host_fault(self, fault: OSError) -> HostFault:
        """The `HostFault` for `fault`: the word the step began at, the
        program words there, and where the core left the PC.

        The core advances the PC before executing, so after a fault the PC
        names the next instruction; `avr_step_entry` is where the core
        recorded the step began, read only after a fault. (It is not read
        before every step from here: `avr_pc` costs about what `avr_step`
        does, and `run` never comes back here between two steps.)

        Each read back is its own call into the core, and a fault that wrecked
        more than one instruction could fault any of them: each that does is
        said, and what was read before it kept, rather than let a second
        `OSError` replace the one being described.
        """
        failed: list[str] = []
        at: int | None = None
        try:
            at = int(self._lib.avr_step_entry(self._handle))
        except OSError as unreadable:
            failed.append(f"where the step began ({unreadable})")
        code: list[int] = []
        if at is not None:
            try:
                size = self.program_words
                for word in range(at, min(at + FAULT_WORDS, size)):
                    code.append(self.read_program(word))
            except OSError as unreadable:
                failed.append(f"the words there ({unreadable})")
        left: int | None = None
        try:
            left = self.pc
        except OSError as unreadable:
            failed.append(f"the PC ({unreadable})")

        said = [f"avr: the core faulted on the host ({fault}) "
                + (f"in the step that began at word 0x{at:04x} (byte "
                   f"0x{at * 2:04x})" if at is not None else "in a step")]
        if code:
            said.append(f"the first {len(code)} words there are "
                        + " ".join(f"0x{word:04x}" for word in code))
        if left is not None:
            said.append(f"the PC is now word 0x{left:04x}")
        if failed:
            said.append(f"reading back {' and '.join(failed)} faulted as well")
        if WILD_WRITE in str(fault):
            after = ("a write in the core went astray, so this process may be "
                     "damaged beyond the machine: restart it rather than reload")
        else:
            after = ("the machine stopped part-way through the instruction: "
                     "load the image again before running it")
        message = (f"{'; '.join(said)}. That is a bug in core/avr, not in the "
                   f"firmware; {after}.")
        return HostFault(message, at, tuple(code), left)

    def _fault_message(self, address: int, program: bool) -> str:
        reason = self._lib.avr_fault_reason(self._handle).decode()
        if reason:
            return f"the access to 0x{address:04x} was refused: {reason}"
        space = "program" if program else "data"
        size = self.program_words if program else self.data_bytes
        unit = "words" if program else "bytes"
        if 0 <= address < size:
            # Inside it, so a peripheral refused a write and gave no reason.
            return (
                f"the peripheral at 0x{address:04x} refused that write, "
                f"because this model has no true answer to it: see "
                f"`write_data` in core/avr/cpu.cc."
            )
        return (
            f"0x{address:04x} is outside the {size} {unit} of {space} memory. "
            f"This machine has two address spaces and they overlap, so check "
            f"the access meant the one it named."
        )
