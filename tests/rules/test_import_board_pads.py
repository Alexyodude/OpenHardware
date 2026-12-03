# OpenHardware - the board importer's pad rule and the XIAO files it writes (OH-218).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""What `tools/import_board.py` keeps of a footprint's pads, how it names a
module's pins under `NAME_MARGIN`, and that every committed XIAO board file
is what it writes today (OH-218).

These sit beside `test_import_board.py` rather than in it because that file
is another ticket's to edit; the fixtures they share are imported from it."""

import json
import pathlib

import pytest

from tests.rules.test_import_board import (
    KICAD_LIB,
    MODULE_BOARDS,
    NAMED_UNDERSIDE,
    REPO,
    _has_symbol,
    _kicad,
    _module_board,
    _underside,
)
from tools.import_board import (
    NAME_MARGIN,
    UNDERSIDE,
    BoardImportError,
    build_board,
    read_geometry,
)


#: `_module_footprint`'s lands, `(number, x, y)` in mm.
MODULE_LANDS = (("1", 0.3, 2), ("2", 9.7, 2), ("3", 3, 3), ("4", 7, 5), ("5", 0.3, 6),
                ("6", 3, 5), ("7", 7, 3), ("8", 5, 6.5))


def _symbol_beside(footprint: pathlib.Path, numbers, name="P{}") -> None:
    """The symbol library beside `footprint`, naming pin n `name.format(n)`."""
    root = footprint.stem
    footprint.with_suffix(".kicad_sym").write_text(
        f'(kicad_symbol_lib (symbol "{root}" (symbol "{root}_1_1"'
        + "".join(f' (pin passive line (at 0 0 0) (length 2.54) (name "{name.format(n)}")'
                  f' (number "{n}"))' for n in numbers)
        + ")))",
        encoding="utf-8",
    )


def _module_footprint(tmp_path, lands=MODULE_LANDS, name="P{}") -> pathlib.Path:
    """A 10 x 8 mm module's footprint, with its symbol beside it naming pin
    n `name.format(n)`, `Pn` unless a test says otherwise: castellation lands
    1 and 2 reaching past the F.Fab outline's left and right sides, 5 at its
    left edge where the module carries a back-side pad, and 3, 4, 6, 7 and 8
    wholly inside it. Turned half way round the outline's centre, 3 and 4
    swap places, so do 6 and 7, and so do 2 and 5."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "mod.kicad_mod"
    path.write_text(
        '(footprint "mod" (layer "F.Cu")'
        ' (fp_rect (start 0 0) (end 10 8) (layer "F.Fab"))'
        + "".join(f' (pad "{n}" smd rect (at {x} {y}) (size {1.5 if x < 1 or x > 9 else 1} 1)'
                  f' (layers "F.Cu" "F.Mask"))' for n, x, y in lands)
        + ")",
        encoding="utf-8",
    )
    _symbol_beside(path, (n for n, _, _ in lands), name)
    return path


def test_a_turn_is_taken_where_it_names_exactly_name_margin_more_pins_and_not_one_fewer(
        tmp_path):
    """**`NAME_MARGIN` is 3, and is a margin, not a count** (OH-218). Here the
    module's back-side copper stands, unturned, under pins 3, 4 and 6 on
    their own nets, and turned half way round under none on its own: three
    named to none is taken, and land 5 at the edge is underside. Take away
    pin 6's copper and it is two to none, and refused.

    Seen red (2026-12-03): with `NAME_MARGIN` at 4, and at 2."""
    assert NAME_MARGIN == 3
    three = ((103, 103, "P3"), (107, 105, "P4"), (103, 105, "P6"), (100.3, 106, "P5"))
    taken = tmp_path / "three"
    geometry = read_geometry(_module_footprint(taken), module=_module_board(taken, three))
    assert _underside(geometry) == ["3", "4", "5", "6", "7", "8"]
    refused = tmp_path / "two"
    with pytest.raises(BoardImportError) as caught:
        read_geometry(_module_footprint(refused),
                      module=_module_board(refused, three[:2] + three[3:]))
    assert "names {0: 2, 90: 0, 180: 0, 270: 0}" in str(caught.value), caught.value


def test_a_pin_is_named_by_any_alias_of_its_symbol_pin_in_any_case(tmp_path):
    """**A symbol pin's name is split on `/` and compared without case**
    (OH-218): Seeed's symbol says `GPIO21/D11/RX1` where the module's net
    says `D11`, and the case of one need not be the other's. Each fixture
    here names its pins only one of those ways, and each is placed.

    Seen red (2026-12-03): without `casefold`, the lower-case nets named
    no pin and were refused; without the `/` split, `GPIO3/P3` named none."""
    cases = {
        "lower-case nets": ("P{}", tuple((x, y, net.lower()) for x, y, net in NAMED_UNDERSIDE)),
        "aliased symbol pins": ("GPIO{0}/P{0}", NAMED_UNDERSIDE),
    }
    failed = {}
    for case, (name, back) in cases.items():
        where = tmp_path / case.replace(" ", "-")
        try:
            geometry = read_geometry(_module_footprint(where, name=name),
                                     module=_module_board(where, back))
        except BoardImportError as refused:
            failed[case] = str(refused)
            continue
        if _underside(geometry) != ["3", "4", "5", "6", "7", "8"]:
            failed[case] = _underside(geometry)
    assert not failed, failed


def test_a_module_with_fewer_named_pins_under_it_than_name_margin_is_refused_as_such(
        tmp_path):
    """**Too few pins under the module to name is not a disagreement between
    turns** (OH-218): with two pins inside the outline, no turn can name
    `NAME_MARGIN` more than another however the module's board is drawn, so
    the refusal says that, and says to import without `--module` -- which
    still places those two under the module by the outline alone.

    Seen red (2026-12-03): before this refusal the message counted the
    turns and said none named three more, as if the copper had been
    ambiguous."""
    footprint = _module_footprint(tmp_path, lands=MODULE_LANDS[:4])
    module = _module_board(tmp_path, NAMED_UNDERSIDE[:2])
    with pytest.raises(BoardImportError) as caught:
        read_geometry(footprint, module=module)
    message = str(caught.value)
    assert ("only the pins ['3', '4'] lie wholly inside its F.Fab outline with a "
            "symbol pin name, fewer than the 3 (NAME_MARGIN)") in message, message
    assert "Import it without --module" in message, message
    assert "names {" not in message, message
    assert _underside(read_geometry(footprint)) == ["3", "4"]


def test_a_footprints_smd_pads_are_kept_where_no_through_hole_pad_has_their_number(
        tmp_path):
    """**A DIP footprint's SMD land over a header pin is that pin; an SMD land
    with a number of its own is a pin of its own** (OH-218). Pin 1 is a
    plated hole with an SMD land of its number over it, and is one pad; pin
    2 is an SMD land alone, a castellation, and is kept. Taking through-hole
    pads alone, as the importer did, left the XIAO-nRF54LM20A-DIP with no
    header at all.

    Seen red (2026-12-03): with `pads_of("thru_hole") or pads_of("smd")`,
    pin 2 was dropped."""
    path = tmp_path / "dip.kicad_mod"
    path.write_text(
        '(footprint "dip" (layer "F.Cu")'
        ' (pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))'
        ' (pad "1" smd rect (at 0 0) (size 2 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "2" smd rect (at 0 2.54) (size 2 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "3" thru_hole circle (at 0 5.08) (size 1.6 1.6) (drill 1)'
        ' (layers "*.Cu" "*.Mask")))',
        encoding="utf-8",
    )
    _symbol_beside(path, "123")
    assert sorted(pad.number for pad in read_geometry(path).pads) == ["1", "2", "3"]


def _stacked_footprint(tmp_path, second_holed: bool) -> pathlib.Path:
    """Pad 1 is a plated hole with its own SMD land beside it, and pad 2 is
    an SMD land centred exactly on pad 1's land -- Seeed's MG24 DIP draws
    its 23 and 24 so on 31 and 32. With `second_holed` false, pad 1 has no
    hole either, so two unholed numbers share one centre."""
    path = tmp_path / "stacked.kicad_mod"
    hole = ('(pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1)'
            ' (layers "*.Cu" "*.Mask"))' if second_holed else "")
    path.write_text(
        '(footprint "stacked" (layer "F.Cu")'
        f' {hole}'
        ' (pad "1" smd rect (at 0 0.7) (size 1.4 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "2" smd rect (at 0 0.7) (size 1.4 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "3" smd rect (at 0 5.08) (size 1.4 1.6) (layers "F.Cu" "F.Mask")))',
        encoding="utf-8",
    )
    _symbol_beside(path, "123")
    return path


def test_an_smd_land_centred_on_a_holed_pins_land_is_not_a_pin(tmp_path):
    """**An SMD land that shares its centre with a holed pin's land is that
    pin's copper under a second number** (OH-218), and is not drawn; the
    derivation names it. Seeed's XIAO-MG24-DIP centres its pads 23 and 24 on
    31 and 32's lands, and drawn, the battery pads read SWDIO and RESET.

    Seen red (2026-12-03): without the rule, pad 2 was drawn at pad 1's
    land."""
    geometry = read_geometry(_stacked_footprint(tmp_path, second_holed=True))
    assert sorted(pad.number for pad in geometry.pads) == ["1", "3"]
    assert ("Pad 2 is not drawn: the footprint centres it on a land of pad 1"
            in geometry.derivation), geometry.derivation


def test_two_unholed_pads_on_one_centre_are_refused(tmp_path):
    """With no hole among them there is no pin to give the copper to, so the
    importer says so rather than drawing two pins on one land.

    Seen red (2026-12-03): without the refusal, both were drawn."""
    with pytest.raises(BoardImportError, match=r"puts pads \['1', '2'\] on one centre"):
        read_geometry(_stacked_footprint(tmp_path, second_holed=False))


def test_two_unholed_pads_on_a_holed_pins_land_are_refused_by_name(tmp_path):
    """A holed pin's land shared by two unholed numbers is refused, and the
    refusal names the two with no hole rather than saying none of the three
    has one.

    Seen red (2026-12-03): the message said "none of them has a plated hole"
    of pads 1, 2 and 4, and pad 1 has one."""
    path = tmp_path / "three.kicad_mod"
    path.write_text(
        '(footprint "three" (layer "F.Cu")'
        ' (pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))'
        ' (pad "1" smd rect (at 0 0.7) (size 1.4 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "2" smd rect (at 0 0.7) (size 1.4 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "4" smd rect (at 0 0.7) (size 1.4 1.6) (layers "F.Cu" "F.Mask")))',
        encoding="utf-8",
    )
    _symbol_beside(path, "124")
    with pytest.raises(BoardImportError,
                       match=r"puts pads \['1', '2', '4'\] on one centre, \(0, 0\.7\), "
                             r"and \['2', '4'\] of them have no plated hole"):
        read_geometry(path)


def test_an_unholed_pad_drawn_on_both_faces_is_one_pad(tmp_path):
    """**One number drawn as a land on each face at one centre is one pad**
    (OH-218), not two pins with the same name.

    Seen red (2026-12-03): without the dedupe, pad 2 was kept twice."""
    path = tmp_path / "faces.kicad_mod"
    path.write_text(
        '(footprint "faces" (layer "F.Cu")'
        ' (pad "1" thru_hole circle (at 0 0) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))'
        ' (pad "2" smd rect (at 0 2.54) (size 2 1.6) (layers "F.Cu" "F.Mask"))'
        ' (pad "2" smd rect (at 0 2.54) (size 2 1.6) (layers "B.Cu" "B.Mask"))'
        ' (pad "3" thru_hole circle (at 0 5.08) (size 1.6 1.6) (drill 1)'
        ' (layers "*.Cu" "*.Mask")))',
        encoding="utf-8",
    )
    _symbol_beside(path, "123")
    assert sorted(pad.number for pad in read_geometry(path).pads) == ["1", "2", "3"]


def test_the_xiao_mg24_dip_draws_no_pin_on_its_battery_pads():
    """The vendor's own case: Seeed's XIAO-MG24-DIP centres SMD pads 23 and
    24 on the lands of 31 (BAT) and 32 (GND), whose plated holes beside them
    are the pins. Neither 23 nor 24 is drawn, and 31 and 32 are.

    Seen red (2026-12-03): without the rule, 23 read SWDIO and 24 MG24_EN,
    over the battery pads."""
    geometry = read_geometry(_kicad("XIAO-MG24-DIP"), select=("XIAO-MG24-SMD",))
    numbers = {pad.number for pad in geometry.pads}
    assert {"31", "32"} <= numbers and not {"23", "24"} & numbers, sorted(numbers, key=int)


def test_the_xiao_nrf54lm20a_dip_has_its_castellations_as_header_pins():
    """The vendor's own case of the rule above: Seeed's XIAO-nRF54LM20A-DIP
    footprint draws its castellations 1-14 and 23-31 as SMD lands alone, and
    its plated holes are the underside test points. Every castellation is a
    header pin; the test points stay under the module.

    Seen red (2026-12-03): with through-hole pads alone, none of 1-14 or
    23-31 was read."""
    footprint = _kicad("XIAO-nRF54LM20A-DIP")
    geometry = read_geometry(footprint, select=("XIAO-nRF54LM20A-SMD",))
    header = {pad.number for pad in geometry.pads if pad.group != UNDERSIDE}
    want = {str(n) for n in (*range(1, 15), *range(23, 32))}
    # Read without its module board, so the test points reaching the
    # outline (42-45) are not placed under it here; the committed file's are.
    assert want <= header, sorted(want - header, key=int)
    assert len(geometry.pads) == len({pad.number for pad in geometry.pads})


def test_the_committed_xiao_board_files_are_what_the_importer_writes():
    """**Every XIAO board file's geometry is exactly what `tools/import_board.py`
    writes for it** (OH-218), with the module's own board read wherever
    `MODULE_BOARDS` names one: its derivation, its source, its image and
    every pad's number, label, pin, place and group, in order. The rest of
    the file is `tools/import_pindefs.py --write-boards`'s, and
    `test_the_committed_board_files_match_the_generator` holds that.

    OH-216 wrote its `underside` groups into these files by hand, beside the
    retired importer's `header-top`/`header-bottom` and its derivation; they
    were regenerated in OH-218, so a change to the importer now has to be
    regenerated into them or this fails.

    Seen red (2026-12-03): on the files as OH-216 left them, all 25 failed
    on their derivation; and it failed with the importer taking through-hole
    pads alone again."""
    lib = KICAD_LIB
    if not lib.is_dir():
        pytest.skip(f"SKIPPED: {lib} is not fetched. Run: "
                    f"python tools/get_board_sources.py seeed-xiao")
    wrong, left_out = [], []
    for board in sorted((REPO / "webui" / "boards").glob("XIAO-*.json")):
        stated = json.loads(board.read_text(encoding="utf-8"))
        name = stated["source"]["footprint"]
        chip = next((chip for chip in MODULE_BOARDS if f"-{chip}-" in f"{board.stem}-"),
                    None)
        module = (REPO / "third_party" / "seeed-pcb" / f"{MODULE_BOARDS[chip]}.kicad_pcb"
                  if chip else None)
        if module is not None and not module.is_file():
            left_out.append(f"{board.stem}: {module.name} is not fetched")
            continue
        # A DIP footprint's pins are its SMD sibling's: two ways of mounting
        # one module (OH-200). The symbol only names the pads, which are
        # joined here on number and place and not on name.
        root = name if _has_symbol(name) else f"{name.split('-DIP')[0].split('-SMD')[0]}-SMD"
        geometry = read_geometry(KICAD_LIB / f"{name}.kicad_mod", select=(root,),
                                 module=module)
        source = {key: value for key, value in stated["source"].items()
                  if key not in ("file", "declared_name")}
        fresh = build_board(geometry, (KICAD_LIB / f"{name}.kicad_mod").relative_to(REPO),
                            source, stated["px_per_mm"])
        for key in ("derivation", "source", "image"):
            if fresh[key] != stated[key]:
                wrong.append(f"{board.stem}: its {key} is {stated[key]!r}, the "
                             f"importer writes {fresh[key]!r}")
        fields = ("pad", "label", "pin", "x", "y", "group")
        want = [tuple(pad[field] for field in fields) for pad in fresh["pads"]]
        have = [tuple(pad[field] for field in fields) for pad in stated["pads"]]
        if want != have:
            wrong.append(f"{board.stem}: the importer writes pads {want}, the file "
                         f"{have}")
    assert not wrong, "\n".join(wrong)
    if left_out:
        pytest.skip(f"SKIPPED in part: every other XIAO board file held; "
                    f"left out: {left_out}")
