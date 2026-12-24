# OpenHardware - the Blender a release models parts with, pinned.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Get the pinned Blender, unpack it, and print the directory it is in.

    python tools/get_blender.py DEST       # DEST/blender-4.5.18-linux-x64

The site build needs it for the parts nobody publishes (`site_models.MODELLED`).
The pin is a `build_site.Pinned`, so it is fetched and checked as every other
pin is, and `tools/check_pinned_downloads.py` can ask for it (OH-388). The
directory is all that goes to stdout: a workflow step appends it to GITHUB_PATH.
"""

from __future__ import annotations

import argparse
import pathlib
import sys
import tarfile

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools import build_site  # noqa: E402
from tools.build_site import Pinned  # noqa: E402

#: From Berkeley's mirror: download.blender.org answers some of GitHub's runners
#: with a browser challenge, 403 (those in AWS us-east-1, seen 2026-12-24). The
#: sha256 is the one Blender publishes, in blender-4.5.18.sha256.
BLENDER = Pinned(
    "https://mirrors.ocf.berkeley.edu/blender/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz",
    "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad", 377_791_068)


def unpack(dest: pathlib.Path) -> pathlib.Path:
    """The pinned Blender under `dest`, as the directory its archive holds."""
    archive = build_site.fetch_pinned(BLENDER)
    with tarfile.open(archive, "r:xz") as tar:
        tar.extractall(dest, filter="data")
    return dest / BLENDER.url.rsplit("/", 1)[1].removesuffix(".tar.xz")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("dest", type=pathlib.Path)
    try:
        print(unpack(parser.parse_args().dest.resolve()))
    except (OSError, build_site.SiteError) as exc:
        raise SystemExit(f"get_blender: {exc}") from exc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
