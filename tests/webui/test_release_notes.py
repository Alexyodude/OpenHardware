# OpenHardware - the version pyproject.toml states has its release notes (OH-400)
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""A tag's release job reads `docs/releases/<version>.md` an hour into the run,
after the site is built. This finds a version with no notes, or with another
version's, before the tag."""

from tools import build_site

VERSION = build_site.version()


def test_the_stated_version_has_its_own_notes():
    notes = (build_site.REPO / "docs" / "releases" / f"{VERSION}.md").read_text(encoding="utf-8")
    assert notes.startswith(f"# OpenHardware {VERSION}\n")
    assert f"git checkout v{VERSION}\n" in notes
    assert f"`openhardware-{VERSION}-compiler-source.tar`" in notes
    assert f'"This is OpenHardware {VERSION}, built from"' in " ".join(notes.split())


def test_the_readme_points_at_the_stated_versions_notes():
    readme = (build_site.REPO / "README.md").read_text(encoding="utf-8")
    assert f"`docs/releases/{VERSION}.md`" in readme
