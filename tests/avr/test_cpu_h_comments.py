# SPDX-License-Identifier: MIT
"""The comment over Cpu::timers_moved_ names the function that clears it (OH-592)."""
import pathlib
import re

CORE = pathlib.Path(__file__).resolve().parents[2] / "core" / "avr"


def test_the_comment_over_timers_moved_names_the_function_that_clears_it():
    source = (CORE / "cpu.cc").read_text(encoding="utf-8")
    pieces = re.split(r"^\w[^\n]*?\bCpu::(\w+)\(", source, flags=re.MULTILINE)
    clears = [name for name, body in zip(pieces[1::2], pieces[2::2])
              if "timers_moved_ = false" in body]
    header = (CORE / "cpu.h").read_text(encoding="utf-8")
    comment = re.search(r"((?:[ \t]*///[^\n]*\n)+)[ \t]*bool timers_moved_", header).group(1)

    assert clears == ["clock_io"]
    assert re.findall(r"`(\w+)`", comment) == clears
