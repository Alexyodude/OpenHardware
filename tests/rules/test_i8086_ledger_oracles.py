# OpenHardware — the i8086 debug cells name an oracle that can answer them.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""OH-348: two `i8086.dbg.*` cells cited an rcontrol command that cannot do it.

`rcontrol dumpr` dumps memory, not CPU registers, and rcontrol has no command
that steps a board (`src/lib/rcontrol.cc`). A cell whose oracle is a channel
that cannot carry the observation can never be proved, only left `planned` or
`in-progress` for ever, and reads as work in hand. Registers are readable
through the core's own ABI (`i8086_get_regs`), and a single step is what each
SST8088 case is, so those are the oracles the cells name now.

The checks read the real ledger, so an edit that puts the old oracle back
fails here.
"""

from __future__ import annotations

import pathlib

from tools.ledger import parse_ledger

REPO = pathlib.Path(__file__).resolve().parents[2]
LEDGER = REPO / "docs" / "features" / "i8086.md"


def _cell(cell_id: str):
    for cell in parse_ledger(LEDGER):
        if cell.id == cell_id:
            return cell
    raise AssertionError(f"{LEDGER}: no cell {cell_id!r}")


def test_register_inspect_does_not_cite_a_memory_dump_as_its_oracle():
    cell = _cell("i8086.dbg.register-inspect")
    assert "dumpr" not in cell.oracle, (
        f"oracle {cell.oracle!r}: dumpr dumps memory, rcontrol has no "
        "command that reads a board's registers"
    )
    assert "SST8088" in cell.oracle, cell.oracle
    assert "i8086_get_regs" in cell.oracle, cell.oracle


def test_step_run_reset_does_not_claim_rcontrol_for_step():
    cell = _cell("i8086.dbg.step-run-reset")
    assert "rcontrol sim" in cell.oracle, cell.oracle  # run and reset
    assert "SST8088" in cell.oracle, (
        f"oracle {cell.oracle!r}: rcontrol has no step command, so step "
        "needs an oracle that does"
    )
    assert "no step" in cell.oracle or "step:" in cell.oracle, cell.oracle


def test_memory_dump_still_cites_dumpf():
    # The one debug cell rcontrol does answer must keep saying so.
    assert _cell("i8086.dbg.memory-dump").oracle == "rcontrol dumpf"
