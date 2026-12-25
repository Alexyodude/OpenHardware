# OpenHardware - the register-fact importer, and the facts it wrote.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The first half needs nothing but this file: a small SVD, and one fact of it
# changed at a time. The second holds the committed `esp32h2_regs.py` to
# Espressif's pinned SVD and, apart from that, to ESP-IDF v5.5's headers; each
# skips by name without its source.
from __future__ import annotations

import pathlib
import re

import pytest

from tools import import_svd as S
from webui.boards import esp32c6, esp32h2_regs

SMALL = """<?xml version="1.0"?>
<device><size>0x20</size><resetValue>0x0</resetValue><peripherals>
<peripheral><name>PORT0</name><baseAddress>0x60004000</baseAddress><registers>
  <register><name>CTR</name><addressOffset>0x4</addressOffset><resetValue>0x208</resetValue>
    <fields>
      <field><name>START</name><bitOffset>5</bitOffset><bitWidth>1</bitWidth></field>
      <field><name>MODE</name><bitOffset>12</bitOffset><bitWidth>2</bitWidth></field>
      <field><name>DEPTH</name><bitOffset>20</bitOffset><bitWidth>5</bitWidth></field>
    </fields></register>
  <register><dim>3</dim><dimIncrement>0x4</dimIncrement>
    <name>CMD%s</name><addressOffset>0x58</addressOffset></register>
</registers></peripheral>
<peripheral derivedFrom="PORT0"><name>PORT1</name><baseAddress>0x60005000</baseAddress>
</peripheral>
</peripherals></device>
"""


def changed(old: str, new: str) -> S.Block:
    """`SMALL`'s PORT0 with one thing in it different."""
    assert SMALL.count(old) == 1, old
    return S.read_svd(SMALL.replace(old, new))["PORT0"]


def test_a_register_description_is_read():
    port = S.read_svd(SMALL)["PORT0"]
    assert port.base == 0x60004000
    assert [(r.name, r.offset, r.reset) for r in port.registers] == [
        ("CTR", 0x4, 0x208), ("CMD0", 0x58, 0), ("CMD1", 0x5C, 0), ("CMD2", 0x60, 0)]
    assert [(f.name, f.lsb, f.width, f.mask) for f in port.register("CTR").fields] == [
        ("START", 5, 1, 0x20), ("MODE", 12, 2, 0x3000), ("DEPTH", 20, 5, 0x1F00000)]
    assert S.differences(port, port) == []


def test_a_flipped_offset_is_a_difference():
    found = S.differences(S.read_svd(SMALL)["PORT0"], changed(">0x4</addressOffset>",
                                                             ">0x8</addressOffset>"))
    assert len(found) == 1, found
    assert "CTR" in found[0] and "0x4" in found[0] and "0x8" in found[0]


def test_a_flipped_field_is_a_difference():
    for old, new, name in (("<bitOffset>5<", "<bitOffset>6<", "START"),
                           ("<bitWidth>2<", "<bitWidth>3<", "MODE")):
        found = S.differences(S.read_svd(SMALL)["PORT0"], changed(old, new))
        assert len(found) == 1 and "CTR" in found[0] and name in found[0], found


def test_a_flipped_reset_is_a_difference():
    found = S.differences(S.read_svd(SMALL)["PORT0"], changed("0x208", "0x20b"))
    assert len(found) == 1, found
    assert "CTR" in found[0] and "0x208" in found[0] and "0x20b" in found[0]


def test_a_missing_register_is_a_difference_both_ways():
    whole, less = S.read_svd(SMALL)["PORT0"], changed("<dim>3<", "<dim>2<")
    for found in (S.differences(whole, less), S.differences(less, whole)):
        assert len(found) == 1 and "CMD2" in found[0], found


def test_a_derived_block_has_its_parents_registers_at_its_own_base():
    blocks = S.read_svd(SMALL)
    assert blocks["PORT1"].base == 0x60005000
    assert len(blocks["PORT1"].registers) == 4
    assert S.differences(blocks["PORT0"], blocks["PORT1"]) == []


def test_a_file_with_its_own_entities_is_refused():
    with pytest.raises(S.SvdError, match="DOCTYPE"):
        S.read_svd(SMALL.replace("<device>", '<!DOCTYPE d [<!ENTITY a "b">]><device>', 1))


def test_a_form_this_reader_would_drop_is_refused():
    for old, new, said in (
            ("<registers>", "<resetValue>5</resetValue><registers>", "sets a resetValue"),
            ("<registers>", "<registers><cluster/>", "uses <cluster>"),
            ("<register>", '<register derivedFrom="CTR">', "derivedFrom inside"),
            ("<baseAddress>0x60005000</baseAddress>",
             "<baseAddress>0x60005000</baseAddress><registers/>", "adds registers"),
            ('<peripheral derivedFrom="PORT0">',
             '<peripheral derivedFrom="PORT0"><name>PORT2</name>'
             '<baseAddress>0</baseAddress></peripheral>'
             '<peripheral derivedFrom="PORT2">', "derives from a derived one")):
        assert old in SMALL
        with pytest.raises(S.SvdError, match=said):
            S.read_svd(SMALL.replace(old, new, 1))


def test_an_absent_name_is_refused_by_name():
    port = S.read_svd(SMALL)["PORT0"]
    with pytest.raises(S.SvdError, match="PORT0 has no register NOPE"):
        port.register("NOPE")
    with pytest.raises(S.SvdError, match="CTR has no field NOPE"):
        port.register("CTR").field("NOPE")


def test_check_says_skipped_without_the_svd(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(S, "CACHE", tmp_path)
    assert S.main(["--check"]) == S.SKIPPED == 3
    assert "SKIPPED" in capsys.readouterr().out


def test_a_file_that_is_not_the_pinned_one_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "CACHE", tmp_path)
    S.cached("ESP32-H2").write_text(SMALL, encoding="utf-8")
    with pytest.raises(S.SvdError, match="pinned at"):
        S.load("ESP32-H2")


# ---- the pinned files ------------------------------------------------------

def blocks_of(chip: str) -> dict[str, S.Block]:
    if not S.cached(chip).is_file():
        pytest.skip(f"no {S.cached(chip).name}; run python tools/import_svd.py --fetch")
    return S.load(chip)


def test_the_c6s_svd_gives_the_numbers_its_board_has():
    """`esp32c6.py`'s were written from ESP-IDF's headers and have run
    compiled firmware, so the reading rules are held to a second source."""
    blocks = blocks_of("ESP32-C6")
    wrong = {}
    for name in S.WANTED:
        got = S.OVERRIDES.get(("ESP32-C6", name), (S.value("ESP32-C6", name, blocks), ""))[0]
        if got != getattr(esp32c6, name):
            wrong[name] = (hex(got), hex(getattr(esp32c6, name)))
    assert not wrong


def test_a_reset_the_header_contradicts_is_not_written():
    blocks = blocks_of("ESP32-H2")
    svd = S.value("ESP32-H2", "GPIO_IN_SEL_I2C_AT_RESET", blocks)
    assert svd == 60, "the SVD's own number, which selects constant low"
    assert "GPIO_IN_SEL_I2C_AT_RESET = 0x38\n" in S.emit(
        "ESP32-H2", blocks, {"GPIO_IN_SEL_I2C_AT_RESET": 56})
    for name, header in (("GPIO_IN_SEL_I2C_AT_RESET", 60), ("I2C_CTR_AT_RESET", 0x20B)):
        with pytest.raises(S.SvdError, match=f"{name}.*{header:#x} in ESP-IDF"):
            S.emit("ESP32-H2", blocks, {name: header})


def test_two_i2c_selectors_that_reset_apart_are_refused(tmp_path, monkeypatch):
    name = "GPIO_IN_SEL_I2C_AT_RESET"
    monkeypatch.setattr(S, "WANTED", {name: S.WANTED[name]})
    monkeypatch.setattr(S, "header_dir", lambda root, chip: root)

    def header(sda: int) -> None:
        (tmp_path / "gpio_reg.h").write_text("".join(
            f"#define GPIO_FUNC{signal}_IN_SEL_CFG_REG (DR_REG_GPIO_BASE + 0)\n"
            f"/** GPIO_FUNC{signal}_IN_SEL : R/W; bitpos: [5:0]; default: {reset};\n"
            for signal, reset in ((45, 56), (46, sda))), encoding="utf-8")

    header(56)
    assert S.header_resets("ESP32-H2", tmp_path) == {name: 56}
    header(60)
    with pytest.raises(S.SvdError, match="signal 45 to 0x38 and signal 46 to 0x3c"):
        S.header_resets("ESP32-H2", tmp_path)


def test_a_wrong_reset_in_the_svd_needs_an_override(monkeypatch):
    blocks = blocks_of("ESP32-H2")
    monkeypatch.setattr(S, "OVERRIDES", {})
    with pytest.raises(S.SvdError, match="0x3c here and 0x38"):
        S.emit("ESP32-H2", blocks, {"GPIO_IN_SEL_I2C_AT_RESET": 56})


def test_check_passes_the_committed_file_and_fails_an_edited_one(tmp_path, monkeypatch, capsys):
    blocks_of("ESP32-H2")
    assert S.main(["--check"]) == 0
    text = S.GENERATED["ESP32-H2"].read_text(encoding="utf-8")
    assert text.count("I2C_CTR = 0x4\n") == 1
    edited = tmp_path / "esp32h2_regs.py"
    edited.write_text(text.replace("I2C_CTR = 0x4\n", "I2C_CTR = 0x8\n"), encoding="utf-8")
    monkeypatch.setattr(S, "GENERATED", {"ESP32-H2": edited})
    assert S.main(["--check"]) == 1
    assert "is not what the SVD gives" in capsys.readouterr().out


# ---- the headers -----------------------------------------------------------

#: What `reg_base.h` calls each block.
BASES = {"GPIO": "GPIO", "IO_MUX": "IO_MUX", "UART0": "UART", "SYSTIMER": "SYSTIMER",
         "APB_SARADC": "APB_SARADC", "PCR": "PCR", "I2C0": "I2C_EXT0"}

#: The fields whose macro is not the block's prefix and the SVD's name.
FIELD_MACROS = {"IO_MUX_FUN_PD": "FUN_PD", "IO_MUX_FUN_PU": "FUN_PU",
                "GPIO_FUNC_IN_SEL_MASK": "GPIO_FUNC0_IN_SEL",
                "GPIO_SIG_IN_SEL": "GPIO_SIG0_IN_SEL",
                "GPIO_FUNC_OUT_SEL_MASK": "GPIO_FUNC0_OUT_SEL",
                "I2C_COMD_DONE": "I2C_COMMAND0_DONE"}


def test_every_generated_number_is_the_headers():
    """Each base, offset, field and reset of `esp32h2_regs.py`, read a second
    way: out of the C headers ESP-IDF builds with."""
    root = S.idf_root("ESP32-H2")
    if root is None:
        pytest.skip("no ESP-IDF checkout with components/soc/esp32h2/register; "
                    "see docs/esp-idf-reference.md")
    folder = S.header_dir(root, "ESP32-H2")
    texts = {path.name: path.read_text(encoding="utf-8") for path in folder.glob("*_reg.h")}
    bases = (folder / "reg_base.h").read_text(encoding="utf-8")

    def macro(text: str, name: str) -> int:
        found = re.search(rf"^#define\s+{name}(?:\(i\))?\s+.*?(0x[0-9A-Fa-f]+|\b\d+)U?\)?\s*$",
                          text, re.MULTILINE)
        assert found, f"no #define {name}"
        return int(found[1], 0)

    wrong = {}
    resets = S.header_resets("ESP32-H2", root)
    for name, (block, register, field) in S.WANTED.items():
        file, prefix = S.HEADERS.get(block, ("io_mux_reg.h", ""))
        if not register:
            want = macro(bases, f"DR_REG_{BASES[block]}_BASE")
        elif name in resets:
            want = resets[name]
        elif field:
            stem = FIELD_MACROS.get(name, prefix + field)
            shift, width = macro(texts[file], f"{stem}_S"), macro(texts[file], f"{stem}_V")
            want = (shift if name.endswith("_SHIFT") else width if name.endswith("_MASK")
                    else width << shift)
        else:
            form = "PERIPHS_IO_MUX_{}_U" if block == "IO_MUX" else prefix + "{}_REG"
            want = macro(texts[file], form.format(register))
            if name.endswith("_STRIDE"):
                want = macro(texts[file], form.format(register[:-1] + "1")) - want
        if getattr(esp32h2_regs, name) != want:
            wrong[name] = (hex(getattr(esp32h2_regs, name)), hex(want))
    assert not wrong
    assert [S.header_reset(texts["gpio_reg.h"], f"GPIO_FUNC{signal}_IN_SEL_CFG_REG")
            for signal in (45, 46)] == [esp32h2_regs.GPIO_IN_SEL_I2C_AT_RESET] * 2 == [0x38] * 2
    assert pathlib.Path(esp32h2_regs.__file__) == S.GENERATED["ESP32-H2"]


def test_the_checkout_the_page_makes_has_the_headers_written_resets_are_held_to():
    """`docs/esp-idf-reference.md` is how a reader gets the tree, and a generated
    chip it leaves out has its header tests skip and `--write` refuse."""
    page = (S.REPO / "docs" / "esp-idf-reference.md").read_text(encoding="utf-8")
    command = re.search(r"^git sparse-checkout set ((?:.*\\\n)*.*)$", page, re.MULTILINE)
    paths = command[1].replace("\\\n", " ").split()
    missing = [chip for chip in S.GENERATED
               if S.header_dir(pathlib.Path(), chip).parent.parent.as_posix() not in paths]
    assert not missing
