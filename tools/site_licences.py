#!/usr/bin/env python3
# OpenHardware - what the static site may publish, and whose it is.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Which 3D models the static site ships, and the notices beside them (OH-241).

    python tools/site_licences.py      # every model on this machine: ships, or not and why

`tools/build_site.py` writes a folder anyone may download, so everything in
it is redistributed, and only a licence allows that. This module holds the
decisions and writes the notices; the build does the copying.

## The 3D models

`webui/static/models/` is built on the machine that runs the build, from
vendors' files fetched there, and is gitignored -- so a build carries
whichever models were built where it ran. The release workflow builds every one
that may ship, with `tools/site_models.py` (OH-245). **Every `.glb`
has a row in `BOARD_MODELS`**, and one without a row stops the build by name:
a new model's licence is a decision, never a default.

A model that ships is published under CC BY-SA 4.0, whatever it is drawn from:

* a board file under CC BY-SA 4.0; or 3.0, whose section 4(b) lets an
  adaptation be licensed under a later version with the same licence
  elements; or MIT, which puts no terms on a combined work but its notice;
* KiCad's component meshes, CC BY-SA 4.0 with the KiCad library exception,
  and Espressif's, under the same by its LICENSE.md;
* parts out of Adafruit_CAD_Parts, MIT. PROVENANCE.md section 4 says that
  licence's notice must travel with any published `.glb` drawn from it, so it
  is written out whole beside the models, as is PCBCUPID's for the one board
  file of theirs under MIT.

`models/parts/` is KiCad's own meshes, and ships as they are licensed.

## Withheld, and why each is reversible

Each `Withheld` row is a question somebody has to answer, not a finding that
the file may not be published; answering it is one changed row.

## The runtime

Pyodide's runtime is redistributed whole. `RUNTIME_TEXTS` are its licence
texts and CPython's, fetched pinned by size and sha256. `EMSCRIPTEN_TEXTS`
are read from the Emscripten that `tools/build_site.py` already requires --
the version Pyodide's main module was linked by -- for Emscripten's runtime,
musl, and LLVM's libc++, libc++abi, libunwind and compiler-rt.
"""

from __future__ import annotations

import json
import pathlib
import re
import sys
import typing

try:
    from tools import board_sources, import_3d_model
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from tools import board_sources, import_3d_model

REPO = pathlib.Path(__file__).resolve().parents[1]
MODELS = REPO / "webui" / "static" / "models"

#: What every shipped model is published under.
SHIPPED_AS = "CC BY-SA 4.0"
CC_BY_SA_4 = "https://creativecommons.org/licenses/by-sa/4.0/"

#: KiCad's library, as a page a reader can open, and the commit
#: `models/parts/` is from. Read from the importer, which CLAUDE.md names as
#: that URL's one home.
KICAD_PACKAGES3D, _, KICAD_COMMIT = import_3d_model.KICAD_3D.partition("/-/raw/")


#: The licences, as `tools/board_sources.py` names them, a board file may be
#: under for a model drawn from it to ship as CC BY-SA 4.0 -- the module
#: docstring says why each -- provided the licence was read from a licence
#: file (`Evidence.OPENED`) and not only stated.
SHIPPABLE = frozenset({"CC BY-SA 4.0", "CC BY-SA 3.0 Unported", "MIT"})


class UnlistedModel(Exception):
    """A model with no row, or a part from a library with no licence here."""


class NotShippable(Exception):
    """A row says a model ships, and its board file's licence does not allow it."""


class Ships(typing.NamedTuple):
    #: The `tools/board_sources.py` source the model's board file is from,
    #: by name: its licence is read there, not restated here.
    source: str
    #: Keys of `NOTICE_TEXTS` this model must carry whole: an MIT work in it.
    notices: tuple[str, ...] = ()


class Withheld(typing.NamedTuple):
    why: str


#: Every component mesh a composed board draws, KiCad's or Espressif's.
COMPONENTS = ("KiCad's kicad-packages3D and, where a board names one, Espressif's "
              "kicad-libraries: CC BY-SA 4.0 with the KiCad library exception")

_SEEED_PCB = Withheld(
    "composed from Seeed's XIAO KiCad archive, which carries no licence file; "
    "whether its CC BY-SA logo is a grant is OH-234, the owner's open question")
_SEEED_MESH = Withheld(
    "Seeed's own mesh, from the wiki's file server, which states no licence for "
    "it (tools/import_3d_model.py); the owner's open question in OH-234")
_STATED = Withheld(
    "the board file's licence is in a README that links CC BY-SA 4.0's deed and "
    "names no file it covers: tools/board_sources.py grades it `stated`, not "
    "`opened` (PROVENANCE.md 2g)")
_CERN = Withheld(
    "CERN-OHL, stated in Olimex's README; whether a model drawn from the board "
    "file is modified Documentation under it is left to the owner before "
    "anything built from it is published (PROVENANCE.md 2g)")
_APACHE = Withheld(
    "held (OH-425): it draws without its ESP32 module, Ethernet jack, USB "
    "socket, microSD socket, buttons and headers. Its board file is Apache-2.0, "
    "which is not in SHIPPABLE, and shipping would also need Olimex's (C) 2025 "
    "notice reproduced (PROVENANCE.md, \"Withheld\")")

#: One row per `.glb` in `webui/static/models/`, keyed by file name.
BOARD_MODELS: dict[str, Ships | Withheld] = {
    "Arduino-Uno.glb": Ships("arduino-uno"),
    "SparkFun-Thing-Plus-ESP32-C6.glb": Ships("sparkfun-thing-plus-esp32-c6"),
    "SparkFun-Pro-Micro-ESP32-C3.glb": Ships("sparkfun-pro-micro-esp32-c3"),
    "SparkFun-Qwiic-Pocket-ESP32-C6.glb": Ships("sparkfun-qwiic-pocket-esp32-c6"),
    "SparkFun-Thing-Plus-ESP32-C5.glb": Ships("sparkfun-thing-plus-esp32-c5"),
    "Adafruit-QT-Py-ESP32-C3.glb": Ships("adafruit-qt-py-esp32-c3", ("Adafruit_CAD_Parts",)),
    "Adafruit-Feather-ESP32-C6.glb": Ships("adafruit-feather-esp32-c6", ("Adafruit_CAD_Parts",)),
    "Adafruit-KB2040.glb": Ships("adafruit-kb2040", ("Adafruit_CAD_Parts",)),
    "Adafruit-HUZZAH32-ESP32-Feather.glb": Ships("adafruit-huzzah32"),
    "PCBCUPID-Glyph-Mini-RP2040.glb": Ships("pcbcupid-glyph-mini-2040",
                                           ("PCBCUPID glyph-mini-2040",)),
    "PCBCUPID-Glyph-C3.glb": _STATED,
    "PCBCUPID-Glyph-C6.glb": _STATED,
    "Olimex-ESP32-C3-DevKit-Lipo.glb": _CERN,
    "Olimex-ESP32-C6-EVB.glb": _CERN,
    "Olimex-ESP32-POE.glb": _APACHE,
    "XIAO-ESP32-C3-DIP.glb": _SEEED_PCB,
    "XIAO-ESP32-C3-SMD.glb": _SEEED_PCB,
    "XIAO-ESP32-C5-DIP.glb": _SEEED_PCB,
    "XIAO-ESP32-C5-SMD.glb": _SEEED_PCB,
    "XIAO-ESP32-C6-DIP.glb": _SEEED_PCB,
    "XIAO-ESP32-C6-SMD.glb": _SEEED_PCB,
    "XIAO-RP2350-DIP.glb": _SEEED_PCB,
    "XIAO-RP2350-SMD.glb": _SEEED_PCB,
    "XIAO-STM32C5-SMD.glb": _SEEED_PCB,
    "XIAO-nRF54l15-DIP.glb": _SEEED_PCB,
    "XIAO-nRF54l15-SMD.glb": _SEEED_PCB,
    "SAMD21.glb": _SEEED_MESH,
    "RP2040.glb": _SEEED_MESH,
    # Seeed's own meshes of these two, which this project no longer builds and
    # a machine may still hold from before OH-425.
    "ESP32-S3.glb": _SEEED_MESH,
    "nRF52840.glb": _SEEED_MESH,
    "XIAO-ESP32-S3-DIP.glb": Ships("seeed-opl-kicad-library"),
    "XIAO-ESP32-S3-SMD.glb": Ships("seeed-opl-kicad-library"),
    "XIAO-nRF52840-DIP.glb": Ships("seeed-opl-kicad-library"),
    "XIAO-nRF52840-SMD.glb": Ships("seeed-opl-kicad-library"),
    "MG24.glb": _SEEED_MESH,
    "nRF54LM20A.glb": _SEEED_MESH,
}


class Pinned(typing.NamedTuple):
    url: str
    sha256: str
    size: int


#: Licence texts a shipped model must carry whole, keyed as `Ships.notices`
#: names them. Each at the commit its work was read at.
NOTICE_TEXTS: dict[str, Pinned] = {
    "Adafruit_CAD_Parts": Pinned(
        "https://raw.githubusercontent.com/adafruit/Adafruit_CAD_Parts/"
        "c128bceb1f96b6ea8b68f250bda986ba85da24ea/LICENSE",
        "f60436644e066301d4c2e8f1f0674a157b1f60e4fd5586717b99dde255cc18cd", 1076),
    "PCBCUPID glyph-mini-2040": Pinned(
        "https://raw.githubusercontent.com/pcbcupid/glyph-mini-2040/"
        "5d78c06193aeb61b7ce8f4cb0f90ef9573c6c01e/LICENSE",
        "f0eac866f27e961cfc9a720828d9fd016dbf36488a3d355c656e0d8d338e8654", 1066),
}

#: The runtime's licence texts, at the releases `tools/build_site.py` pins.
RUNTIME_TEXTS: dict[str, Pinned] = {
    "Pyodide 314.0.7 (MPL-2.0)": Pinned(
        "https://raw.githubusercontent.com/pyodide/pyodide/314.0.7/LICENSE",
        "1f256ecad192880510e84ad60474eab7589218784b9a50bc7ceee34c2b91f1d5", 16725),
    "CPython 3.14.2 (PSF-2.0)": Pinned(
        "https://raw.githubusercontent.com/python/cpython/v3.14.2/LICENSE",
        "b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231", 13804),
    "CPython 3.14.2: the licences of what it incorporates": Pinned(
        "https://raw.githubusercontent.com/python/cpython/v3.14.2/Doc/license.rst",
        "c695d550b135e53e38807e76496d1db17d22c40e461d1f3f354c86188d3305dd", 57595),
}

#: Where the source of the runtime's releases is. MPL-2.0 section 3.2(a):
#: whoever distributes Pyodide in executable form says where its source is.
PYODIDE_SOURCE = "https://github.com/pyodide/pyodide/tree/314.0.7"
CPYTHON_SOURCE = "https://github.com/python/cpython/tree/v3.14.2"

#: Read from the Emscripten tree, relative to its `upstream/emscripten/`.
EMSCRIPTEN_TEXTS: dict[str, str] = {
    "Emscripten (MIT or NCSA)": "LICENSE",
    "musl libc (MIT)": "system/lib/libc/musl/COPYRIGHT",
    "libc++ (Apache-2.0 WITH LLVM-exception)": "system/lib/libcxx/LICENSE.TXT",
    "libc++abi (Apache-2.0 WITH LLVM-exception)": "system/lib/libcxxabi/LICENSE.TXT",
    "libunwind (Apache-2.0 WITH LLVM-exception)": "system/lib/libunwind/LICENSE.TXT",
    "compiler-rt (Apache-2.0 WITH LLVM-exception)": "system/lib/compiler-rt/LICENSE.TXT",
}


def _repository(pin: Pinned) -> re.Pattern[str]:
    """Any URL into the repository a pinned licence text is from: its raw
    files, as `components` in models/index.json cites them, or its clone URL,
    as `tools/board_sources.py` does."""
    prefix = "https://raw.githubusercontent.com/"
    if not pin.url.startswith(prefix):
        raise ValueError(f"{pin.url} is not under {prefix}: say which "
                         f"repository its text belongs to some other way")
    owner, name = pin.url.removeprefix(prefix).split("/")[:2]
    return re.compile(rf"/{re.escape(owner)}/{re.escape(name)}(?:/|\.git\b)")


def owed_notices(text: str) -> set[str]:
    """Every `NOTICE_TEXTS` key whose repository `text` names a file in."""
    return {key for key, pin in NOTICE_TEXTS.items() if _repository(pin).search(text)}


def board_licence(row: Ships) -> board_sources.Licence:
    """The licence of a shipped row's board file, refused unless it allows
    shipping: one of `SHIPPABLE`, read from a licence file, and when that is
    MIT, its text pinned here and named in the row."""
    sources = {source.name: source for source in board_sources.SOURCES}
    if row.source not in sources:
        raise NotShippable(f"{row.source!r} is no source in tools/board_sources.py")
    licence = sources[row.source].licence
    if licence.evidence is not board_sources.Evidence.OPENED:
        raise NotShippable(f"{row.source}'s licence, {licence.name}, is "
                           f"{licence.evidence.name.lower()}, not read from a "
                           f"licence file: {licence.cite}")
    if licence.name not in SHIPPABLE:
        raise NotShippable(f"{row.source} is under {licence.name}, which is not "
                           f"one of {sorted(SHIPPABLE)}")
    url = sources[row.source].fetch.url
    if licence.name == "MIT" and not owed_notices(url) & set(row.notices):
        raise NotShippable(f"{row.source}'s board file is MIT, whose text must "
                           f"travel with a model drawn from it: pin {url}'s "
                           f"LICENSE in NOTICE_TEXTS and name it in the row, "
                           f"which names {list(row.notices)}")
    return licence


def decide(name: str) -> Ships | Withheld:
    """The row for one model file, by its name in `webui/static/models/`;
    a shipped row only if its board file's licence allows it."""
    try:
        row = BOARD_MODELS[name]
    except KeyError:
        raise UnlistedModel(
            f"webui/static/models/{name} has no row in tools/site_licences.py's "
            f"BOARD_MODELS: say whether it ships, and under what, before a "
            f"build publishes it") from None
    if isinstance(row, Ships):
        board_licence(row)
    return row


class Selection(typing.NamedTuple):
    #: `index.json` as the site carries it: only what ships.
    index: dict[str, object]
    #: Model files to copy, relative to `webui/static/models/`.
    files: list[str]
    #: Each shipped board model's row, by file name.
    shipped: dict[str, Ships]
    #: Each withheld one's, by file name.
    withheld: dict[str, Withheld]


def _file(entry: dict[str, object]) -> str:
    """`/models/parts/X.glb` -> `parts/X.glb`."""
    path = str(entry["file"])
    if not path.startswith("/models/"):
        raise UnlistedModel(f"index.json names {path!r}, outside /models/")
    return path.removeprefix("/models/")


def select(index: dict[str, object], on_disk: list[str]) -> Selection:
    """What of `index` (models/index.json) and `on_disk` (every `.glb` under
    models/, relative to it) the site may carry."""
    for name in on_disk:
        if "/" not in name:
            decide(name)

    boards: dict[str, object] = {}
    shipped: dict[str, Ships] = {}
    withheld: dict[str, Withheld] = {}
    # `file` is null where the index names a model this machine has not
    # built, which `tools/import_3d_model.py` does so the gap is visible: a
    # null ships nothing, and a part the site cannot place is not offered.
    for board, entry in index.get("boards", {}).items():
        if entry["file"] is None:
            continue
        name = _file(entry)
        row = decide(name)
        if isinstance(row, Ships):
            # What the model draws is in its own entry -- `components` cites
            # each mesh by URL -- so the notices it owes are read from there,
            # not only from the row someone wrote.
            missing = owed_notices(json.dumps(entry)) - set(row.notices)
            if missing:
                raise NotShippable(f"models/{name} draws from {sorted(missing)}, "
                                   f"whose text must travel with it, and its "
                                   f"row names {list(row.notices)}")
            boards[board] = entry
            shipped[name] = row
        else:
            withheld[name] = row

    libraries: dict[str, list[dict[str, object]]] = {}
    parts = index.get("parts", {"libraries": {}})
    for library, entries in parts["libraries"].items():
        entries = [entry for entry in entries if entry["file"] is not None]
        if not entries:
            continue
        for entry in entries:
            # At the pinned commit, whose licence is the one that was read.
            if not str(entry["source"]).startswith(f"{import_3d_model.KICAD_3D}/"):
                raise UnlistedModel(
                    f"models/{_file(entry)} is from {entry['source']}, not "
                    f"{import_3d_model.KICAD_3D}/: no licence for it is recorded here")
        libraries[library] = entries

    selected = {**index, "boards": boards, "parts": {**parts, "libraries": libraries}}
    files = sorted({*shipped, *(_file(entry) for entries in libraries.values()
                                for entry in entries)})
    missing = [name for name in files if name not in on_disk]
    if missing:
        raise UnlistedModel(f"index.json names {missing}, which are not on disk")
    return Selection(selected, files, shipped, withheld)


def model_notice(selection: Selection, texts: dict[str, str]) -> str:
    """`models/NOTICE.txt`: what each shipped model is, whose, and under what.

    `texts` holds each `NOTICE_TEXTS` entry a shipped row names, read.
    """
    lines = ["# The 3D models on this site"]
    if selection.shipped:
        lines += [
            "",
            f"Each board model here is published under [{SHIPPED_AS}]({CC_BY_SA_4}). "
            "It was composed by OpenHardware's tools/compose_board_3d.py from the "
            "board file named below, which gives its outline and where each "
            f"component sits, and from {COMPONENTS}. Changes were made: the board "
            "file's geometry is tessellated into a glTF mesh with component "
            "meshes placed on it.",
            "",
        ]
    sources = {source.name: source for source in board_sources.SOURCES}
    for name, row in sorted(selection.shipped.items()):
        source = sources[row.source]
        at = f" at commit {source.fetch.commit}" if source.fetch.commit else ""
        lines.append(f"* `{name}`: from {source.vendor}'s board file, "
                     f"{source.fetch.url}{at}, {source.licence.name}.")
        lines.extend(f"  It also draws parts out of {key}, under the MIT licence "
                     f"below." for key in row.notices)
    parts = [entry for entries in selection.index["parts"]["libraries"].values()
             for entry in entries]
    if parts:
        lines += ["", f"`parts/` holds component meshes from {KICAD_PACKAGES3D} "
                      f"at commit {KICAD_COMMIT}, {COMPONENTS.split(': ')[1]}, "
                      f"published here under [{SHIPPED_AS}]({CC_BY_SA_4}). "
                      "Changes were made: each is KiCad's STEP file named below, "
                      "tessellated into a glTF mesh by OpenHardware's "
                      "tools/import_3d_model.py.", ""]
        lines += [f"* `{_file(entry)}`: {entry['source']}" for entry in parts]
    named = sorted({key for row in selection.shipped.values() for key in row.notices})
    for key in named:
        lines += ["", f"## {key}", "", "```text", texts[key].rstrip("\n"), "```"]
    return "\n".join(lines) + "\n"


def runtime_notice(texts: dict[str, str]) -> str:
    """`NOTICE.txt` at the site's root: the runtime's licences, whole.

    `texts` holds every `RUNTIME_TEXTS` and `EMSCRIPTEN_TEXTS` entry, read.
    """
    lines = [
        "# Notices",
        "",
        "OpenHardware is MIT; its LICENSE is in the repository it is built "
        "from. This site also carries, unmodified, the Pyodide runtime -- "
        "CPython compiled to WebAssembly by Emscripten -- whose licences "
        "follow, and three.js, whose licence is vendor/LICENSE.",
        "",
        f"Pyodide's source, as the release here was built from it: "
        f"{PYODIDE_SOURCE}. CPython's: {CPYTHON_SOURCE}.",
        "",
        "The 3D models' notices -- whose each is, and the licence it is "
        "published under -- are in models/NOTICE.txt.",
    ]
    for title in [*RUNTIME_TEXTS, *EMSCRIPTEN_TEXTS]:
        lines += ["", f"## {title}", "", "```text", texts[title].rstrip("\n"), "```"]
    return "\n".join(lines) + "\n"


def on_disk(models: pathlib.Path = MODELS) -> list[str]:
    """Every `.glb` under `models`, relative to it."""
    return sorted(path.relative_to(models).as_posix()
                  for path in models.rglob("*.glb"))


def main() -> int:
    present = on_disk()
    index_file = MODELS / "index.json"
    if not index_file.is_file():
        print(f"no {index_file.relative_to(REPO)}: nothing built here, nothing ships")
        return 0
    selection = select(json.loads(index_file.read_text(encoding="utf-8")), present)
    for name, row in sorted(selection.shipped.items()):
        print(f"ships     {name}: {row.source}, {board_licence(row).name}")
    for name, row in sorted(selection.withheld.items()):
        print(f"withheld  {name}: {row.why}")
    parts = [name for name in selection.files if name.startswith("parts/")]
    print(f"ships     {len(parts)} parts from {KICAD_PACKAGES3D}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
