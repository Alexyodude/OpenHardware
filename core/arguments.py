# OpenHardware - refuse an argument ctypes would cut to fit its C type.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""One check of every fixed-width argument a binding passes (OH-565).

ctypes passes an int too wide for a `uint32_t` as its low 32 bits, and says
nothing: a board described with a register at 0x140000000 got one at
0x40000000. An `argtypes` class whose `from_param` refuses is not enough,
because ctypes raises `ArgumentError` in its place, and what runs a board
catches the binding's own `AbiError`.
"""

from __future__ import annotations

import ctypes
from collections.abc import Callable, Iterable

_UNSIGNED = (ctypes.c_uint8, ctypes.c_uint16, ctypes.c_uint32)


def refuse_cut_arguments(library: ctypes.CDLL, names: Iterable[str],
                         error: type[Exception]) -> None:
    """Make each function of `names`, its `argtypes` already set, raise
    `error` before the call for an int its unsigned C type cannot hold."""
    for name in names:
        function = getattr(library, name)
        widths = [(index, 8 * ctypes.sizeof(kind))
                  for index, kind in enumerate(function.argtypes)
                  if kind in _UNSIGNED]
        if widths:
            setattr(library, name, _checked(name, function, widths, error))


def _checked(name: str, function: Callable, widths: list[tuple[int, int]],
             error: type[Exception]) -> Callable:
    def call(*arguments):
        for index, bits in widths:
            value = arguments[index]
            if not 0 <= value < 1 << bits:
                raise error(
                    f"{name}: {value:#x} does not fit in {bits} bits, and "
                    f"ctypes would pass {value & (1 << bits) - 1:#x} without "
                    f"saying so")
        return function(*arguments)
    return call
