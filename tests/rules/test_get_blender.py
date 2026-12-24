# SPDX-License-Identifier: MIT
"""`tools/get_blender.py` gets the pinned Blender, and pages.yml no other.

No network: the archive here is made here.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import sys
import tarfile
import urllib.parse

import pytest
import yaml

from tools import build_site, get_blender


def _archive() -> bytes:
    """An archive laid out as Blender's is: one directory, named for the file."""
    data = io.BytesIO()
    with tarfile.open(fileobj=data, mode="w:xz") as tar:
        entry = tarfile.TarInfo("blender-0-linux-x64/blender")
        entry.mode, entry.size = 0o755, 3
        tar.addfile(entry, io.BytesIO(b"run"))
    return data.getvalue()


def _serve(monkeypatch, tmp_path, pinned: bytes, served: bytes) -> None:
    """Pin `pinned`, and have its address answer with `served`."""
    path = tmp_path / "blender-0-linux-x64.tar.xz"
    path.write_bytes(served)
    monkeypatch.setattr(build_site, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(get_blender, "BLENDER", build_site.Pinned(
        path.as_uri(), hashlib.sha256(pinned).hexdigest(), len(pinned)))
    monkeypatch.setattr(sys, "argv", ["get_blender.py", str(tmp_path / "out")])


def test_it_prints_only_the_directory_blender_is_in(monkeypatch, tmp_path, capsys):
    data = _archive()
    _serve(monkeypatch, tmp_path, data, data)
    assert get_blender.main() == 0
    where = tmp_path / "out" / "blender-0-linux-x64"
    assert capsys.readouterr().out == f"{where}\n"
    assert (where / "blender").read_bytes() == b"run"
    if sys.platform != "win32":  # Windows takes it from the file's extension
        assert (where / "blender").stat().st_mode & 0o100


def test_other_bytes_are_refused_and_not_unpacked(monkeypatch, tmp_path, capsys):
    _serve(monkeypatch, tmp_path, b"the pinned bytes", _archive())
    with pytest.raises(SystemExit, match="pinned at 16 bytes"):
        get_blender.main()
    assert not (tmp_path / "out").exists()
    assert capsys.readouterr().out == ""


def test_a_download_that_fails_for_good_names_its_url_once(monkeypatch, tmp_path):
    _serve(monkeypatch, tmp_path, b"", b"")

    def cut_short(url, timeout):
        raise http.client.IncompleteRead(b"part")

    monkeypatch.setattr(build_site.urllib.request, "urlopen", cut_short)
    monkeypatch.setattr(build_site, "RETRY_WAITS_S", ())
    with pytest.raises(SystemExit, match="IncompleteRead") as stopped:
        get_blender.main()
    assert str(stopped.value).count(get_blender.BLENDER.url) == 1


def test_a_failure_of_the_disk_names_this_program(monkeypatch, tmp_path):
    data = _archive()
    _serve(monkeypatch, tmp_path, data, data)
    (tmp_path / "out").write_bytes(b"a file where the directory goes")
    with pytest.raises(SystemExit, match="^get_blender: .*out"):
        get_blender.main()


def test_blender_is_not_asked_for_where_some_runners_are_refused():
    """download.blender.org answers GitHub's runners in AWS us-east-1 with 403."""
    assert urllib.parse.urlsplit(get_blender.BLENDER.url).hostname != "download.blender.org"


def test_pages_gets_the_pinned_blender_and_no_other():
    workflow = yaml.safe_load((build_site.REPO / ".github" / "workflows"
                               / "pages.yml").read_text(encoding="utf-8"))
    [run] = [step["run"] for job in workflow["jobs"].values()
             for step in job["steps"] if "blender" in step.get("run", "").lower()]
    assert run.strip() == 'python tools/get_blender.py "$RUNNER_TEMP" >> "$GITHUB_PATH"'
