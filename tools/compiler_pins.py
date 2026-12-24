#!/usr/bin/env python3
# OpenHardware - every download the compiler is built from, before any of it is.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Get every pin of `tools/build_compiler.py` into its cache.

    python tools/compiler_pins.py          # third_party/compiler-cache/

`tools/build_site.py` calls `fetch_all` before it does anything else, so a
download that stopped answering stops the build before the toolchains compile
and not after, most of an hour in (OH-378).

One pin is kept only on PlatformIO's registry, which answers a plain download
with 403 and "Please use PlatformIO Core to install packages". So PlatformIO
Core gets it, in an environment made for that and deleted after. What it
downloaded is checked by `build_compiler.fetch_pinned` like every other pin.
"""

from __future__ import annotations

import http.client
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import build_compiler  # noqa: E402
from tools.build_compiler import CompilerError, Pinned  # noqa: E402

PLATFORMIO = "platformio==6.2.0"
#: Followed by owner/tool/name/version/file.
REGISTRY = "https://dl.registry.platformio.org/download/"


def _run(*argv: object, **options: object) -> None:
    done = subprocess.run([*map(str, argv)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          text=True, check=False, **options)  # type: ignore[call-overload]
    if done.returncode != 0:
        raise CompilerError(f"{' '.join(map(str, argv))} failed "
                            f"(exit {done.returncode}):\n{done.stdout}")


def from_platformio(pin: Pinned) -> None:
    """`pin`, a package on PlatformIO's registry, into the cache."""
    owner, _, name, version, _ = pin.url.removeprefix(REGISTRY).split("/")
    package = f"{owner}/{name}@{version}"
    print(f"fetching {package} with {PLATFORMIO}", file=sys.stderr)
    with tempfile.TemporaryDirectory(prefix="openhardware-platformio-") as scratch:
        env, core = pathlib.Path(scratch, "env"), pathlib.Path(scratch, "core")
        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        _run(sys.executable, "-m", "venv", env)
        _run(python, "-m", "pip", "install", PLATFORMIO)
        # The caller's own PlatformIO settings could put the download elsewhere.
        settings = {key: value for key, value in os.environ.items()
                    if not key.startswith("PLATFORMIO_")}
        _run(python, "-m", "platformio", "pkg", "install", "--global", "--tool", package,
             env=settings | {"PLATFORMIO_CORE_DIR": str(core),
                             "PLATFORMIO_SETTING_ENABLE_TELEMETRY": "no"})
        # PlatformIO names a download by a hash of its own.
        found = [path for path in (core / ".cache" / "downloads").glob("*")
                 if path.is_file() and build_compiler.sha256_of(path) == pin.sha256]
        if not found:
            raise CompilerError(f"PlatformIO installed {package}, and nothing it downloaded "
                                f"has the pinned sha256 {pin.sha256}")
        build_compiler.CACHE.mkdir(parents=True, exist_ok=True)
        path = build_compiler.CACHE / pin.name
        partial = path.with_name(path.name + ".partial")
        shutil.copyfile(found[0], partial)
        partial.replace(path)


def fetch(pin: Pinned) -> pathlib.Path:
    """`pin`, in the cache and checked; downloaded first when absent."""
    try:
        if pin.url.startswith(REGISTRY) and not (build_compiler.CACHE / pin.name).is_file():
            from_platformio(pin)
        return build_compiler.fetch_pinned(pin)
    except (OSError, http.client.HTTPException) as exc:
        raise CompilerError(f"{pin.url}: {exc}") from exc


def fetch_all() -> None:
    """Every pin of `build_compiler`: BUNDLE_PINS, and each toolchain's sources.
    Under its lock, as its own downloads are: two at once would write one file."""
    with build_compiler._locked():
        for pin in (*build_compiler.BUNDLE_PINS,
                    *(pin for toolchain in build_compiler.TOOLCHAINS
                      for pin in toolchain.sources)):
            fetch(pin)


if __name__ == "__main__":
    try:
        fetch_all()
    except CompilerError as exc:
        raise SystemExit(f"compiler_pins: {exc}") from exc
    print(f"every pin is in {build_compiler.CACHE}")
