# OpenHardware - tools/build_site.py, the parts that need no compiler.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""What `tools/build_site.py` writes, checked without building a site.

Building one takes Emscripten and a download; `test_site_pyodide.py` checks
what a build produced. These check the decisions inside it: where the
transport goes in the page, which sources each core is compiled from, what
the bundle carries, and that two builds cannot run into one folder.

One reads a build too, where there is one:
`test_the_site_carries_every_model_it_may`.
"""

from __future__ import annotations

import base64
import hashlib
import html.parser
import http.server
import io
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tarfile
import threading
import tomllib
import types
import zipfile

import pytest

from tools import build_compiler, build_core, build_site, import_3d_model, site_licences

EMULATOR_HTML = (build_site.STATIC / "emulator.html").read_text(encoding="utf-8")


def test_the_transport_the_compiler_and_the_hand_off_are_loaded_just_before_emulator_js():
    built = build_site.page(EMULATOR_HTML)
    assert (f"{build_site.TRANSPORT_SCRIPT}\n{build_site.COMPILE_SCRIPT}\n"
            f"{build_site.HANDOFF_SCRIPT}\n{build_site.EMULATOR_SCRIPT_HERE}" in built)
    assert built.count(build_site.TRANSPORT_SCRIPT) == 1


def test_the_built_page_loads_nothing_from_the_servers_root():
    """A static host may serve the site from a folder whose root is another site."""
    built = build_site.page(EMULATOR_HTML)
    assert re.findall(r'(?:src|href)="/[^/"][^"]*"|from "/[^"]*"', built) == []


def test_every_module_a_page_script_imports_from_the_root_is_in_the_import_map():
    """board3d-panel.js imports "/board3d.js" and is not adapted: only the
    import map moves it into the folder. A new import like it needs a row."""
    scripts = "".join((build_site.STATIC / name).read_text(encoding="utf-8")
                      for name in build_site.PAGE_FILES if name.endswith(".js"))
    named = set(re.findall(r'import\(\s*"(/[^"]+)"\s*\)|from\s+"(/[^"]+)"', scripts))
    specifiers = {first or second for first, second in named}
    built = build_site.page(EMULATOR_HTML)
    mapped = json.loads(re.search(r'<script type="importmap">(.*?)</script>',
                                  built, re.S).group(1))["imports"]
    assert specifiers
    assert {name: mapped.get(name) for name in specifiers} == {
        name: f".{name}" for name in specifiers}


def test_the_page_is_otherwise_emulator_html_unchanged():
    built = build_site.page(EMULATOR_HTML)
    for anchor, replacement in reversed(build_site.ADAPTATIONS):
        built = built.replace(replacement, anchor, 1)
    assert built == EMULATOR_HTML


def test_the_build_button_is_disabled_by_the_page_itself():
    """Not by a script: emulator.js greys it only after /api/board/pins
    answers, which it refuses at first load with no board loaded."""
    built = build_site.page(EMULATOR_HTML)
    button = re.search(r'<button id="sketch-build"[^>]*>', built).group(0)
    assert " disabled " in button


def test_the_notice_comes_before_the_bench_and_names_the_server():
    built = build_site.page(EMULATOR_HTML)
    assert (built.index(build_site.BAR_END) < built.index(build_site.NOTICE)
            < built.index("\n<main>"))
    assert "python webui/emulator_server.py" in build_site.NOTICE


def test_what_the_runtime_is_doing_is_not_behind_the_notices_summary():
    """A runtime that did not start says so in `#inpage-status`; inside the
    closed "About this copy" nobody would see it."""
    status, about = build_site.NOTICE.split("<details>")
    assert 'id="inpage-status"' in status
    assert 'id="inpage-release"' in about


def test_the_notice_has_the_element_the_transport_reports_progress_into():
    transport = (build_site.STATIC / "inpage" / "transport.js").read_text(
        encoding="utf-8")
    written = re.search(r'getElementById\("([^"]+)"\)', transport).group(1)
    assert f'id="{written}"' in build_site.page(EMULATOR_HTML)


def test_every_file_the_adaptations_load_is_shipped():
    """A relative href, src, import or import-map target page() writes is a
    file the site must carry."""
    written = "".join(new for _, new in build_site.ADAPTATIONS)
    added = (re.findall(r'(?:href|src)="([^"/][^"]*)"', written)
             + re.findall(r'"\./([^"]+)"', written))
    assert {"inpage/inpage.css", "inpage/transport.js", "inpage/compile.js",
            "inpage/handoff.js", "board3d.js", "vendor/three.module.js", "clock.js", "NOTICE.txt",
            "compiler/NOTICE.txt"} <= set(added)
    # The two NOTICE.txt files are the ones the build writes rather than copies.
    assert sorted(set(added) - {*build_site.PAGE_FILES, "NOTICE.txt",
                                "compiler/NOTICE.txt"}) == []


def test_a_page_missing_any_anchor_is_refused_by_name():
    for anchor, _ in build_site.ADAPTATIONS:
        html = EMULATOR_HTML.replace(anchor, "")
        with pytest.raises(build_site.SiteError, match=re.escape(f"{anchor!r} 0 times")):
            build_site.page(html)


def test_a_page_without_emulator_js_is_refused_by_name():
    html = EMULATOR_HTML.replace(build_site.EMULATOR_SCRIPT, "")
    with pytest.raises(build_site.SiteError, match="emulator.js.*0 times"):
        build_site.page(html)


def test_a_page_loading_emulator_js_twice_is_refused():
    html = EMULATOR_HTML + build_site.EMULATOR_SCRIPT
    with pytest.raises(build_site.SiteError, match="2 times"):
        build_site.page(html)


def test_each_core_is_compiled_from_every_cc_file_beside_its_cmakelists():
    """The browser's core is the native one, file for file: every `.cc` in
    the core's directory is named by its CMakeLists.txt, and nothing else."""
    for core in build_core.cores():
        named = {path.name for path in build_site.core_sources(core)}
        present = {path.name for path in (build_core.CORE_DIR / core).glob("*.cc")}
        assert named == present, core


def test_a_cmakelists_naming_a_missing_source_is_refused(tmp_path, monkeypatch):
    (tmp_path / "toy").mkdir()
    (tmp_path / "toy" / "CMakeLists.txt").write_text(
        "add_library(toy SHARED\n  here.cc\n  gone.cc\n)\n", encoding="utf-8")
    (tmp_path / "toy" / "here.cc").write_text("", encoding="utf-8")
    monkeypatch.setattr(build_core, "CORE_DIR", tmp_path)
    with pytest.raises(build_site.SiteError, match="gone.cc"):
        build_site.core_sources("toy")


def test_every_bundle_pattern_matches_something():
    """A pattern matching nothing is a module that moved and was left behind."""
    for pattern in build_site.BUNDLE:
        assert any(build_site.REPO.glob(pattern)), pattern


def test_the_bundle_carries_no_compiled_python_and_no_page_files():
    names = {path.relative_to(build_site.REPO).as_posix()
             for path in build_site.bundle_files()}
    assert not [name for name in names
                if "__pycache__" in name or name.startswith("webui/static/")]
    assert "webui/inpage.py" in names
    assert "core/arguments.py" in names  # what the bindings share (OH-565)


def test_the_page_s_python_imports_from_the_bundle_alone(tmp_path):
    """`test_site_pyodide.py` boots it, and skips where no site is built."""
    core = tmp_path / "libtoy.so"
    core.write_bytes(b"wasm")
    alone = tmp_path / "alone"
    with zipfile.ZipFile(build_site.bundle([core], tmp_path)) as archive:
        archive.extractall(alone)
    done = subprocess.run(
        [sys.executable, "-c", "import webui.inpage as page; print(page.__file__)"],
        cwd=alone, env={**os.environ, "PYTHONPATH": ""},
        capture_output=True, text=True, timeout=60, check=False)
    assert done.returncode == 0, done.stderr
    assert pathlib.Path(done.stdout.strip()).is_relative_to(alone)


def test_the_cores_go_where_build_core_looks_for_them(tmp_path):
    core = tmp_path / "libtoy.so"
    core.write_bytes(b"\0asm")
    zipped = build_site.bundle([core], tmp_path)
    with zipfile.ZipFile(zipped) as archive:
        assert archive.read("build/lib/libtoy.so") == b"\0asm"
    assert build_core.LIB_NAME_PATTERNS["Emscripten"].format("toy") == "libtoy.so"


def test_the_bundle_records_no_build_time(tmp_path):
    """So one tree always zips to one sha256: a timestamp is the only thing
    in a zip that would differ between two builds of the same checkout."""
    core = tmp_path / "libtoy.so"
    core.write_bytes(b"wasm")
    with zipfile.ZipFile(build_site.bundle([core], tmp_path)) as archive:
        stamps = {info.date_time for info in archive.infolist()}
    assert stamps == {build_site.ZIP_EPOCH}


def test_a_second_build_is_refused_while_one_holds_the_lock(tmp_path):
    lock = tmp_path / "site.lock"
    lock.write_text("pid 1234 since then\n", encoding="utf-8")
    with pytest.raises(build_site.SiteError, match="pid 1234.*one build at a time"):
        build_site.build(site=tmp_path / "site", lock=lock, release_dir=tmp_path / "release")
    assert not (tmp_path / "site").exists()
    assert not (tmp_path / "site.partial").exists()


def test_the_lock_is_released_when_a_build_fails(tmp_path, monkeypatch):
    def fail(site: pathlib.Path, release_dir: pathlib.Path) -> dict[str, int]:
        raise build_site.SiteError("deliberately")

    monkeypatch.setattr(build_site, "_write_site", fail)
    lock = tmp_path / "site.lock"
    with pytest.raises(build_site.SiteError, match="deliberately"):
        build_site.build(site=tmp_path / "site", lock=lock, release_dir=tmp_path / "release")
    assert not lock.exists()


def _release(tmp_path: pathlib.Path, platform: str) -> pathlib.Path:
    """A stand-in Pyodide release: each runtime file, and a lock naming
    `platform` as the one its main module was linked for."""
    tarball = tmp_path / "pyodide-core.tar.bz2"
    with tarfile.open(tarball, "w:bz2") as archive:
        for name in build_site.PYODIDE_RUNTIME:
            data = (json.dumps({"info": {"platform": platform}}).encode()
                    if name == "pyodide-lock.json" else name.encode())
            info = tarfile.TarInfo(f"pyodide/{name}")
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return tarball


def test_the_runtime_is_shipped_under_names_any_server_types_as_javascript(
        tmp_path, monkeypatch):
    wanted = "emscripten_" + build_site.EMSCRIPTEN_VERSION.replace(".", "_")
    monkeypatch.setattr(build_site, "fetch_pinned",
                        lambda pin: _release(tmp_path, wanted))
    written = build_site.pyodide_runtime(tmp_path / "pyodide")
    assert sorted(path.name for path in written) == sorted(
        ["pyodide.mjs.js", "pyodide.asm.mjs.js", "pyodide.asm.wasm",
         "python_stdlib.zip", "pyodide-lock.json"])
    assert (tmp_path / "pyodide" / "pyodide.mjs.js").read_bytes() == b"pyodide.mjs"


def test_a_pyodide_built_by_another_emscripten_is_refused(tmp_path, monkeypatch):
    """Its main module would not link the cores this builds."""
    monkeypatch.setattr(build_site, "fetch_pinned",
                        lambda pin: _release(tmp_path, "emscripten_4_0_9"))
    with pytest.raises(build_site.SiteError, match="emscripten_4_0_9"):
        build_site.pyodide_runtime(tmp_path / "pyodide")


def test_two_pinned_files_with_one_name_are_cached_apart(tmp_path, monkeypatch):
    """Four of the site's licence texts are each called LICENSE."""
    monkeypatch.setattr(build_site, "CACHE", tmp_path)
    first, second = b"MIT License, one\n", b"MIT License, two\n"
    pins = [build_site.Pinned(f"https://example.com/{who}/LICENSE",
                              hashlib.sha256(text).hexdigest(), len(text))
            for who, text in (("a", first), ("b", second))]
    for pin, text in zip(pins, (first, second)):
        (tmp_path / f"{pin.sha256[:12]}-LICENSE").write_bytes(text)
    assert [build_site.fetch_pinned(pin).read_bytes() for pin in pins] == [first, second]


@pytest.fixture
def pin_that_fails(monkeypatch, tmp_path):
    """A function giving a pin at a loopback server that goes wrong as its path
    says, once or always, and the list of paths that server was asked for."""
    body, asked, done = b"the pinned bytes", [], threading.Event()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            how, often = self.path.strip("/").split("-")
            if often == "once" and asked.count(self.path) > 1:
                how = "good"
            if how == "silent":
                done.wait(30)
                return
            self.send_response(int(how) if how.isdigit() else 200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write({"cut": body[:5], "wrong": body[::-1]}.get(how, body))

        def log_message(self, *args):
            pass

    monkeypatch.setattr(build_site, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(build_site, "TIMEOUT_S", 0.5)
    monkeypatch.setattr(build_site, "RETRY_WAITS_S", (0.0, 0.0))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield (lambda path: build_site.Pinned(f"http://127.0.0.1:{server.server_port}/{path}",
                                          hashlib.sha256(body).hexdigest(), len(body))), asked
    done.set()
    server.shutdown()
    server.server_close()


def test_a_download_that_fails_for_a_moment_is_asked_for_again(pin_that_fails):
    pin, asked = pin_that_fails
    for path in ("503-once", "cut-once", "silent-once"):
        assert build_site.fetch_pinned(pin(path)).read_bytes() == b"the pinned bytes"
        assert asked.count(f"/{path}") == 2, path


def test_a_download_that_goes_on_failing_is_given_up_and_named(pin_that_fails):
    pin, asked = pin_that_fails
    for path in ("503-always", "cut-always", "silent-always"):
        with pytest.raises(build_site.SiteError, match=re.escape(pin(path).url)):
            build_site.fetch_pinned(pin(path))
        assert asked.count(f"/{path}") == 3, path


def test_an_answer_that_is_no_accident_is_asked_for_once(pin_that_fails):
    """Bytes that are not the pin's, or a refusal, are what the server means to say."""
    pin, asked = pin_that_fails
    for path in ("wrong-once", "404-once", "403-once"):
        with pytest.raises(build_site.SiteError, match=re.escape(pin(path).url)):
            build_site.fetch_pinned(pin(path))
        assert asked.count(f"/{path}") == 1, path


#: A machine's models/ as the composer leaves it: a board that ships, one
#: that is withheld, and a KiCad part.
UNO = {"file": "/models/Arduino-Uno.glb", "source": "Arduino's own EAGLE board file"}
RP2040 = {"file": "/models/RP2040.glb", "source": "https://files.seeedstudio.com/"}
KB2040 = {"file": "/models/Adafruit-KB2040.glb", "source": "Adafruit's own board file"}
LED = {"file": "/models/parts/LED_D3_0mm.glb",
       "source": f"{import_3d_model.KICAD_3D}/LED_THT.3dshapes/LED_D3.0mm.step"}


def _models(root: pathlib.Path, boards: dict[str, dict]) -> pathlib.Path:
    (root / "parts").mkdir(parents=True)
    for entry in [*boards.values(), LED]:
        (root / entry["file"].removeprefix("/models/")).write_bytes(b"glTF")
    (root / "index.json").write_text(json.dumps({
        "units": "mm", "boards": boards,
        "parts": {"source": "KiCad", "libraries": {"LED_THT": [LED]}}}), encoding="utf-8")
    return root


def test_with_no_models_built_the_site_still_answers_for_the_index(tmp_path):
    build_site.models(tmp_path / "out", source=tmp_path / "none")
    assert json.loads((tmp_path / "out" / "index.json").read_text()) == build_site.NO_MODELS
    assert (tmp_path / "out" / "NOTICE.txt").is_file()
    assert list((tmp_path / "out").rglob("*.glb")) == []


def test_a_withheld_model_is_neither_copied_nor_indexed(tmp_path):
    source = _models(tmp_path / "models", {"Arduino Uno": UNO, "XIAO-RP2040-DIP": RP2040})
    build_site.models(tmp_path / "out", source=source)
    copied = sorted(path.relative_to(tmp_path / "out").as_posix()
                    for path in (tmp_path / "out").rglob("*.glb"))
    assert copied == ["Arduino-Uno.glb", "parts/LED_D3_0mm.glb"]
    index = json.loads((tmp_path / "out" / "index.json").read_text())
    assert list(index["boards"]) == ["Arduino Uno"]


def test_a_model_drawing_an_mit_work_ships_with_its_text_whole(tmp_path, monkeypatch):
    source = _models(tmp_path / "models", {"Adafruit KB2040": KB2040})
    mit = "MIT License\n\nCopyright (c) 2016 Adafruit Industries\n"
    fetched = tmp_path / "fetched"
    fetched.write_text(mit, encoding="utf-8")
    monkeypatch.setattr(build_site, "fetch_pinned", lambda pin: fetched)
    build_site.models(tmp_path / "out", source=source)
    assert mit in (tmp_path / "out" / "NOTICE.txt").read_text(encoding="utf-8")


def _placeholder_models(tmp_path: pathlib.Path, monkeypatch) -> pathlib.Path:
    """The site's models/ as the build makes it from a machine that has every
    model, each an empty .glb: `write_index()` reads a board's header."""
    source = tmp_path / "models"
    (source / "parts").mkdir(parents=True)
    document = b'{"asset":{}}'
    glb = struct.pack("<4sIIII", b"glTF", 2, 20 + len(document),
                      len(document), 0x4E4F534A) + document
    for name in [*site_licences.BOARD_MODELS,
                 *(f"parts/{part.slug}.glb" for part in import_3d_model.PARTS)]:
        (source / name).write_bytes(glb)
    monkeypatch.setattr(import_3d_model, "OUT", source)
    import_3d_model.write_index()
    monkeypatch.setattr(build_site, "_text", lambda pin: "a licence\n")
    build_site.models(tmp_path / "site", source=source)
    return tmp_path / "site"


def _built_models(*_) -> pathlib.Path:
    """build/site's own, or a skip, which Pages turns into a failure."""
    if not (build_site.SITE / "index.html").is_file():
        pytest.skip(f"no build at {build_site.SITE}: python tools/build_site.py")
    models = build_site.SITE / "models"
    index = json.loads((models / "index.json").read_text(encoding="utf-8"))
    if not index["boards"] and not index["parts"]["libraries"]:
        pytest.skip("this build carries no models: python tools/site_models.py")
    return models


def test_the_site_carries_every_model_it_may(tmp_path, monkeypatch, subtests):
    """Some and not all is a failure: it is a build that lost one (OH-245).

    On placeholders too, because a build is first made in Pages: there, a
    mistake in this check was found after the push that made it (OH-505).
    Subtests and not parameters: `tools/inventory.py` counts `def test_*`."""
    allowed = {name for name, row in site_licences.BOARD_MODELS.items()
               if isinstance(row, site_licences.Ships)}
    for name, source in (("placeholders", _placeholder_models), ("built", _built_models)):
        with subtests.test(name):
            models = source(tmp_path, monkeypatch)
            assert {path.name for path in models.glob("*.glb")} == allowed
            # By file and not by count: two boards may draw one model (OH-425).
            index = json.loads((models / "index.json").read_text(encoding="utf-8"))
            assert {pathlib.PurePosixPath(row["file"]).name
                    for row in index["boards"].values()} == allowed
            assert ({path.stem for path in (models / "parts").glob("*.glb")}
                    == {part.slug for part in import_3d_model.PARTS})


def test_the_runtime_notice_carries_emscriptens_texts_from_its_own_tree(
        tmp_path, monkeypatch):
    tree = tmp_path / "emscripten"
    for title, relative in build_site.site_licences.EMSCRIPTEN_TEXTS.items():
        (tree / relative).parent.mkdir(parents=True, exist_ok=True)
        (tree / relative).write_text(f"the text of {title}\n", encoding="utf-8")
    fetched = tmp_path / "fetched"
    fetched.write_text("a fetched licence\n", encoding="utf-8")
    monkeypatch.setattr(build_site, "emscripten", lambda: tree)
    monkeypatch.setattr(build_site, "fetch_pinned", lambda pin: fetched)
    notice = build_site.runtime_notice(tmp_path).read_text(encoding="utf-8")
    missing = [title for title in build_site.site_licences.EMSCRIPTEN_TEXTS
               if f"the text of {title}" not in notice]
    assert missing == []


def test_a_runtime_licence_missing_from_emscriptens_tree_is_refused_by_name(
        tmp_path, monkeypatch):
    fetched = tmp_path / "fetched"
    fetched.write_text("a fetched licence\n", encoding="utf-8")
    monkeypatch.setattr(build_site, "emscripten", lambda: tmp_path / "empty")
    monkeypatch.setattr(build_site, "fetch_pinned", lambda pin: fetched)
    with pytest.raises(build_site.SiteError, match="Emscripten"):
        build_site.runtime_notice(tmp_path)


# --- the release the page says it is (OH-243) ---------------------------------


def test_the_page_says_the_version_pyproject_toml_states():
    stated = tomllib.loads((build_site.REPO / "pyproject.toml").read_text(
        encoding="utf-8"))["project"]["version"]
    built = build_site.stamp(build_site.page(EMULATOR_HTML), build_site.version(),
                             "0123456789ab")
    assert f"This is OpenHardware {stated}, built from 0123456789ab." in built


def test_a_pyproject_stating_no_version_is_refused_by_name(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text('[tool.pytest.ini_options]\naddopts = ""\n', encoding="utf-8")
    with pytest.raises(build_site.SiteError, match="states no \\[project\\] version"):
        build_site.version(pyproject)


def test_a_version_that_is_not_a_string_is_refused_with_what_it_is(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[project]\nversion = 1\n", encoding="utf-8")
    with pytest.raises(build_site.SiteError, match="it has 1"):
        build_site.version(pyproject)


def test_a_pyproject_that_is_not_toml_is_refused_by_name(tmp_path):
    pyproject = tmp_path / "pyproject.toml"
    pyproject.write_text("[project\n", encoding="utf-8")
    with pytest.raises(build_site.SiteError, match="pyproject.toml could not be read"):
        build_site.version(pyproject)


def test_a_page_without_the_release_slot_is_refused():
    with pytest.raises(build_site.SiteError, match="inpage-release"):
        build_site.stamp(EMULATOR_HTML, "0.1.0", "0123456789ab")


@pytest.fixture
def repo(tmp_path) -> pathlib.Path:
    """A repository with one commit of one file, `page.html`."""
    def git(*args: str) -> None:
        subprocess.run(["git", "-C", str(tmp_path), *args], check=True,
                       capture_output=True)
    git("init", "-q")
    (tmp_path / "page.html").write_text("<p>one</p>\n", encoding="utf-8")
    git("add", "page.html")
    git("-c", "user.name=t", "-c", "user.email=t@example.invalid",
        "commit", "-q", "-m", "one")
    return tmp_path


def test_a_clean_tree_is_named_by_its_commit_alone(repo):
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert build_site.commit(repo) == head[:12]


def test_a_tree_whose_tracked_file_was_edited_says_so(repo):
    (repo / "page.html").write_text("<p>two</p>\n", encoding="utf-8")
    assert build_site.commit(repo).endswith(" with local changes")


def test_an_untracked_file_the_build_does_not_ship_is_not_a_local_change(repo):
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    (repo / "another-sessions-work.md").write_text("draft\n", encoding="utf-8")
    assert build_site.commit(repo, [repo / "page.html"]) == head[:12]


def test_an_untracked_file_the_build_ships_is_a_local_change(repo):
    """BUNDLE is globs, so a new file beside the tracked ones ships too."""
    (repo / "new-board.json").write_text("{}\n", encoding="utf-8")
    assert build_site.commit(repo, [repo / "page.html", repo / "new-board.json"]
                             ).endswith(" with local changes")


def test_a_folder_that_is_no_repository_is_refused_by_name(tmp_path, monkeypatch):
    # So a repository somewhere above the temporary folder is not found instead.
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    with pytest.raises(build_site.SiteError, match="built from a clone"):
        build_site.commit(tmp_path)


# --- what Cloudflare Pages takes, and where the source goes (OH-376) ----------


@pytest.fixture
def toy_compiler(tmp_path, monkeypatch) -> pathlib.Path:
    """A stand-in for build/compiler/, with the real NOTICE.txt. One folder
    called `source` is not the compiler's source and has to ship."""
    folder = tmp_path / "built"
    for name, text in {"manifest.json": "{}", "NOTICE.txt": build_compiler.NOTICE,
                       "licenses/GPL.txt": "GPL", "avr/fs/source/kept.h": "kept",
                       "source/gcc.tar.xz": "gcc", "source/openhardware/Dockerfile": "FROM"
                       }.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(build_compiler, "COMPILER", folder)
    monkeypatch.setattr(build_compiler, "build", lambda: {"total": 1})
    return folder


def test_the_compilers_source_goes_to_the_release_and_not_the_site(toy_compiler, tmp_path):
    archive = tmp_path / "source.tar"
    build_site.compiler(tmp_path / "site", archive)
    shipped = {path.relative_to(tmp_path / "site").as_posix()
               for path in (tmp_path / "site").rglob("*") if path.is_file()}
    assert shipped == {"manifest.json", "NOTICE.txt", "licenses/GPL.txt", "avr/fs/source/kept.h"}
    with tarfile.open(archive) as tar:
        held = {member.name: tar.extractfile(member).read() for member in tar.getmembers()}
    assert held == {"source/gcc.tar.xz": b"gcc", "source/openhardware/Dockerfile": b"FROM"}


def test_the_sites_notice_gives_the_archives_address_and_its_sha256(toy_compiler, tmp_path):
    archive = tmp_path / "source.tar"
    build_site.compiler(tmp_path / "site", archive)
    notice = (tmp_path / "site" / "NOTICE.txt").read_text(encoding="utf-8")
    assert (f"https://github.com/Alexyodude/OpenHardware/releases/download/"
            f"v{build_site.version()}/source.tar\n") in notice
    assert f"sha256 {hashlib.sha256(archive.read_bytes()).hexdigest()}\n" in notice
    assert "beside this file" not in notice
    # The rest of it is the compiler's own.
    assert notice.endswith(build_compiler.NOTICE.split(build_site.SOURCE_BESIDE)[1])


def test_a_compiler_notice_with_another_opening_is_refused(toy_compiler, tmp_path):
    """Also when the words the site replaces are still in it, further down."""
    for text in ("source/ is elsewhere\n", "source/ is elsewhere\n" + build_compiler.NOTICE,
                 build_compiler.NOTICE + build_site.SOURCE_BESIDE):
        (toy_compiler / "NOTICE.txt").write_text(text, encoding="utf-8")
        with pytest.raises(build_site.SiteError, match="SOURCE_BESIDE"):
            build_site.compiler(tmp_path / "site", tmp_path / "source.tar")


def test_a_compiler_built_without_its_source_is_refused(toy_compiler, tmp_path):
    shutil.rmtree(toy_compiler / "source")
    with pytest.raises(build_site.SiteError, match="may not be published without it"):
        build_site.compiler(tmp_path / "site", tmp_path / "source.tar")


def test_the_source_archive_is_the_same_bytes_for_the_same_files(tmp_path):
    """Made in another order, at another time, with other modes."""
    files = {"b": b"2", "a/c": b"1", "a.txt": b"3"}
    digests = set()
    for turn, names in enumerate((sorted(files), sorted(files, reverse=True))):
        folder = tmp_path / str(turn)
        for name in names:
            path = folder / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(files[name])
            path.chmod(0o600 + turn * 0o155)
            os.utime(path, (1000 * turn, 1000 * turn))
        build_site.source_archive(folder, tmp_path / "out.tar")
        digests.add(hashlib.sha256((tmp_path / "out.tar").read_bytes()).hexdigest())
    assert len(digests) == 1


def _build_with_a_file_of(size: int, tmp_path: pathlib.Path, monkeypatch) -> None:
    def write(site: pathlib.Path, release_dir: pathlib.Path) -> dict[str, int]:
        (site / "compiler").mkdir()
        with (site / "compiler" / "big.wasm").open("wb") as handle:
            handle.truncate(size)
        (release_dir / "new.tar").write_bytes(b"")
        return {}

    monkeypatch.setattr(build_site, "_write_site", write)
    build_site.build(site=tmp_path / "site", lock=tmp_path / "site.lock",
                     release_dir=tmp_path / "release")


def test_a_file_at_cloudflares_limit_is_built(tmp_path, monkeypatch):
    _build_with_a_file_of(26_214_400, tmp_path, monkeypatch)
    assert (tmp_path / "site" / "compiler" / "big.wasm").is_file()
    assert (tmp_path / "release" / "new.tar").is_file()


def test_a_file_over_cloudflares_limit_is_refused_and_the_last_site_and_source_stay(
        tmp_path, monkeypatch):
    for name in ("site", "release"):
        (tmp_path / name).mkdir()
        (tmp_path / name / "last").write_text("good", encoding="utf-8")
    with pytest.raises(build_site.SiteError, match=r"compiler/big\.wasm \(26,214,401 bytes\)"):
        _build_with_a_file_of(26_214_401, tmp_path, monkeypatch)
    for name in ("site", "release"):
        assert [path.name for path in (tmp_path / name).iterdir()] == ["last"]


def test_a_swap_cut_short_leaves_no_site_without_its_source(tmp_path, monkeypatch):
    """Cut at each of its two renames in turn."""
    for name in ("site", "release"):
        (tmp_path / name).mkdir()
    rename = pathlib.Path.rename
    for lasts in (0, 1):
        done: list[pathlib.Path] = []

        def cut(self, target, done=done, lasts=lasts):
            if len(done) == lasts:
                raise KeyboardInterrupt
            done.append(target)
            return rename(self, target)

        with monkeypatch.context() as patch:
            patch.setattr(pathlib.Path, "rename", cut)
            with pytest.raises(KeyboardInterrupt):
                _build_with_a_file_of(1, tmp_path, monkeypatch)
        assert not (tmp_path / "site").exists()


def test_the_site_has_a_404_page_and_its_headers_at_its_root(tmp_path, monkeypatch):
    """The real writer, without the parts that need a compiler or a download."""
    monkeypatch.setattr(build_site.compiler_pins, "fetch_all", lambda: None)
    for part in ("pyodide_runtime", "wasm_cores"):
        monkeypatch.setattr(build_site, part, lambda _: [])
    monkeypatch.setattr(build_site, "bundle", lambda _, site: site / "index.html")
    monkeypatch.setattr(build_site, "runtime_notice", lambda site: site / "index.html")
    monkeypatch.setattr(build_site, "models",
                        lambda _: types.SimpleNamespace(shipped={}, withheld={}))
    monkeypatch.setattr(build_site, "compiler", lambda _, archive:
                        {"total": archive.write_bytes(b"")})
    monkeypatch.setattr(build_site, "commit", lambda *_: "0" * 12)
    build_site.build(site=tmp_path / "site", lock=tmp_path / "site.lock",
                     release_dir=tmp_path / "release")
    lost = (tmp_path / "site" / "404.html").read_text(encoding="utf-8")
    assert lost == build_site.not_found(EMULATOR_HTML)
    assert '<a class="home" href="https://haas-lab.com/"' in lost
    assert '<link rel="icon" href="data:image/png;base64,' in lost
    assert '<link rel="stylesheet" href="/emulator.css" />' in lost
    assert 'href="/"' in lost and not re.search(r"\{\w+\}", lost)
    index = (tmp_path / "site" / "index.html").read_text(encoding="utf-8")
    assert (tmp_path / "site" / "_headers").read_text(encoding="utf-8") == build_site.headers(index)


class _InlineScripts(html.parser.HTMLParser):
    """The text of each script a page carries itself, as a browser reads it."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.found: list[str] = []
        self.inside = False
        self.feed(page)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.inside = tag == "script" and "src" not in dict(attrs)
        if self.inside:
            self.found.append("")

    def handle_data(self, data: str) -> None:
        if self.inside:
            self.found[-1] += data

    def handle_endtag(self, tag: str) -> None:
        self.inside = False


def _policies(headers: str) -> dict[str, dict[str, list[str]]]:
    """Each rule's one Content-Security-Policy: path -> directive -> sources."""
    policies: dict[str, dict[str, list[str]]] = {}
    for rule in re.split(r"\n(?=/)", headers):
        [policy] = re.findall(r"^  Content-Security-Policy: (.+)$", rule, re.MULTILINE)
        policies[rule.split("\n")[0]] = {
            name: sources for name, *sources in map(str.split, policy.split(";"))}
    return policies


def test_the_policy_runs_the_pages_own_inline_scripts_and_no_other():
    """OH-246. A browser refuses an inline script whose exact text the policy
    does not hash, so an edit to one that left the hash behind would ship a
    page that does not start."""
    index = build_site.stamp(build_site.page(EMULATOR_HTML), "1.2.3", "0" * 12)
    inline = _InlineScripts(index).found
    assert len(inline) == 2
    hashes = [f"'sha256-{base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()}'"
              for text in inline]
    policy = _policies(build_site.headers(index))["/*"]
    assert policy["script-src"] == ["'self'", "'wasm-unsafe-eval'", *hashes]
    assert policy["connect-src"] == policy["worker-src"] == policy["base-uri"] == ["'self'"]
    assert policy["object-src"] == policy["frame-ancestors"] == ["'none'"]


def test_only_the_compilers_worker_may_run_a_blob_and_its_policy_replaces_the_pages():
    """Two policies on one answer are both enforced, so the page's must be
    taken away first, which `!` does only to a rule above it (Cloudflare)."""
    headers = build_site.headers(build_site.page(EMULATOR_HTML))
    policies = _policies(headers)
    assert list(policies) == ["/*", "/compiler/worker.js"]
    assert headers.split("/compiler/worker.js\n")[1].startswith("  ! Content-Security-Policy\n")
    page, compiler = policies.values()
    assert compiler.pop("script-src") == ["'self'", "'wasm-unsafe-eval'", "blob:"]
    page.pop("script-src")
    assert compiler == page


def test_no_line_of_headers_is_longer_than_cloudflare_reads():
    headers = build_site.headers(build_site.page(EMULATOR_HTML))
    assert max(map(len, headers.splitlines())) <= 2000
