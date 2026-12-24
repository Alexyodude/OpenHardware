# OpenHardware - what the static site may publish (OH-241).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`tools/site_licences.py`: a model ships only where its licence allows it.

The models themselves are gitignored and built per machine, so most of these
hold the decision on a small index made here; the last holds every model
this machine has to a row.
"""

from __future__ import annotations

import pytest

from tools import board_sources, build_site, import_3d_model, site_licences

UNO = {"file": "/models/Arduino-Uno.glb", "source": "Arduino's own EAGLE board file"}
RP2040 = {"file": "/models/RP2040.glb", "source": "https://files.seeedstudio.com/..."}
LED = {"file": "/models/parts/LED_D3_0mm.glb",
       "source": f"{import_3d_model.KICAD_3D}/LED_THT.3dshapes/LED_D3.0mm.step"}


def index(boards: dict[str, dict], parts: list[dict] = ()) -> dict:
    return {"units": "mm", "boards": boards,
            "parts": {"source": "KiCad", "libraries": {"LED_THT": list(parts)}}}


def test_every_shipped_row_names_a_board_file_read_under_a_shippable_licence():
    sources = {source.name: source.licence for source in board_sources.SOURCES}
    shipped = [row for row in site_licences.BOARD_MODELS.values()
               if isinstance(row, site_licences.Ships)]
    assert shipped
    for row in shipped:
        licence = sources[row.source]
        assert licence.evidence is board_sources.Evidence.OPENED, row.source
        assert licence.name in site_licences.SHIPPABLE, row.source


def test_a_row_whose_licence_is_only_stated_is_refused():
    with pytest.raises(site_licences.NotShippable, match="stated"):
        site_licences.board_licence(site_licences.Ships("pcbcupid-glyph-c3"))


def test_a_row_under_a_licence_outside_the_shippable_set_is_refused():
    with pytest.raises(site_licences.NotShippable, match="Apache-2.0"):
        site_licences.board_licence(site_licences.Ships("olimex-esp32-poe"))


def test_a_row_naming_no_source_is_refused():
    with pytest.raises(site_licences.NotShippable, match="no-such-board"):
        site_licences.board_licence(site_licences.Ships("no-such-board"))


def test_every_notice_a_row_asks_for_is_pinned():
    named = {key for row in site_licences.BOARD_MODELS.values()
             if isinstance(row, site_licences.Ships) for key in row.notices}
    assert named == set(site_licences.NOTICE_TEXTS)


def test_the_models_drawing_adafruit_cad_parts_carry_its_notice():
    """PROVENANCE.md section 4: the MIT notice travels with each such .glb."""
    carrying = {name for name, row in site_licences.BOARD_MODELS.items()
                if isinstance(row, site_licences.Ships)
                and "Adafruit_CAD_Parts" in row.notices}
    assert carrying == {"Adafruit-QT-Py-ESP32-C3.glb", "Adafruit-Feather-ESP32-C6.glb",
                        "Adafruit-KB2040.glb"}


def test_a_model_with_no_row_stops_the_selection_by_name():
    with pytest.raises(site_licences.UnlistedModel, match="New-Board.glb"):
        site_licences.select(index({}), ["New-Board.glb"])


def test_a_withheld_board_is_left_out_of_the_index_and_the_files():
    selection = site_licences.select(
        index({"Arduino Uno": UNO, "XIAO-RP2040-DIP": RP2040}),
        ["Arduino-Uno.glb", "RP2040.glb"])
    assert list(selection.index["boards"]) == ["Arduino Uno"]
    assert selection.files == ["Arduino-Uno.glb"]
    assert list(selection.withheld) == ["RP2040.glb"]


def test_kicad_parts_ship_with_the_boards():
    selection = site_licences.select(index({"Arduino Uno": UNO}, [LED]),
                                     ["Arduino-Uno.glb", "parts/LED_D3_0mm.glb"])
    assert selection.files == ["Arduino-Uno.glb", "parts/LED_D3_0mm.glb"]
    assert selection.index["parts"]["libraries"] == {"LED_THT": [LED]}


def test_a_model_this_machine_has_not_built_is_left_out_of_the_index():
    """`tools/import_3d_model.py`'s index names every model with `file: null`
    until it is built, so `--parts` alone -- which is all CI builds (OH-245) --
    leaves every board null. Nothing ships for those, and a part the page
    shows as "not imported" is a fix a visitor to the site cannot make."""
    built = index({"Arduino Uno": {"file": None, "source": ""}},
                  [LED, {**LED, "slug": "LED_D5_0mm", "file": None}])
    built["parts"]["libraries"]["Buzzer_Beeper"] = [{**LED, "file": None}]
    selection = site_licences.select(built, ["parts/LED_D3_0mm.glb"])
    assert selection.index["boards"] == {}
    assert selection.index["parts"]["libraries"] == {"LED_THT": [LED]}
    assert selection.files == ["parts/LED_D3_0mm.glb"]


def test_a_part_from_outside_kicads_library_is_refused():
    elsewhere = {**LED, "source": "https://example.com/LED.step"}
    with pytest.raises(site_licences.UnlistedModel, match="example.com"):
        site_licences.select(index({}, [elsewhere]), ["parts/LED_D3_0mm.glb"])


def test_a_part_from_another_commit_of_kicads_library_is_refused():
    """The licence was read at the pinned one (OH-385)."""
    pinned = import_3d_model.KICAD_3D
    for other in (pinned.rsplit("/", 1)[0] + "/" + "0" * 40, pinned + "0"):
        elsewhere = {**LED, "source": LED["source"].replace(pinned, other)}
        with pytest.raises(site_licences.UnlistedModel, match=f"not {pinned}/:"):
            site_licences.select(index({}, [elsewhere]), ["parts/LED_D3_0mm.glb"])


def test_an_index_naming_a_model_that_is_not_on_disk_is_refused():
    with pytest.raises(site_licences.UnlistedModel, match="Arduino-Uno.glb"):
        site_licences.select(index({"Arduino Uno": UNO}), [])


def test_the_model_notice_names_the_licence_the_board_and_the_mit_text_whole():
    kb2040 = {"file": "/models/Adafruit-KB2040.glb", "source": "Adafruit's"}
    selection = site_licences.select(index({"Adafruit KB2040": kb2040}),
                                     ["Adafruit-KB2040.glb"])
    mit = "MIT License\n\nCopyright (c) 2016 Adafruit Industries\n\nPermission is hereby granted"
    notice = site_licences.model_notice(selection, {"Adafruit_CAD_Parts": mit})
    assert site_licences.CC_BY_SA_4 in notice
    assert "https://github.com/adafruit/Adafruit-KB2040-PCB.git" in notice
    assert "CC BY-SA 3.0 Unported" in notice
    assert mit in notice


def test_a_parts_only_notice_says_what_was_done_to_each_part_and_claims_no_board():
    """CI builds the parts and no board (OH-245), and a part is not composed
    from a board file: it is KiCad's STEP, tessellated, and the licence asks
    that the change be said and the source named."""
    selection = site_licences.select(index({}, [LED]), ["parts/LED_D3_0mm.glb"])
    notice = site_licences.model_notice(selection, {})
    assert "compose_board_3d" not in notice
    assert "tools/import_3d_model.py" in notice
    assert f"* `parts/LED_D3_0mm.glb`: {LED['source']}" in notice
    assert site_licences.CC_BY_SA_4 in notice


def test_the_notice_links_kicads_library_at_its_page_and_names_the_commit():
    """A raw address with no file after it answers 404 (OH-391)."""
    selection = site_licences.select(index({}, [LED]), ["parts/LED_D3_0mm.glb"])
    notice = site_licences.model_notice(selection, {})
    library, commit = import_3d_model.KICAD_3D.split("/-/raw/")
    assert f"component meshes from {library} at commit {commit}, " in notice


def test_the_notice_names_the_commit_of_every_board_file_pinned_to_one():
    """So a reader finds the files the licence was read beside (OH-391)."""
    shipped = {name: row for name, row in site_licences.BOARD_MODELS.items()
               if isinstance(row, site_licences.Ships)}
    selection = site_licences.select(
        index({name: {"file": f"/models/{name}"} for name in shipped}), list(shipped))
    notice = site_licences.model_notice(
        selection, dict.fromkeys(site_licences.NOTICE_TEXTS, "text"))
    sources = {source.name: source.fetch for source in board_sources.SOURCES}
    unpinned = []
    for name, row in shipped.items():
        [line] = [line for line in notice.splitlines() if f"`{name}`" in line]
        fetch = sources[row.source]
        if fetch.commit:
            assert f"{fetch.url} at commit {fetch.commit}, " in line
        else:
            assert "commit" not in line
            unpinned.append(name)
    assert unpinned == ["Arduino-Uno.glb"]


def test_a_shipped_board_drawing_an_mit_part_without_its_notice_is_refused():
    """What a model draws is cited in its own entry; a SparkFun board that
    took an Adafruit part would otherwise ship without Adafruit's notice."""
    thing_plus = {"file": "/models/SparkFun-Thing-Plus-ESP32-C6.glb",
                  "components": "KiCad kicad-packages3D; and 'USB_C' out of "
                                "https://raw.githubusercontent.com/adafruit/"
                                "Adafruit_CAD_Parts/c128bce/x.step, MIT"}
    with pytest.raises(site_licences.NotShippable, match="Adafruit_CAD_Parts"):
        site_licences.select(index({"SparkFun Thing Plus ESP32-C6": thing_plus}),
                             ["SparkFun-Thing-Plus-ESP32-C6.glb"])


def test_an_mit_board_file_whose_row_does_not_name_its_text_is_refused():
    with pytest.raises(site_licences.NotShippable, match="board file is MIT"):
        site_licences.board_licence(site_licences.Ships("pcbcupid-glyph-mini-2040"))


def test_an_mit_board_file_whose_text_is_pinned_nowhere_is_refused():
    with pytest.raises(site_licences.NotShippable, match="OSHW-XIAO-Series"):
        site_licences.board_licence(site_licences.Ships("seeed-xiao"))


def test_an_mit_board_file_whose_row_names_its_pinned_text_ships():
    row = site_licences.Ships("pcbcupid-glyph-mini-2040", ("PCBCUPID glyph-mini-2040",))
    assert site_licences.board_licence(row).name == "MIT"


def test_the_notice_beside_a_cc_by_sa_board_model_says_changes_were_made():
    """CC BY-SA 4.0's section 3(a)(1)(B) asks an adaptation to say so. A board
    alone, because the notice says the same words of `parts/` too (OH-425)."""
    name = "XIAO-ESP32-S3-DIP.glb"
    selection = site_licences.select(
        index({"XIAO-ESP32-S3-DIP": {"file": f"/models/{name}"}}), [name])
    notice = site_licences.model_notice(selection, {})
    assert ("Changes were made: the board file's geometry is tessellated into a "
            "glTF mesh with component meshes placed on it.") in notice
    assert "`parts/`" not in notice


def test_the_xiao_s3_and_nrf52840_ship_from_seeeds_licensed_library_and_no_other_xiao_does():
    """Seeed's licence is on OPL_Kicad_Library alone; their other archives and
    meshes carry none (PROVENANCE.md 2k). Five boards draw these four files:
    the S3's SMD and SMD_PAD share one."""
    shipped = {name for name, row in site_licences.BOARD_MODELS.items()
               if isinstance(row, site_licences.Ships)
               and board_sources.source(row.source).vendor.startswith("Seeed")}
    assert shipped == {"XIAO-ESP32-S3-DIP.glb", "XIAO-ESP32-S3-SMD.glb",
                       "XIAO-nRF52840-DIP.glb", "XIAO-nRF52840-SMD.glb"}
    assert {site_licences.BOARD_MODELS[name].source for name in shipped} == {
        "seeed-opl-kicad-library"}


def test_the_runtime_notice_says_where_the_shipped_pyodides_source_is():
    """At the release tools/build_site.py pins, so a bump moves both."""
    release = build_site.PYODIDE.url.split("/download/")[1].split("/")[0]
    titles = [*site_licences.RUNTIME_TEXTS, *site_licences.EMSCRIPTEN_TEXTS]
    notice = site_licences.runtime_notice({title: "text" for title in titles})
    assert f"https://github.com/pyodide/pyodide/tree/{release}" in notice


def test_the_runtime_notice_points_to_the_models_notice():
    titles = [*site_licences.RUNTIME_TEXTS, *site_licences.EMSCRIPTEN_TEXTS]
    notice = site_licences.runtime_notice({title: "text" for title in titles})
    assert "models/NOTICE.txt" in notice


def test_the_runtime_notice_carries_every_licence_text_whole():
    titles = [*site_licences.RUNTIME_TEXTS, *site_licences.EMSCRIPTEN_TEXTS]
    texts = {title: f"the whole text of {title}\nsecond line" for title in titles}
    notice = site_licences.runtime_notice(texts)
    assert [title for title in titles if texts[title] not in notice] == []


def test_every_model_built_on_this_machine_has_a_row():
    """The models are gitignored, so this holds what is here: a model built
    since the table was written fails here before a build meets it."""
    present = [name for name in site_licences.on_disk() if "/" not in name]
    if not present:
        pytest.skip("no models built on this machine: python tools/compose_board_3d.py")
    assert [name for name in present if name not in site_licences.BOARD_MODELS] == []
