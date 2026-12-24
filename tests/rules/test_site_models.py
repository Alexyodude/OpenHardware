# SPDX-License-Identifier: MIT
"""`tools/site_models.py` builds what `tools/site_licences.py` lets ship."""

from __future__ import annotations

import hashlib
import json
import pathlib
import urllib.request
import zipfile

import pytest

from tools import (
    board_sources, build_site, compose_board_3d, import_3d_model,
    model_from_datasheet, site_licences, site_models)
from tools.board_sources import Pin, Transport


def test_every_board_that_may_ship_has_a_way_to_be_fetched_and_composed():
    """A new `Ships` row fails here rather than an hour into a release."""
    allowed = [row for row in site_licences.BOARD_MODELS.values()
               if isinstance(row, site_licences.Ships)]
    found = site_models.boards()
    assert sum(map(len, found.values())) == len(allowed)
    for name in found:
        transport = board_sources.source(name).fetch.transport
        if name in site_models.ARCHIVES:
            assert transport is Transport.HTTPS_ARCHIVE, name
        else:
            assert transport in (Transport.GIT_SPARSE, Transport.HTTPS_FILE), name


def _zip(path: pathlib.Path, members: dict[str, bytes]) -> pathlib.Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return path


def test_an_archive_lands_its_board_files_its_licence_and_nothing_else(tmp_path):
    """The licence is the file the source's row was read from: without it
    `test_a_licence_read_from_a_fetched_file_is_in_that_file` fails in a tree
    this filled (OH-394)."""
    licence = board_sources.source("arduino-uno").licence.file
    path = _zip(tmp_path / "cad.zip", {
        "cad/board.brd": b"b", "../../up.sch": b"s", "cad/run.py": b"x",
        f"cad/{licence}": b"l", f"__MACOSX/cad/._{licence}": b"m"})
    dest = tmp_path / "deep" / "er" / "uno"
    site_models.unpack(path, dest, licence)
    landed = sorted(path.relative_to(tmp_path).as_posix()
                    for path in dest.parents[1].rglob("*") if path.is_file())
    assert landed == [f"deep/er/uno/{licence}", "deep/er/uno/board.brd",
                      "deep/er/uno/up.sch"]


@pytest.fixture
def cached_uno(tmp_path, monkeypatch):
    """`main` with only the Uno's archive to do, no network, and that archive in
    the site build's cache: the cached file, and where its board files go."""
    data = _zip(tmp_path / "cad.zip", {"board.brd": b"b"}).read_bytes()
    pin = Pin(len(data), hashlib.sha256(data).hexdigest())
    source = board_sources.source("arduino-uno")
    cache = tmp_path / "site-cache"
    cache.mkdir()
    cached = cache / f"{pin.sha256[:12]}-{source.fetch.url.rsplit('/', 1)[1]}"
    cached.write_bytes(data)

    def asked(url, *args, **kwargs):
        raise AssertionError(f"asked the network for {url}")

    monkeypatch.setattr(urllib.request, "urlopen", asked)
    monkeypatch.setattr(build_site, "CACHE", cache)
    monkeypatch.setattr(site_models, "REPO", tmp_path)
    monkeypatch.setattr(site_models, "ARCHIVES", {"arduino-uno": pin})
    monkeypatch.setattr(site_models, "boards",
                        lambda: {"arduino-uno": ("Arduino Uno",)})
    monkeypatch.setattr(site_models, "_run", lambda *args: None)
    monkeypatch.setattr(site_models, "missing", lambda: [])
    return cached, source.dest(tmp_path)


def test_an_archive_the_cache_holds_is_not_asked_for_again(cached_uno):
    """So that a saved copy can serve the Pages build (OH-409)."""
    _, dest = cached_uno
    assert site_models.main() == 0
    assert (dest / "board.brd").read_bytes() == b"b"


def test_an_archive_that_is_not_the_pinned_one_lands_nothing(cached_uno):
    cached, dest = cached_uno
    cached.write_bytes(cached.read_bytes() + b"x")
    with pytest.raises(build_site.SiteError, match="is pinned at"):
        site_models.main()
    assert not dest.exists()


def test_a_model_that_was_not_built_is_named(tmp_path, monkeypatch):
    """An empty index is missing every board and every part."""
    (tmp_path / "index.json").write_text(
        json.dumps({"boards": {}, "parts": {"source": "", "libraries": {}}}), "utf-8")
    monkeypatch.setattr(site_licences, "MODELS", tmp_path)
    monkeypatch.setattr(site_licences, "on_disk", lambda: [])
    absent = site_models.missing()
    assert "Arduino-Uno.glb" in absent
    assert {part.slug for part in import_3d_model.PARTS} <= set(absent)
    assert len(absent) == (sum(map(len, site_models.boards().values()))
                           + len(import_3d_model.PARTS))


def test_every_modelled_part_a_seeed_board_ships_with_is_made_and_from_a_licensed_file():
    """The parts nobody publishes are drawn from a vendor's board file, so a
    shipped one is drawn from a file the site may adapt (OH-425)."""
    source = "seeed-opl-kicad-library"
    layouts = [spec.layout for spec in compose_board_3d.COMPOSITIONS
               if spec.board in site_models.boards()[source]]
    if not all(layout.is_file() for layout in layouts):
        pytest.skip(f"SKIPPED: python tools/get_board_sources.py {source}")
    modelled = {part.package: part.model
                for part in compose_board_3d.CORRESPONDENCE if part.modelled}
    placed = {modelled[element.package] for layout in layouts
              for element in compose_board_3d.read_layout(layout).elements
              if element.package in modelled}
    assert placed == set(site_models.MODELLED[source])
    drawings = {part.package: part.pcb for part in
                (*model_from_datasheet.SLABS, *model_from_datasheet.SOCKETS)}
    licensed = board_sources.source(source).dest(compose_board_3d.REPO)
    assert [name for name in placed if licensed not in drawings[name].parents] == []
