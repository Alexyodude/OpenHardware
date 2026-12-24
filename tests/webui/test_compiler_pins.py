# OpenHardware - the compiler's downloads, with no network (OH-378, OH-389).
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Every download of the compiler is got before anything is built, and the one
PlatformIO's registry gives only PlatformIO Core is got by it."""

from __future__ import annotations

import hashlib
import http.client
import io
import pathlib
import subprocess
import types
import urllib.error

import pytest

from tools import build_compiler, build_site, compiler_pins

GIVEN = b"the archive"
#: The real pin's address and name, with a toy file's bytes.
PIN = build_compiler.CMSIS_ATMEL._replace(sha256=hashlib.sha256(GIVEN).hexdigest(),
                                          size=len(GIVEN))


@pytest.fixture
def cache(tmp_path, monkeypatch) -> pathlib.Path:
    """An empty cache, a lock of its own, and nothing to be asked for directly."""
    monkeypatch.setattr(build_compiler, "LOCK", tmp_path / "compiler.lock")
    monkeypatch.setattr(build_compiler, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(build_compiler.urllib.request, "urlopen",
                        lambda url: pytest.fail(f"asked {url} directly"))
    return tmp_path / "cache"


@pytest.fixture
def ran(monkeypatch) -> list[tuple[list[str], dict | None]]:
    """What was run, with a stand-in for PlatformIO that downloads GIVEN and
    one other file."""
    commands: list[tuple[list[str], dict | None]] = []

    def run(argv, env=None, **_):
        commands.append((argv, env))
        if "platformio" in argv:
            downloads = pathlib.Path(env["PLATFORMIO_CORE_DIR"], ".cache", "downloads")
            downloads.mkdir(parents=True)
            (downloads / "0a").write_bytes(b"another file")
            (downloads / "1b").write_bytes(GIVEN)
        return types.SimpleNamespace(returncode=0, stdout="")

    monkeypatch.setattr(subprocess, "run", run)
    return commands


def test_platformio_core_gets_the_registrys_pin_whatever_the_caller_has_set(
        cache, ran, monkeypatch):
    monkeypatch.setenv("PLATFORMIO_CACHE_DIR", "/elsewhere")
    assert build_compiler.fetch_pinned(PIN).read_bytes() == GIVEN
    assert [path.name for path in cache.iterdir()] == [PIN.name]
    argv, env = ran[-1]
    assert argv[-2:] == ["--tool", "platformio/framework-cmsis-atmel@1.2.2"]
    assert "PLATFORMIO_CACHE_DIR" not in env
    assert not pathlib.Path(env["PLATFORMIO_CORE_DIR"]).exists()


def test_a_package_with_other_bytes_is_refused_and_not_cached(cache, ran):
    with pytest.raises(build_compiler.CompilerError, match="framework-cmsis-atmel@1.2.2"):
        build_compiler.fetch_pinned(PIN._replace(sha256="0" * 64))
    assert list(cache.iterdir()) == []


def test_a_command_that_fails_is_named_with_what_it_said(cache, monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *_, **__: types.SimpleNamespace(
        returncode=1, stdout="ensurepip is not available"))
    with pytest.raises(build_compiler.CompilerError, match="venv(?s:.*)ensurepip is not"):
        build_compiler.fetch_pinned(PIN)


def test_every_pin_is_got_and_only_the_registrys_by_platformio(cache, ran, monkeypatch):
    plain = b"plain"
    other = build_compiler.Pinned("gcc.tar.xz", "https://example.org/gcc.tar.xz",
                                  hashlib.sha256(plain).hexdigest(), len(plain))
    asked: list[str] = []
    monkeypatch.setattr(build_compiler, "TOOLCHAINS", (types.SimpleNamespace(sources=(other,)),))
    monkeypatch.setattr(build_compiler, "BUNDLE_PINS", (PIN,))
    monkeypatch.setattr(build_compiler.urllib.request, "urlopen",
                        lambda url: asked.append(url) or io.BytesIO(plain))
    compiler_pins.fetch_all()
    assert asked == [other.url]
    assert {path.name for path in cache.iterdir()} == {other.name, PIN.name}
    # A cached file is not got again, and is still checked.
    del ran[:]
    (cache / PIN.name).write_bytes(b"tampered")
    with pytest.raises(build_compiler.CompilerError, match="sha256"):
        compiler_pins.fetch_all()
    assert (asked, ran) == ([other.url], [])


def test_a_download_that_does_not_answer_or_is_cut_off_is_named(cache, monkeypatch):
    for error, said in ((urllib.error.HTTPError("", 403, "Forbidden", None, None), "403"),
                        (http.client.IncompleteRead(b"half"), "IncompleteRead")):
        def fail(url, error=error):
            raise error

        monkeypatch.setattr(build_compiler.urllib.request, "urlopen", fail)
        with pytest.raises(build_compiler.CompilerError, match=f"gcc-7.3.0.tar.xz: .*{said}"):
            build_compiler.fetch_pinned(build_compiler.AVR_SOURCES[0])


def test_a_short_or_wrong_download_is_refused_and_got_again_on_the_next_run(cache, monkeypatch):
    pin = PIN._replace(url="https://example.org/gcc.tar.xz")
    answers = [GIVEN[:-1], b"x" * len(GIVEN), GIVEN]
    monkeypatch.setattr(build_compiler.urllib.request, "urlopen",
                        lambda url: io.BytesIO(answers.pop(0)))
    for size in (len(GIVEN) - 1, len(GIVEN)):
        with pytest.raises(build_compiler.CompilerError, match=f"got {size} bytes"):
            build_compiler.fetch_pinned(pin)
        assert not (cache / pin.name).exists()
    assert build_compiler.fetch_pinned(pin).read_bytes() == GIVEN


def test_the_compiler_build_gets_every_pin_before_it_compiles(cache, monkeypatch):
    class Compiled(Exception):
        pass

    got: list[build_compiler.Pinned] = []

    def compiles(toolchain):
        raise Compiled

    monkeypatch.setattr(build_compiler, "fetch_pinned", got.append)
    monkeypatch.setattr(build_compiler, "wasm_tools", compiles)
    with pytest.raises(Compiled):
        build_compiler.build()
    assert set(got) == {*build_compiler.BUNDLE_PINS, *build_compiler.AVR_SOURCES,
                        *build_compiler.ARM_SOURCES, *build_compiler.RISCV_SOURCES}


def test_nothing_is_got_while_a_compiler_build_runs(cache, monkeypatch):
    got: list[build_compiler.Pinned] = []
    monkeypatch.setattr(build_compiler, "fetch_pinned", got.append)
    build_compiler.LOCK.touch()
    with pytest.raises(build_compiler.CompilerError, match="another bundle build"):
        compiler_pins.fetch_all()
    assert got == []


def test_a_dead_download_stops_the_site_before_anything_is_written_or_compiled(
        tmp_path, monkeypatch):
    def refuse():
        raise build_compiler.CompilerError("HTTP Error 403")

    monkeypatch.setattr(compiler_pins, "fetch_all", refuse)
    # The first part to be written, which fails too: with the fetch gone or
    # moved, this ends here and not in a real site build.
    monkeypatch.setattr(build_site, "PAGE_FILES", ("not-there",))
    with pytest.raises(build_site.SiteError, match="403"):
        build_site._write_site(tmp_path, tmp_path)
    assert list(tmp_path.iterdir()) == []
