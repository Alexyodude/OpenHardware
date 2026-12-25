# OpenHardware - a board described past 32 bits is refused, not cut to fit.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A region, a register or a word a 32-bit core cannot have (OH-565).

`test_wide_addresses.py` holds the calls that read and write memory at an
address; this one the calls a board is described with, and the value a write
carries. ctypes passes only the low bits of an int too wide for its C type,
so `map_register(0x140000000, 1)` mapped 0x40000000 and said nothing.

Every integer of every such call is given, one at a time, a value whose low
bits are a good one's. The good call is made last, to show that the numbers
were refused for their width and nothing else.

**Each binding has its own test**, because each `load()` has to call
`core/arguments.py`. One that does not yet is marked `xfail(strict=True)`, so
the change that makes it do so fails here until it takes the marker off.
"""

from __future__ import annotations

import ctypes
import inspect
import types

import pytest

from core.arguments import refuse_cut_arguments
from core.cortexm0 import abi as cortexm0
from core.riscv32 import abi as riscv32
from tests.webui.test_board_session_fault import library

RAM, WORD = 0x20000000, 0x12345678
#: Plain registers every machine here starts with, and a counter where the
#: core has one.
GATE, EVENT, COMPARE, COUNTER = 0x40000000, 0x40000004, 0x40000008, 0x4000000C
#: What each call describes; nothing is there until it does.
NEW = 0x50000000

#: Arguments that are not a 32-bit number, by the bits they have.
NARROW = {("add_region", "fill"): 8, ("write_halfword", "value"): 16}

ENABLE = {"enable": GATE, "enable_mask": 1}
BOTH = {
    "add_region": {"base": NEW, "size": 0x1000, "executable": True, "fill": 1},
    "map_register": {"address": NEW, "value": 1},
    "map_alias": {"address": NEW, "target": GATE, "op": "set",
                  "readable": True},
    "map_mirror": {"address": NEW, "source": GATE, "invert": False, "mask": 1},
    "map_stream": {"address": NEW, **ENABLE},
    "write_word": {"address": RAM, "value": 1},
}
INPUT = {"address": NEW, "out": GATE, "enable": GATE, "pad_base": GATE,
         "pad_stride": 4, "pads": 1}
CORTEXM0 = {
    **BOTH,
    "map_field": {"address": NEW, "target": GATE, "shift": 1},
    "map_masked": {"address": NEW, "value": 1, "mask": 3},
    "map_constant": {"address": NEW, "value": 1},
    "map_counter": {"address": NEW, "instructions_per_tick": 1, "width": 24},
    "map_compare": {"counter": COUNTER, "compare": COMPARE, "event": EVENT,
                    "irq": 1, **ENABLE},
    "map_overflow": {"counter": COUNTER, "event": EVENT, "irq": 1, **ENABLE},
    "map_counter_tasks": {"counter": COUNTER, "start": NEW, "stop": NEW + 4,
                          "clear": NEW + 8},
    "map_input": {**INPUT, "connect_mask": 1, "connect_value": 1,
                  "pull_mask": 6, "pull_up_value": 6},
    "write_halfword": {"address": RAM, "value": 1},
}
RISCV32 = {
    **BOTH,
    "map_snapshot_counter": {
        "op": NEW, "update_mask": 1, "valid_mask": 2, "low": NEW + 4,
        "high": NEW + 8, "high_mask": 1, **ENABLE, "instructions_per_tick": 1},
    "map_input": {**INPUT, "input_enable": 1, "pull_up": 2, "pull_down": 4},
    "map_sampler": {"control": NEW, "value": 0, "start_mask": 1, "key_mask": 2,
                    "result": GATE, "status": GATE, "done_mask": 1, **ENABLE},
    "map_doorbell": {"address": NEW, "value": 0, "ring_mask": 1,
                     "write_trigger": 1},
    "map_fifo": {"address": NEW, **ENABLE},
}


def held(core: str, ticket: str):
    return pytest.mark.xfail(
        strict=True, raises=AssertionError,
        reason=f"OH-565: the {core} binding still lets ctypes cut what a "
               f"board is described with; core/{core}/abi.py is {ticket}'s")


def machine(core):
    library(core)
    cpu = core.Cpu()
    cpu.add_region(RAM, 0x1000)
    cpu.write_word(RAM, WORD)
    for address in (GATE, EVENT, COMPARE):
        cpu.map_register(address, 1)
    if hasattr(cpu, "map_counter"):
        cpu.map_counter(COUNTER, 1)
    return cpu


def cut_to(value: int, bits: int) -> tuple[int, ...]:
    """Numbers past `bits` bits whose low `bits` bits are `value`, and the
    first number too wide at either end."""
    return (value + (1 << bits), value + (1 << 63), value - (1 << bits),
            1 << bits, -1)


def too_wide(name: str, good: dict):
    """`good` with one of its integers past the bits it has, each in turn."""
    for argument, value in good.items():
        if not isinstance(value, (bool, str)):
            for wide in cut_to(value, NARROW.get((name, argument), 32)):
                yield argument, wide


def refuses_every_number_ctypes_would_cut(core, calls: dict) -> None:
    taken = []
    for name, good in calls.items():
        for argument, wide in too_wide(name, good):
            # A counter's width is refused as `map_counter` documents.
            error = ValueError if argument == "width" else core.AbiError
            with machine(core) as cpu:
                try:
                    getattr(cpu, name)(**{**good, argument: wide})
                except error as refused:
                    said = str(refused)
                    assert f"{abs(wide):x}" in said or str(wide) in said, said
                    assert not cpu.is_mapped(NEW), f"{name} left a register"
                    assert not cpu.in_range(NEW, 1), f"{name} left a region"
                    assert cpu.read_word(RAM) == WORD, f"{name} wrote"
                else:
                    taken.append(f"{name}({argument}={wide:#x})")
        with machine(core) as cpu:
            getattr(cpu, name)(**good)
    assert not taken, "\n".join(taken)


def test_every_describing_call_and_every_argument_of_it_is_listed():
    """So that a call added to a binding is added here."""
    for core, calls in ((cortexm0, CORTEXM0), (riscv32, RISCV32)):
        described = {
            name: list(inspect.signature(method).parameters)[1:]
            for name, method in inspect.getmembers(core.Cpu, callable)
            if name.startswith(("add_", "map_", "write_"))
            and name != "write_block"}  # its data is bytes, not a number
        assert described == {name: list(good) for name, good in calls.items()}


def test_the_check_refuses_the_first_number_too_wide_at_either_end():
    """On a library of its own, so for each width whichever binding uses it."""
    class Refused(Exception):
        """What the binding raises."""

    for kind in (ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint32):
        passed = []
        called = ctypes.CFUNCTYPE(None, ctypes.c_uint64, kind)(
            lambda _, number, passed=passed: passed.append(number))
        toy = types.SimpleNamespace(toy_call=called)
        refuse_cut_arguments(toy, ["toy_call"], Refused)
        top = (1 << 8 * ctypes.sizeof(kind)) - 1
        toy.toy_call(1 << 40, 0)  # its first argument is not one to check
        toy.toy_call(1 << 40, top)
        for wide in (top + 1, -1):
            with pytest.raises(Refused, match=f"toy_call: {wide:#x} "):
                toy.toy_call(0, wide)
        assert passed == [0, top]


@held("cortexm0", "OH-324")
def test_the_cortexm0_binding_refuses_a_board_described_past_32_bits():
    refuses_every_number_ctypes_would_cut(cortexm0, CORTEXM0)


@held("riscv32", "OH-161")
def test_the_riscv32_binding_refuses_a_board_described_past_32_bits():
    refuses_every_number_ctypes_would_cut(riscv32, RISCV32)
