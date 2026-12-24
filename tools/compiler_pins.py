#!/usr/bin/env python3
# OpenHardware - every download the compiler is built from, before any of it is.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Get every pin of `tools/build_compiler.py` into its cache, and build nothing.

    python tools/compiler_pins.py          # third_party/compiler-cache/

`tools/build_site.py` calls `fetch_all` before it does anything else, so a
download that stopped answering stops the site before any of it is built.
"""

from __future__ import annotations

import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from tools import build_compiler  # noqa: E402

#: One pin, as tools/check_pinned_downloads.py (OH-379) asks for it.
fetch = build_compiler.fetch_pinned


def fetch_all() -> None:
    with build_compiler._locked():
        build_compiler.fetch_every_pin()


if __name__ == "__main__":
    try:
        fetch_all()
    except build_compiler.CompilerError as exc:
        raise SystemExit(f"compiler_pins: {exc}") from exc
    print(f"every pin is in {build_compiler.CACHE}")
