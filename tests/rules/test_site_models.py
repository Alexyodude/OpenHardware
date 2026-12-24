# SPDX-License-Identifier: MIT
"""`tools/site_models.py` builds what `tools/site_licences.py` lets ship."""

from __future__ import annotations

import hashlib
import io
import json
import zipfile

import pytest

from tools import board_sources, import_3d_model, site_licences, site_models
from tools.board_sources import Pin, Transport


def test_every_board_that_may_ship_has_a_way_to_be_fetched_and_composed():
    """A new `Ships` row fails here rather than an hour into a release."""
    allowed = [row for row in site_licences.BOARD_MODELS.values()
               if isinstance(row, site_licences.Ships)]
    found = site_models.boards()
    assert len(found) == len(allowed)
    for name in found:
        transport = board_sources.source(name).fetch.transport
        if name in site_models.ARCHIVES:
            assert transport is Transport.HTTPS_ARCHIVE, name
        else:
            assert transport in (Transport.GIT_SPARSE, Transport.HTTPS_FILE), name


def _zip(members: dict[str, bytes]) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return out.getvalue()


def test_an_archive_lands_its_board_files_its_licence_and_nothing_else(tmp_path):
    """The licence is the file the source's row was read from: without it
    `test_a_licence_read_from_a_fetched_file_is_in_that_file` fails in a tree
    this filled (OH-394)."""
    licence = board_sources.source("arduino-uno").licence.file
    data = _zip({"cad/board.brd": b"b", "../../up.sch": b"s", "cad/run.py": b"x",
                 f"cad/{licence}": b"l", f"__MACOSX/cad/._{licence}": b"m"})
    dest = tmp_path / "deep" / "er" / "uno"
    site_models.unpack(data, Pin(len(data), hashlib.sha256(data).hexdigest()), dest,
                       licence)
    landed = sorted(path.relative_to(tmp_path).as_posix()
                    for path in tmp_path.rglob("*") if path.is_file())
    assert landed == [f"deep/er/uno/{licence}", "deep/er/uno/board.brd",
                      "deep/er/uno/up.sch"]


def test_an_archive_that_is_not_the_pinned_one_lands_nothing(tmp_path):
    data = _zip({"board.brd": b"b"})
    with pytest.raises(SystemExit, match="is pinned"):
        site_models.unpack(data, Pin(len(data), "0" * 64), tmp_path / "uno", "")
    assert not (tmp_path / "uno").exists()


def test_a_model_that_was_not_built_is_named(tmp_path, monkeypatch):
    """An empty index is missing every board and every part."""
    (tmp_path / "index.json").write_text(
        json.dumps({"boards": {}, "parts": {"source": "", "libraries": {}}}), "utf-8")
    monkeypatch.setattr(site_licences, "MODELS", tmp_path)
    monkeypatch.setattr(site_licences, "on_disk", lambda: [])
    absent = site_models.missing()
    assert "Arduino-Uno.glb" in absent
    assert {part.slug for part in import_3d_model.PARTS} <= set(absent)
    assert len(absent) == len(site_models.boards()) + len(import_3d_model.PARTS)
