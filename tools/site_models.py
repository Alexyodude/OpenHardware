# SPDX-License-Identifier: MIT
"""Build every 3D model the hosted site may carry, in a checkout with none.

    python tools/site_models.py

The meshes are gitignored, so a runner has none and the site it built drew
every board as a bare footprint and offered no part on the bench (OH-245).
`tools/site_licences.py` says which boards may ship; this fetches each one's
board file, composes it, builds the bench's parts, and then requires every
model that table allows and every part in `import_3d_model.PARTS` to be there.
**A model that did not build fails the run**: a site quietly missing one is
what this replaces.

Needs `cadquery-ocp`, and Blender for a board in `MODELLED`.
"""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import zipfile

if __package__ in (None, ""):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from tools import (
    board_sources, build_site, compose_board_3d, import_3d_model, site_licences)
from tools.board_sources import Pin

REPO = pathlib.Path(__file__).resolve().parents[1]

#: The sources published as an archive, which `tools/get_board_sources.py`
#: leaves to a person. Opened 2026-12-24: 303,265 bytes, as its row says.
ARCHIVES = {
    "arduino-uno": Pin(
        303_265, "532b306cb153846eafc0ca9fe991d7a4dfa0c52dcefafa2efeaebf4b845ec820"),
}

#: The parts nobody publishes that a shipped board is drawn with, which
#: `tools/model_from_datasheet.py` makes. The composer stops and names one
#: that is missing here.
MODELLED = {
    "arduino-uno": ("USB_B_PN61729",),
    "seeed-opl-kicad-library": (
        "USB2.0-TYPE-C", "SW4-SMD-2.8-2.6X1.6X0.53MM", "PMOS_1.0X0.6X0.35MM",
        "WLCSP-0.4-0.92X1.16X0.4MM", "MIC6P-3.5X2.65X0.94MM",
        "ANT-SMD3P-3.2X1.6X1.04MM"),
}


def boards() -> dict[str, tuple[str, ...]]:
    """Each source shipped models are composed from, and its boards' names."""
    composed = {f"{compose_board_3d._slug(spec.board)}.glb": spec.board
                for spec in compose_board_3d.COMPOSITIONS}
    found: dict[str, tuple[str, ...]] = {}
    for name, row in site_licences.BOARD_MODELS.items():
        if isinstance(row, site_licences.Ships):
            found[row.source] = (*found.get(row.source, ()), composed[name])
    return found


def unpack(path: pathlib.Path, dest: pathlib.Path, licence: str) -> None:
    """The board files in an archive and its `licence` file, flat into `dest`."""
    dest.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path) as archive:
        for member in archive.namelist():
            name = pathlib.PurePosixPath(member).name
            if name.endswith((".brd", ".sch")) or name == licence:
                (dest / name).write_bytes(archive.read(member))


def missing() -> list[str]:
    """What the site may carry and `webui/static/models/` does not offer."""
    index = json.loads((site_licences.MODELS / "index.json").read_text("utf-8"))
    chosen = site_licences.select(index, site_licences.on_disk())
    allowed = {name for name, row in site_licences.BOARD_MODELS.items()
               if isinstance(row, site_licences.Ships)}
    offered = {entry["slug"] for entries in chosen.index["parts"]["libraries"].values()
               for entry in entries}
    return sorted((allowed - set(chosen.shipped))
                  | ({part.slug for part in import_3d_model.PARTS} - offered))


def _run(tool: str, *args: str) -> None:
    print(f"== {tool} {' '.join(args)}", flush=True)
    code = subprocess.run([sys.executable, str(REPO / "tools" / tool), *args],
                          cwd=REPO).returncode
    if code:
        raise SystemExit(f"tools/{tool} {' '.join(args)} exited {code}")


def main() -> int:
    for name, composed in boards().items():
        source = board_sources.source(name)
        if name in ARCHIVES:
            pin = ARCHIVES[name]
            path = build_site.fetch_pinned(
                build_site.Pinned(source.fetch.url, pin.sha256, pin.size))
            unpack(path, source.dest(REPO), source.licence.file)
        else:
            _run("get_board_sources.py", name)
        for part in MODELLED.get(name, ()):
            _run("model_from_datasheet.py", "--part", part)
        # One at a time: each run rewrites models/index.json.
        for board in composed:
            _run("compose_board_3d.py", "--board", board)
    _run("import_3d_model.py", "--parts")
    absent = missing()
    if absent:
        raise SystemExit(f"built, and not offered by index.json: {absent}")
    print(f"{sum(map(len, boards().values()))} board models and {len(import_3d_model.PARTS)} parts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
