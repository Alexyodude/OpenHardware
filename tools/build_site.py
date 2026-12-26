#!/usr/bin/env python3
# OpenHardware - the emulator page as files a static host can serve.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Build `build/site/`: the emulator page, its Python and its cores, no server.

    python tools/build_site.py          # -> build/site/, replacing what was there
    python -m http.server -d build/site 8123

Per OH-238 and `docs/superpowers/plans/2026-10-16-static-site.md`. The page is
`webui/static/emulator.html` with `inpage/transport.js` loaded first, which
answers its `/api/*` requests from a Worker running this repository's own
Python under Pyodide. Nothing the page loads comes from anywhere but the
folder this writes.

## What goes in, and from where

| in `build/site/`      | from                                                   |
|---|---|
| `index.html`, page JS | `webui/static/`; `page()` adds the transport, the compiler, the hand-off and the notice |
| `inpage/`             | `webui/static/inpage/`                                 |
| `pyodide/`            | the pinned Pyodide release, fetched and sha256-checked |
| `openhardware.zip`    | `BUNDLE`, plus every core compiled by `wasm_cores()`   |
| `compiler/`           | `tools/build_compiler.py` (OH-244): GCC as WebAssembly, what a build reads and its NOTICE.txt; and `webui/static/compiler/` |
| `404.html`            | `not_found()`                                          |
| `_headers`            | `headers()`, with the page's Content-Security-Policy |

The compiler's source is not in the site: it goes to `build/release/` as one
archive, which belongs on the GitHub release that `compiler/NOTICE.txt` names
(OH-376). Publish the site only once the archive is there.

## Why the cores are compiled here and not by CMake

They are wasm **side modules**, which `ctypes.CDLL` inside Pyodide loads the
way it loads a `.so` on Linux -- so `core/*/abi.py` binds them unchanged. A
side module has to be built by the Emscripten that built Pyodide, with its
exception model, and CMake's Emscripten toolchain turns a SHARED library into
a static one. So this calls `em++` once per core on the sources the core's own
`CMakeLists.txt` names (`core_sources`), with Pyodide's flags.

## One build at a time

The output folder is replaced whole, and two builds into it at once would
interleave. `LOCK` is taken with `O_EXCL` before anything is written and
removed after; a second build refuses and names the holder. Like a ticket
lock, it never expires on its own: a lock left by a killed build is deleted
by hand, after checking nothing is building.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.client
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import typing
import urllib.error
import urllib.request
import zipfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import build_compiler, build_core, compiler_pins, site_licences  # noqa: E402

STATIC = REPO / "webui" / "static"
SITE = REPO / "build" / "site"
LOCK = REPO / "build" / "site.lock"
CACHE = REPO / "third_party" / "site-cache"
PYPROJECT = REPO / "pyproject.toml"

#: What goes on the GitHub release and not in the site, and the page of
#: releases it goes on.
RELEASE_DIR = REPO / "build" / "release"
RELEASES = "https://github.com/Alexyodude/OpenHardware/releases"

#: Cloudflare Pages' limit on one file, 25 MiB:
#: https://developers.cloudflare.com/pages/platform/limits/
FILE_LIMIT = 25 * 1024 * 1024

#: Where build_compiler.NOTICE says the source is, and what the site's copy
#: says instead. Every `source/` path further down it holds in either.
NOTICE_OPENING = """The compiler in this copy of OpenHardware
=======================================

The page fetches what is listed below the first time Build is pressed, and
compiles sketches with it in your browser tab. It is free software; these are
"""
SOURCE_BESIDE = """its terms, and source/ beside this file is its source. The page never fetches
anything in source/.
"""
SOURCE_ON_RELEASE = """its terms. Its source is one archive on this release's page at GitHub, and each
source/ path below is a path inside that archive:

    {url}
    sha256 {sha256}
"""

#: Cloudflare Pages answers a path that is not there with this file and a
#: 404. With no 404.html at the root it answers index.html and a 200, so a
#: file missing from the site would load as a page.
#: https://developers.cloudflare.com/pages/configuration/serving-pages/
#: Its links are absolute, since the path that is not there may be any depth.
#: It runs no script, so it follows the system's theme and not one chosen on
#: the page.
NOT_FOUND = """<!doctype html>
<html lang="en">
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Not found - OpenHardware</title>
{icon}
<link rel="stylesheet" href="/emulator.css" />
<link rel="stylesheet" href="/inpage/inpage.css" />
<div class="bar">
{home}
  <div class="brand"><span class="name">OpenHardware Arduino simulator</span></div>
</div>
<main class="lost">
  <h1>There is no page here</h1>
  <p>The simulator is at the front of this site.</p>
  <a class="go" href="/">Open the simulator</a>
</main>
</html>
"""

#: The link to haas-lab at the start of the page's bar, mark and all.
HOME_LINK = re.compile(r'  <a class="home" .*?</a>', re.DOTALL)
#: The mark as the page's icon, which without a link is a request for
#: `/favicon.ico`.
ICON_LINK = re.compile(r'<link rel="icon" [^>]*>')


def not_found(html: str) -> str:
    """`404.html`: `NOT_FOUND`, wearing `emulator.html`'s link home and icon."""
    links = []
    for pattern in (HOME_LINK, ICON_LINK):
        found = pattern.findall(html)
        if len(found) != 1:
            raise SiteError(f"emulator.html carries {len(found)} links matching "
                            f"{pattern.pattern!r}; not_found() expects one")
        links.append(found[0])
    home, icon = links
    return NOT_FOUND.format(home=home, icon=icon)


#: What the page and its Workers may load, as `headers()` completes it. An
#: uploaded image runs in a core compiled from C++, so a memory error there may
#: become script in Pyodide's Worker, and this is what keeps such a script from
#: sending anything to another origin (OH-246). It is a header because a Worker
#: takes its policy from the answer it was loaded with and never from the page.
#: `'wasm-unsafe-eval'` compiles WebAssembly and allows no `eval`; the page's
#: `style=` attributes are what `style-src-attr` is for, and `data:` its icon.
POLICY = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval' {scripts}; "
          "style-src 'self'; style-src-attr 'unsafe-inline'; img-src 'self' data:; "
          "connect-src 'self'; worker-src 'self'; object-src 'none'; base-uri 'self'; "
          "form-action 'none'; frame-ancestors 'none'")

#: What Cloudflare Pages adds to every answer, in its `_headers` format, which it
#: reads and does not serve. The page is on a subdomain of a site people sign in
#: to, so no other page may frame it, and a file is only the type it was served
#: as. The compiler's Worker imports the script beside each tool from a `blob:`,
#: which nothing else here may do; `!` takes the first rule's policy away, since
#: two would both be enforced.
#: https://developers.cloudflare.com/pages/configuration/headers/
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  Content-Security-Policy: {page}
/compiler/worker.js
  ! Content-Security-Policy
  Content-Security-Policy: {compiler}
"""

#: A script written in the page itself, which its policy names by hash.
INLINE_SCRIPT = re.compile(r"<script(?![^>]*\ssrc=)[^>]*>(.*?)</script>", re.DOTALL)


class Pinned(typing.NamedTuple):
    """A file fetched at build time, and the only bytes it may be."""

    url: str
    sha256: str
    size: int


#: Pyodide's runtime, which the page loads from `pyodide/`. Its platform is
#: `emscripten_5_0_3` (`pyodide-lock.json`), which is why `EMSCRIPTEN_VERSION`
#: is what it is: a side module must come from the Emscripten that built the
#: main module it is loaded into.
PYODIDE = Pinned(
    "https://github.com/pyodide/pyodide/releases/download/314.0.7/"
    "pyodide-core-314.0.7.tar.bz2",
    "2abdcc2e35208af406e07724cffa85bc582ced97e9028383ecf5462541393f95",
    6_757_104,
)

#: The files of that release the page loads, and the name each is shipped
#: under. The rest of the tarball -- node's CLI launcher, `python.exe`,
#: TypeScript declarations -- is not shipped.
#:
#: **The two ES modules are renamed to end `.js`, byte for byte as released.**
#: A browser refuses a module served as anything but JavaScript, and on
#: Windows `python -m http.server` types `.mjs` from the registry, which on
#: the machine this was built on says `text/plain` (`HKCR\.mjs`): the page
#: stopped at `pyodide.mjs` with nothing in its console. Every server types
#: `.js`. `inpage/worker.js` imports the asm module itself and hands it to
#: `loadPyodide` as `createPyodideModule`, the option Pyodide documents for a
#: worker that cannot use its own `import()` of `pyodide.asm.mjs`.
PYODIDE_RUNTIME = {
    "pyodide.mjs": "pyodide.mjs.js",
    "pyodide.asm.mjs": "pyodide.asm.mjs.js",
    "pyodide.asm.wasm": "pyodide.asm.wasm",
    "python_stdlib.zip": "python_stdlib.zip",
    "pyodide-lock.json": "pyodide-lock.json",
}

EMSCRIPTEN_VERSION = "5.0.3"

#: Pyodide's own `CFLAGS_BASE` (its Makefile.envs at 314.0.7: `-O2 -fPIC
#: -fwasm-exceptions -sSUPPORT_LONGJMP=wasm`) plus what makes a side module,
#: and the hidden visibility CMakeLists.txt gives the native build, so the
#: module exports what the core marks for export and nothing else.
SIDE_MODULE_FLAGS = (
    "-std=c++17",
    "-O2",
    "-fPIC",
    "-fwasm-exceptions",
    "-sSUPPORT_LONGJMP=wasm",
    "-sSIDE_MODULE=1",
    "-fvisibility=hidden",
    "-fvisibility-inlines-hidden",
)

#: What the emulator page loads, relative to `webui/static/`. Not the whole
#: directory: `index.html`, `app.js`, `board.js` and `scene3d.js` are the
#: bridge page's, which drives PICSimLab and has no place here.
PAGE_FILES = (
    "emulator.css",
    "emulator.js",
    "board3d-panel.js",
    "board3d.js",
    "wires.js",
    "circuit.js",
    "pad-labels.js",
    "parts.js",
    "clock.js",
    "trace.js",
    "trace-seams.js",
    "trace-panel.js",
    "vendor/three.module.js",
    "vendor/three.core.js",
    "vendor/OrbitControls.js",
    "vendor/LICENSE",
    "inpage/transport.js",
    "inpage/worker.js",
    "inpage/inpage.css",
    "inpage/compile.js",
    "inpage/handoff.js",
    "compiler/build.js",
    "compiler/worker.js",
)

#: The Python the page runs, as globs from the repository root.
#:
#: **Measured, not guessed** (2026-10-16): Pyodide under node, an audit hook
#: recording every file opened, every route called, all six samples run and
#: two boards loaded. `tools/` is eight modules because `emulator_server`
#: imports `import_firmware`, `compile` reads `board_manifest`, and the
#: catalogue reads the board files through `import_board`, `eagle` and
#: `kicad`. Each core's `CMakeLists.txt` is in because `build_core.cores()`
#: is how a core is known to exist. `tests/webui/test_site_pyodide.py` boots
#: the bundle alone, so a module missing from here fails there by name.
BUNDLE = (
    "webui/*.py",
    "webui/boards/*.py",
    "webui/boards/*.json",
    "webui/devices/*.py",
    "webui/parts/*.py",
    "webui/arduino/variants/*/soc/soc_caps.h",
    "core/*.py",
    "core/*/*.py",
    "core/*/CMakeLists.txt",
    "tools/__init__.py",
    "tools/board_manifest.py",
    "tools/board_sources.py",
    "tools/build_core.py",
    "tools/eagle.py",
    "tools/import_board.py",
    "tools/import_firmware.py",
    "tools/kicad.py",
)

#: Every zip entry carries this date, so one tree always zips to one sha256.
ZIP_EPOCH = (1980, 1, 1, 0, 0, 0)


class SiteError(Exception):
    """The site could not be built, and why."""


# --- the lock -----------------------------------------------------------------


def take_lock(lock: pathlib.Path) -> None:
    """Create `lock`, or refuse naming whoever holds it."""
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        handle = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        holder = lock.read_text(encoding="utf-8", errors="replace").strip()
        raise SiteError(
            f"another build holds {lock} ({holder or 'no holder written'}): "
            f"one build at a time. If none is running, delete that file."
        ) from None
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(f"pid {os.getpid()} since "
                  f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')}\n")


# --- the cores ----------------------------------------------------------------


def core_sources(core: str) -> list[pathlib.Path]:
    """The `.cc` files `core/<core>/CMakeLists.txt` builds its library from.

    Read out of `add_library(<core> SHARED ...)` rather than globbed, so the
    browser's core is the native one, file for file.
    """
    cmake = build_core.CORE_DIR / core / "CMakeLists.txt"
    text = cmake.read_text(encoding="utf-8")
    found = re.search(rf"add_library\(\s*{re.escape(core)}\s+SHARED\s+([^)]*)\)",
                      text)
    if found is None:
        raise SiteError(f"{cmake}: expected add_library({core} SHARED ...), "
                        f"found none")
    words = [word for line in found.group(1).splitlines()
             for word in line.split("#", 1)[0].split()]
    sources = [cmake.parent / word for word in words]
    missing = [str(path) for path in sources if not path.is_file()]
    if missing or not sources:
        raise SiteError(f"{cmake} names sources that are not there: "
                        f"{missing or 'none at all'}")
    return sources


def emscripten() -> pathlib.Path:
    """Emscripten's own directory: under `$EMSDK` where it is set (emsdk's
    environment script sets it), else under `third_party/emsdk`."""
    root = (pathlib.Path(os.environ["EMSDK"]) if os.environ.get("EMSDK")
            else REPO / "third_party" / "emsdk")
    return root / "upstream" / "emscripten"


def em_cxx() -> list[str]:
    """The command that runs Emscripten's `em++`, checked to be 5.0.3.

    Run through this interpreter rather than as `em++`, which is a `.bat` on
    Windows and a shell script elsewhere.
    """
    script = emscripten() / "em++.py"
    if not script.is_file():
        raise SiteError(
            f"no Emscripten at {script}. Install the one Pyodide was built "
            f"with:\n  git clone https://github.com/emscripten-core/emsdk "
            f"third_party/emsdk\n  python third_party/emsdk/emsdk.py install "
            f"{EMSCRIPTEN_VERSION}\n  python third_party/emsdk/emsdk.py "
            f"activate {EMSCRIPTEN_VERSION}")
    command = [sys.executable, str(script)]
    done = subprocess.run([*command, "--version"], capture_output=True,
                          text=True, check=False)
    first = (done.stdout.splitlines() or [""])[0]
    if done.returncode != 0 or f") {EMSCRIPTEN_VERSION} (" not in first:
        raise SiteError(
            f"{script} must be Emscripten {EMSCRIPTEN_VERSION}, the one "
            f"Pyodide's main module was linked by; it reported "
            f"{first or done.stderr.strip()!r}")
    return command


def wasm_cores(out: pathlib.Path) -> list[pathlib.Path]:
    """Every core in `core/`, compiled to `out/lib<core>.so`."""
    out.mkdir(parents=True, exist_ok=True)
    command = em_cxx()
    built = []
    for core in build_core.cores():
        target = out / f"lib{core}.so"
        # The prefix map keeps the machine's own path out of the module:
        # `assert` compiles `__FILE__` in, and a build on the owner's machine
        # carried C:\Users\<name>\... in a file the site publishes.
        done = subprocess.run(
            [*command, *SIDE_MODULE_FLAGS, f"-ffile-prefix-map={REPO}=.",
             f"-I{build_core.CORE_DIR / core}",
             *map(str, core_sources(core)), "-o", str(target)],
            capture_output=True, text=True, check=False)
        if done.returncode != 0:
            raise SiteError(f"em++ failed on core/{core} "
                            f"(exit {done.returncode}):\n{done.stderr}")
        built.append(target)
    return built


# --- Pyodide ------------------------------------------------------------------


#: How long a server may say nothing, and the waits before a download that
#: failed is asked for again.
TIMEOUT_S = 120.0
RETRY_WAITS_S = (2.0, 10.0)


def _download(url: str) -> bytes:
    """What `url` answers. A dropped connection, a timeout or a 5xx may pass, so
    each is asked again; a 404 or any other refusal is an answer, and is not."""
    waits = iter(RETRY_WAITS_S)
    while True:
        try:
            with urllib.request.urlopen(url, timeout=TIMEOUT_S) as response:
                return response.read()
        except (OSError, http.client.HTTPException) as exc:
            refused = isinstance(exc, urllib.error.HTTPError) and exc.code < 500
            wait = None if refused else next(waits, None)
            if wait is None:
                raise SiteError(f"{url}: {exc}") from exc
            print(f"{url}: {exc}; asking again in {wait:g} s", file=sys.stderr)
            time.sleep(wait)


def fetch_pinned(pin: Pinned) -> pathlib.Path:
    """`pin`'s file in `third_party/site-cache/`, fetched once and checked.

    Cached under its hash as well as its name: four of the licence texts the
    site carries are each called LICENSE.
    """
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{pin.sha256[:12]}-{pin.url.rsplit('/', 1)[1]}"
    if not path.is_file():
        partial = path.with_name(path.name + ".part")
        partial.write_bytes(_download(pin.url))
        partial.replace(path)
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if len(data) != pin.size or digest != pin.sha256:
        raise SiteError(
            f"{path} is {len(data)} bytes with sha256 {digest}; {pin.url} is "
            f"pinned at {pin.size} bytes, {pin.sha256}. Delete it to refetch, "
            f"or re-pin after reading why it changed.")
    return path


def pyodide_runtime(dest: pathlib.Path) -> list[pathlib.Path]:
    """Unpack `PYODIDE_RUNTIME` from the pinned release into `dest`."""
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    with tarfile.open(fetch_pinned(PYODIDE), "r:bz2") as archive:
        for name, shipped in PYODIDE_RUNTIME.items():
            member = archive.extractfile(f"pyodide/{name}")
            if member is None:
                raise SiteError(f"pyodide/{name} is not a file in {PYODIDE.url}")
            (dest / shipped).write_bytes(member.read())
            written.append(dest / shipped)
    platform = json.loads((dest / "pyodide-lock.json").read_bytes())["info"]["platform"]
    wanted = "emscripten_" + EMSCRIPTEN_VERSION.replace(".", "_")
    if platform != wanted:
        raise SiteError(f"this Pyodide was built for {platform}; the cores are "
                        f"built for {wanted}, and a side module from one will "
                        f"not link into the other")
    return written


# --- the bundle ---------------------------------------------------------------


def bundle_files() -> list[pathlib.Path]:
    """Every file `BUNDLE` names, sorted, each once."""
    found = {path for pattern in BUNDLE for path in REPO.glob(pattern)
             if path.is_file()}
    empty = [pattern for pattern in BUNDLE if not any(REPO.glob(pattern))]
    if empty:
        raise SiteError(f"BUNDLE patterns that match nothing: {empty}")
    return sorted(found)


def bundle(cores: list[pathlib.Path], dest: pathlib.Path) -> pathlib.Path:
    """`dest/openhardware.zip`: the Python, and the cores under build/lib/."""
    entries = [(path.relative_to(REPO).as_posix(), path.read_bytes())
               for path in bundle_files()]
    lib = build_core.LIB_DIR.relative_to(REPO).as_posix()
    entries += [(f"{lib}/{core.name}", core.read_bytes()) for core in cores]
    target = dest / "openhardware.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in sorted(entries):
            info = zipfile.ZipInfo(name, date_time=ZIP_EPOCH)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, data)
    return target


# --- the page -----------------------------------------------------------------

#: The tag `page()` puts the transport in front of. It must be there exactly
#: once: twice and the transport would run before only one of them.
EMULATOR_SCRIPT = '<script src="/emulator.js"></script>'
TRANSPORT_SCRIPT = '<script src="inpage/transport.js"></script>'
#: The compiler goes between them: it wraps the transport's fetch (OH-244).
COMPILE_SCRIPT = '<script src="inpage/compile.js"></script>'
#: Then "Run on a real board" and `?board=`, before emulator.js so that it is
#: watching the board picker when emulator.js fills it (OH-377).
HANDOFF_SCRIPT = '<script src="inpage/handoff.js"></script>'

#: The page's stylesheet, and the notice's, which follows it (OH-239).
EMULATOR_STYLE = '<link rel="stylesheet" href="/emulator.css" />'
INPAGE_STYLE = '<link rel="stylesheet" href="inpage/inpage.css" />'

# emulator.html loads its own files from the server's root, which is where the
# local server puts them. A static host may serve this site from a folder whose
# root is another site, so each of those references becomes relative to the
# page (OH-240). A fetch the page's scripts make from the root, as board3d.js
# makes for /models/, is moved into the folder by inpage/transport.js instead,
# since those files are not adapted.
EMULATOR_SCRIPT_HERE = '<script src="emulator.js"></script>'
EMULATOR_STYLE_HERE = '<link rel="stylesheet" href="emulator.css" />'
PANEL_SCRIPT = '<script type="module" src="/board3d-panel.js"></script>'
PANEL_SCRIPT_HERE = '<script type="module" src="board3d-panel.js"></script>'
CLOCK_IMPORT = 'import { Clock, TICK_STEPS } from "/clock.js";'
CLOCK_IMPORT_HERE = 'import { Clock, TICK_STEPS } from "./clock.js";'
TRACE_SCRIPT = '<script type="module" src="/trace-panel.js"></script>'
TRACE_SCRIPT_HERE = '<script type="module" src="trace-panel.js"></script>'

#: The import map's entries. Its last line is new: board3d-panel.js imports
#: "/board3d.js", and an import map remaps a specifier written as a path,
#: so the one script that names a module from the root needs no edit.
IMPORT_MAP = ('"three": "/vendor/three.module.js",\n'
              '    "three/addons/controls/OrbitControls.js": "/vendor/OrbitControls.js"')
IMPORT_MAP_HERE = ('"three": "./vendor/three.module.js",\n'
                   '    "three/addons/controls/OrbitControls.js": "./vendor/OrbitControls.js",\n'
                   '    "/board3d.js": "./board3d.js"')

#: The end of the bar. The notice goes right under it, before the bench.
BAR_END = """aria-label="Switch between light and dark">◐</button>
</div>"""

#: Where this copy runs and what it cannot do there, before anything on the
#: bench. `#inpage-status` is where `inpage/transport.js` reports the
#: runtime starting, and why, if it did not.
NOTICE = """<aside class="inpage" aria-label="About this copy">
  <p>Runs in your browser, with no server.
    <span id="inpage-status" role="status">Starting…</span></p>
  <details>
    <summary>About this copy</summary>
    <p>It builds a sketch in this tab for the boards whose compiler it carries,
      and fetches that compiler the first time you press Build
      (<a href="compiler/NOTICE.txt">its licences and source</a>). To build
      for any other board, run <code>python webui/emulator_server.py</code>
      from a checkout. To use an image you compiled yourself, open
      "Load a compiled file instead". There are sample 8086 programs too. Whose work is in it, and
      under what licence: <a href="NOTICE.txt">NOTICE.txt</a>.
      <span id="inpage-release"></span></p>
  </details>
</aside>"""

#: The Build button, disabled in the page itself rather than by a script.
#: `emulator.js` reflects whether a board builds when the picker CHANGES, not
#: when it is first filled; `inpage/compile.js` does that first one, once the
#: board list is in, and until then nothing can be built.
BUILD_BUTTON = '<button id="sketch-build" class="primary">'
BUILD_BUTTON_HERE = ('<button id="sketch-build" class="primary" disabled '
                     'title="Waiting for the board list">')

#: Each `(anchor, replacement)` `page()` makes in `emulator.html`. Every
#: anchor must be there exactly once: an anchor that moved would otherwise
#: leave the page silently without the notice, or with a live Build button.
ADAPTATIONS = (
    (EMULATOR_STYLE, f"{EMULATOR_STYLE_HERE}\n{INPAGE_STYLE}"),
    (IMPORT_MAP, IMPORT_MAP_HERE),
    (BAR_END, f"{BAR_END}\n\n{NOTICE}"),
    (BUILD_BUTTON, BUILD_BUTTON_HERE),
    (EMULATOR_SCRIPT, f"{TRANSPORT_SCRIPT}\n{COMPILE_SCRIPT}\n{HANDOFF_SCRIPT}\n"
                      f"{EMULATOR_SCRIPT_HERE}"),
    (PANEL_SCRIPT, PANEL_SCRIPT_HERE),
    (CLOCK_IMPORT, CLOCK_IMPORT_HERE),
    (TRACE_SCRIPT, TRACE_SCRIPT_HERE),
)


def _once(html: str, anchor: str) -> None:
    count = html.count(anchor)
    if count != 1:
        raise SiteError(f"emulator.html carries {anchor!r} {count} times; "
                        f"page() expects it exactly once")


def page(html: str) -> str:
    """`emulator.html` -> the static site's `index.html`: `ADAPTATIONS`.

    The transport goes first, so that every `fetch` the page's own scripts
    make -- `emulator.js` is a classic script and runs as soon as it is
    parsed -- already finds it in place.
    """
    for anchor, _ in ADAPTATIONS:
        _once(html, anchor)
    for anchor, replacement in ADAPTATIONS:
        html = html.replace(anchor, replacement)
    return html


# --- which release this is ----------------------------------------------------

#: Where the notice says which release the page is and what it was built from
#: (OH-243). `page()` leaves it empty and `stamp()` fills it, so `page()` stays
#: a function of `emulator.html` alone.
RELEASE_SLOT = '<span id="inpage-release"></span>'


def version(pyproject: pathlib.Path = PYPROJECT) -> str:
    """`[project] version`: what the page says it is, and what a release tag
    must name -- `.github/workflows/pages.yml` refuses any other."""
    try:
        stated = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise SiteError(f"{pyproject} could not be read: {exc}") from exc
    found = stated.get("project", {}).get("version")
    if not isinstance(found, str):
        raise SiteError(f"{pyproject} states no [project] version as a string; "
                        f"it has {found!r}")
    return found


def _git(repo: pathlib.Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(repo), *args],
                              capture_output=True, text=True, check=True)
    except subprocess.CalledProcessError as exc:
        raise SiteError(
            f"git {args[0]} in {repo} failed: {exc.stderr.strip()}. The page "
            f"says which commit it was built from, so it is built from a clone "
            f"of the repository, not from a source archive.") from exc
    except OSError as exc:
        raise SiteError(f"git {args[0]} in {repo} did not run: {exc}") from exc
    return done.stdout.strip()


def commit(repo: pathlib.Path = REPO,
           shipped: typing.Sequence[pathlib.Path] = ()) -> str:
    """The commit `repo` is at, as 12 hex digits, and "with local changes"
    after it when a tracked file differs, or when a file the build copies out
    of `repo` -- `shipped` -- is not tracked at all: either way the site is
    not that commit's.

    Any other untracked file is not counted. A checkout here usually has
    another session's new files lying in it, which the site does not ship.
    """
    head = _git(repo, "rev-parse", "--short=12", "HEAD")
    changed = _git(repo, "status", "--porcelain", "--untracked-files=no")
    names = [path.relative_to(repo).as_posix() for path in shipped]
    untracked = _git(repo, "ls-files", "--others", "--", *names) if names else ""
    return f"{head} with local changes" if changed or untracked else head


def stamp(html: str, release: str, built_from: str) -> str:
    """`page()`'s output, its notice naming the release and the commit."""
    count = html.count(RELEASE_SLOT)
    if count != 1:
        raise SiteError(f"the page carries {RELEASE_SLOT!r} {count} times; "
                        f"stamp() expects it exactly once")
    return html.replace(RELEASE_SLOT, f'<span id="inpage-release">This is '
                        f'OpenHardware {release}, built from {built_from}.</span>')


def headers(html: str) -> str:
    """The site's `_headers`, where `html` is the finished `index.html`: a
    browser runs an inline script only if the policy has its exact sha256."""
    scripts = " ".join(
        f"'sha256-{base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()}'"
        for script in INLINE_SCRIPT.findall(html))
    return HEADERS.format(page=POLICY.format(scripts=scripts),
                          compiler=POLICY.format(scripts="blob:"))


# --- what may ship, and the notices -------------------------------------------

#: What the page is given when this machine has built no models, as CI has
#: not: the page draws every board as its footprint, and asks for no file.
NO_MODELS = {"units": "mm", "boards": {}, "parts": {"libraries": {}}}


def _text(pin: site_licences.Pinned) -> str:
    return fetch_pinned(Pinned(*pin)).read_text(encoding="utf-8")


def models(dest: pathlib.Path,
           source: pathlib.Path = site_licences.MODELS) -> site_licences.Selection:
    """The models `tools/site_licences.py` lets ship, from `source` into
    `dest`, with an `index.json` naming only them and `NOTICE.txt`.

    `index.json` is written even when nothing ships, so the page's request
    for it is answered rather than refused.
    """
    index_file = source / "index.json"
    index = (json.loads(index_file.read_text(encoding="utf-8"))
             if index_file.is_file() else NO_MODELS)
    selection = site_licences.select(index, site_licences.on_disk(source))
    for name in selection.files:
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, dest / name)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "index.json").write_text(json.dumps(selection.index, indent=1),
                                     encoding="utf-8")
    named = {key for row in selection.shipped.values() for key in row.notices}
    texts = {key: _text(site_licences.NOTICE_TEXTS[key]) for key in named}
    (dest / "NOTICE.txt").write_text(site_licences.model_notice(selection, texts),
                                     encoding="utf-8")
    return selection


def runtime_notice(dest: pathlib.Path) -> pathlib.Path:
    """`NOTICE.txt`: every licence the vendored runtime is under, whole."""
    texts = {title: _text(pin) for title, pin in site_licences.RUNTIME_TEXTS.items()}
    for title, relative in site_licences.EMSCRIPTEN_TEXTS.items():
        path = emscripten() / relative
        if not path.is_file():
            raise SiteError(f"{title}'s licence is not at {path}")
        texts[title] = path.read_text(encoding="utf-8")
    notice = dest / "NOTICE.txt"
    notice.write_text(site_licences.runtime_notice(texts), encoding="utf-8")
    return notice


# --- the compiler -------------------------------------------------------------


def compiler(dest: pathlib.Path, archive: pathlib.Path) -> dict[str, object]:
    """`compiler/`: tools/build_compiler.py's bundle, built now, beside the
    two scripts PAGE_FILES puts there. Its source/ goes to `archive` instead,
    and the site's NOTICE.txt says where that is. Returns the manifest.

    The site distributes GCC's object code, and GPL-3.0 section 6(d) lets the
    source be on another server when clear directions to it are beside the
    object code. Most of its size is archives over FILE_LIMIT.
    """
    try:
        manifest = build_compiler.build()
    except build_compiler.CompilerError as exc:
        raise SiteError(f"the compiler: {exc}") from exc
    source = build_compiler.COMPILER / "source"
    if not source.is_dir():
        raise SiteError(f"{source} is not there, and the site may not be published without it")
    source_archive(source, archive)
    shutil.copytree(build_compiler.COMPILER, dest, dirs_exist_ok=True,
                    ignore=lambda folder, _: {"source"}
                    if pathlib.Path(folder) == build_compiler.COMPILER else set())
    notice = dest / "NOTICE.txt"
    text = notice.read_text(encoding="utf-8")
    if not text.startswith(NOTICE_OPENING + SOURCE_BESIDE) or text.count(SOURCE_BESIDE) != 1:
        raise SiteError("the compiler's NOTICE.txt no longer opens with NOTICE_OPENING and "
                        "SOURCE_BESIDE, so it cannot be pointed at the release")
    with archive.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    notice.write_text(text.replace(SOURCE_BESIDE, SOURCE_ON_RELEASE.format(
        url=f"{RELEASES}/download/v{version()}/{archive.name}", sha256=digest)),
        encoding="utf-8")
    return manifest


def source_archive(source: pathlib.Path, archive: pathlib.Path) -> None:
    """`source` as the tar `archive`, the same bytes for the same files: a
    release job that runs again finds the archive it put there the first time.
    Not compressed, since nearly all of it is compressed archives."""
    def plain(member: tarfile.TarInfo) -> tarfile.TarInfo:
        member.mtime = member.uid = member.gid = 0
        member.uname = member.gname = ""
        member.mode = 0o644
        return member

    with tarfile.open(archive, "w") as tar:
        for path in sorted(source.rglob("*")):
            if path.is_file():
                tar.add(path, f"source/{path.relative_to(source).as_posix()}", filter=plain)


# --- the whole thing ----------------------------------------------------------


def _write_site(site: pathlib.Path, release_dir: pathlib.Path) -> dict[str, int]:
    """Everything into `site`, and the compiler's source into `release_dir`;
    both are empty. Returns bytes per part."""
    try:
        compiler_pins.fetch_all()
    except build_compiler.CompilerError as exc:
        raise SiteError(f"the compiler's downloads: {exc}") from exc
    for name in PAGE_FILES:
        source = STATIC / name
        if not source.is_file():
            raise SiteError(f"PAGE_FILES names {source}, which is not there")
        (site / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, site / name)
    html = (STATIC / "emulator.html").read_text(encoding="utf-8")
    # The compiler's bundle is built, not tracked, so what the release says it
    # was built from names what builds it.
    shipped = [*(STATIC / name for name in PAGE_FILES), STATIC / "emulator.html",
               *bundle_files(), pathlib.Path(build_compiler.__file__),
               *sorted(path for path in build_compiler.TOOLCHAIN_DIR.iterdir() if path.is_file())]
    release, built_from = version(), commit(REPO, shipped)
    print(f"  release   OpenHardware {release}, built from {built_from}")
    index = stamp(page(html), release, built_from)
    (site / "index.html").write_text(index, encoding="utf-8")
    (site / "404.html").write_text(not_found(html), encoding="utf-8")
    (site / "_headers").write_text(headers(index), encoding="utf-8", newline="\n")

    runtime = pyodide_runtime(site / "pyodide")
    notice = runtime_notice(site)
    selection = models(site / "models")
    for name, row in sorted(selection.shipped.items()):
        print(f"  ships     models/{name}")
    for name, row in sorted(selection.withheld.items()):
        print(f"  withheld  models/{name}: {row.why}")
    with tempfile.TemporaryDirectory() as scratch:
        cores = wasm_cores(pathlib.Path(scratch))
        zipped = bundle(cores, site)
        cores_size = sum(core.stat().st_size for core in cores)
    archive = release_dir / f"openhardware-{release}-compiler-source.tar"
    compiled = compiler(site / "compiler", archive)
    return {
        "page": sum((site / name).stat().st_size for name in PAGE_FILES)
        + (site / "index.html").stat().st_size,
        "pyodide": sum(path.stat().st_size for path in runtime),
        "openhardware.zip": zipped.stat().st_size,
        "cores (inside the zip)": cores_size,
        "models": sum(path.stat().st_size for path in (site / "models").rglob("*")
                      if path.is_file()),
        "notices": notice.stat().st_size,
        "compiler (fetched on Build)": compiled["total"],  # type: ignore[dict-item]
        "its source, not in site": archive.stat().st_size,
    }


def refuse_large_files(site: pathlib.Path) -> None:
    """Cloudflare Pages refuses a deploy with a file over FILE_LIMIT."""
    over = [f"{path.relative_to(site).as_posix()} ({path.stat().st_size:,} bytes)"
            for path in sorted(site.rglob("*"))
            if path.is_file() and path.stat().st_size > FILE_LIMIT]
    if over:
        raise SiteError(f"Cloudflare Pages takes no file over {FILE_LIMIT:,} bytes, and "
                        f"the site has {', '.join(over)}")


def build(site: pathlib.Path = SITE, lock: pathlib.Path = LOCK,
          release_dir: pathlib.Path = RELEASE_DIR) -> dict[str, int]:
    """Build the site into `site` and what goes on its release into
    `release_dir`, replacing both whole, under `lock`.

    Written into sibling folders first and swapped in at the end, so a build
    that fails leaves the last good site, and its source, where they were. The
    swap takes the old site away first and puts the new one in last, so one
    cut short leaves no site rather than a site without its own source.
    """
    take_lock(lock)
    try:
        folders = (site, release_dir)
        staging = [folder.with_name(folder.name + ".partial") for folder in folders]
        for partial in staging:
            if partial.exists():
                shutil.rmtree(partial)
            partial.mkdir(parents=True)
        sizes = _write_site(*staging)
        refuse_large_files(staging[0])
        for folder in folders:
            if folder.exists():
                shutil.rmtree(folder)
        for partial, folder in reversed([*zip(staging, folders)]):
            partial.rename(folder)
        return sizes
    finally:
        lock.unlink()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args(argv)
    try:
        sizes = build()
    except SiteError as exc:
        print(f"build_site: {exc}", file=sys.stderr)
        return 1
    total = sum(path.stat().st_size for path in SITE.rglob("*") if path.is_file())
    print(f"build_site: {SITE}")
    for part, size in sizes.items():
        print(f"  {part:<24} {size:>12,} bytes")
    print(f"  {'total on disk':<24} {total:>12,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
