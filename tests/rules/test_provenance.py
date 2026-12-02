# OpenHardware - PROVENANCE.md names what carries another author's notice (OH-253).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A file here that keeps another author's MIT notice is in PROVENANCE.md.

check_licenses passes such a file, because the notice is all MIT asks; what it
cannot see is whether the record says the file came from somewhere else. So
every tracked file whose header carries a permission notice must be named in
PROVENANCE.md, with every commit that header pins its source to.

Vendored trees and fixtures are left out: they are recorded by directory in
PROVENANCE.md section 4, and their notices are their own files.
"""

from __future__ import annotations

import pathlib
import re
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[2]
NOTICE = "Permission is hereby granted"
COMMIT = re.compile(r"\b[0-9a-f]{40}\b")
RECORDED_BY_DIRECTORY = ("webui/static/vendor/", "tests/fixtures/", "patches/")
COMMENT = ("//", "#", "/*", "*")


def header(text: str) -> str:
    """The leading comment block, up to the first line of code."""
    lines = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith(COMMENT):
            break
        lines.append(stripped)
    return "\n".join(lines)


def files_carrying_a_notice() -> dict[str, list[str]]:
    """Each tracked file whose header keeps a permission notice, and its commits."""
    tracked = subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True,
                             text=True, check=True).stdout.splitlines()
    found = {}
    for name in tracked:
        if name.startswith(RECORDED_BY_DIRECTORY):
            continue
        path = REPO / name
        if not path.is_file():
            continue
        top = header(path.read_text(encoding="utf-8", errors="replace"))
        if NOTICE in top:
            found[name] = COMMIT.findall(top)
    return found


def test_the_scan_finds_the_martypc_port():
    """Negative control: a scan that found nothing would pass the test below."""
    assert "f0ebca4e411e55685b661e9efe1d136a9c727a7c" in (
        files_carrying_a_notice()["core/i8086/muldiv.cc"])


def test_every_file_carrying_another_authors_notice_is_named_in_provenance():
    provenance = (REPO / "PROVENANCE.md").read_text(encoding="utf-8")
    missing = []
    for name, commits in sorted(files_carrying_a_notice().items()):
        if f"`{name}`" not in provenance:
            missing.append(name)
        missing.extend(f"{name} at {commit}" for commit in commits
                       if commit not in provenance)
    assert not missing, f"not recorded in PROVENANCE.md: {missing}"
