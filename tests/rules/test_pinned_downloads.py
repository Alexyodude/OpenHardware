# SPDX-License-Identifier: MIT
"""`tools/check_pinned_downloads.py` asks for every pin, and names each that fails.

No network: the servers here are on loopback.
"""

from __future__ import annotations

import ast
import hashlib
import http.server
import pathlib
import socket
import threading

import pytest
import yaml

from tools import (
    board_sources, build_compiler, build_site, check_pinned_downloads,
    get_blender, site_licences, site_models)

BODY = b"the pinned bytes"
SHA256 = hashlib.sha256(BODY).hexdigest()


def _urls_written_in(module) -> set[str]:
    """The URL of each `Pinned(...)` in a module's source, wherever it is kept."""
    found = set()
    for node in ast.walk(ast.parse(pathlib.Path(module.__file__).read_text("utf-8"))):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "Pinned"):
            continue
        if any(isinstance(arg, ast.Starred) for arg in node.args):
            continue  # a pin made from another pin
        values = [*node.args, *(keyword.value for keyword in node.keywords)]
        urls = [value.value for value in values if isinstance(value, ast.Constant)
                and str(value.value).startswith(("https://", "http://"))]
        assert len(urls) == 1, f"{module.__file__}:{node.lineno}: no URL this test can read"
        found.update(urls)
    return found


def test_every_pin_written_in_the_builds_modules_is_asked_for():
    asked = {pin.url for pin in check_pinned_downloads.pins()}
    for module in (build_compiler, build_site, get_blender, site_licences):
        written = _urls_written_in(module)
        assert written, module.__name__
        assert written <= asked, f"{module.__name__}: {sorted(written - asked)}"
    archives = {board_sources.source(name).fetch.url for name in site_models.ARCHIVES}
    assert archives and archives <= asked, sorted(archives - asked)


def test_no_two_pins_share_a_cache_file():
    """The second of them would be found in the cache and never asked for."""
    files = [pin.name if isinstance(pin, build_compiler.Pinned)
             else (pin.sha256, pin.url.rsplit("/", 1)[1])
             for pin in check_pinned_downloads.pins()]
    assert len(set(files)) == len(files)


@pytest.fixture
def served(monkeypatch, tmp_path):
    """A loopback server's address, and the paths it was asked for."""
    asked = []

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            first = asked.count(self.path) == 1
            self.send_response(
                403 if self.path == "/refused" or self.path == "/refused-once" and first
                else 200)
            self.end_headers()
            self.wfile.write(
                b"other bytes" if self.path == "/wrong"
                or self.path.startswith("/wrong-once") and first else BODY)

        def log_message(self, *args):
            pass

    # The build's caches, for main() to leave the files in.
    monkeypatch.setattr(build_compiler, "CACHE", tmp_path / "compiler-cache")
    monkeypatch.setattr(build_site, "CACHE", tmp_path / "site-cache")
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}", asked
    server.shutdown()
    server.server_close()
    socket.setdefaulttimeout(None)


def _run(monkeypatch, capsys, pins):
    monkeypatch.setattr(check_pinned_downloads, "pins", lambda: pins)
    code = check_pinned_downloads.main([])
    return code, capsys.readouterr().out


def _compiler_pin(at: str, name: str) -> build_compiler.Pinned:
    return build_compiler.Pinned(name, f"{at}/{name}", SHA256, len(BODY))


def test_a_refused_pin_and_a_wrong_one_are_both_named_and_the_rest_still_asked(
        served, monkeypatch, capsys):
    at, asked = served
    pins = [_compiler_pin(at, "refused"),
            site_licences.Pinned(f"{at}/wrong", SHA256, len(BODY)),
            _compiler_pin(at, "good"),
            build_site.Pinned(f"{at}/last", SHA256, len(BODY))]
    code, out = _run(monkeypatch, capsys, pins)
    assert code == 1
    assert sorted(asked) == ["/good", "/last", "/refused", "/refused", "/wrong", "/wrong"]
    summary = out.split("2 of 4 pinned downloads failed twice:")[1]
    assert f"{at}/refused\n    CompilerError: " in summary
    assert "HTTP Error 403" in summary
    assert f"{at}/wrong\n    SiteError: " in summary
    assert f"{at}/good" not in summary and f"{at}/last" not in summary


def test_a_pin_that_fails_for_a_moment_is_asked_for_again(served, monkeypatch, capsys):
    """Or one lost lookup among 41 downloads reads as a withdrawn one."""
    at, asked = served
    once = [_compiler_pin(at, "refused-once"), _compiler_pin(at, "wrong-once"),
            build_site.Pinned(f"{at}/wrong-once-site", SHA256, len(BODY))]
    code, out = _run(monkeypatch, capsys, [*once, _compiler_pin(at, "good")])
    assert code == 0
    assert sorted(asked) == sorted(["/good", *2 * [pin.url[len(at):] for pin in once]])
    for pin in once:
        assert f"FAILED {pin.url}: " in out and f"ok     {pin.url}\n" in out


def test_a_file_the_builds_cache_already_holds_is_asked_for_again(
        served, monkeypatch, capsys):
    at, asked = served
    build_compiler.CACHE.mkdir()
    (build_compiler.CACHE / "good").write_bytes(BODY)
    code, _ = _run(monkeypatch, capsys, [_compiler_pin(at, "good")])
    assert code == 0
    assert asked == ["/good"]


def test_the_build_finds_the_files_that_passed_and_only_those(served, monkeypatch, capsys):
    """Without asking for them again, whichever of its fetches it uses."""
    at, asked = served
    good = [_compiler_pin(at, "good"), _compiler_pin(at, "refused-once"),
            build_site.Pinned(f"{at}/archive", SHA256, len(BODY)),
            site_licences.Pinned(f"{at}/licence", SHA256, len(BODY))]
    caches = build_compiler.CACHE, build_site.CACHE
    code, _ = _run(monkeypatch, capsys, [*good, _compiler_pin(at, "wrong")])
    assert code == 1
    assert (build_compiler.CACHE, build_site.CACHE) == caches
    asked.clear()
    for pin in good:
        assert check_pinned_downloads.fetch(pin).read_bytes() == BODY
    assert not asked
    assert not (build_compiler.CACHE / "wrong").exists()
    assert {path.name for path in build_site.CACHE.parent.iterdir()} == {
        "compiler-cache", "site-cache"}, "the empty cache is gone"


def _printed_key(capsys) -> str:
    assert check_pinned_downloads.main(["--key"]) == 0
    [line] = capsys.readouterr().out.splitlines()
    return line


def test_the_key_changes_with_any_pin_and_not_with_their_order(monkeypatch, capsys):
    pins = [build_compiler.Pinned("name", "https://a.test/name", SHA256, 1),
            build_site.Pinned("https://a.test/other", SHA256, 2)]
    monkeypatch.setattr(check_pinned_downloads, "pins", lambda: pins)
    key = _printed_key(capsys)
    assert key.startswith("key=pinned-downloads-")
    pins.reverse()
    assert _printed_key(capsys) == key
    for index, pin in enumerate(list(pins)):
        for field in pin._fields:
            pins[index] = pin._replace(**{field: "changed"})
            assert _printed_key(capsys) != key, field
        pins[index] = pin
    assert _printed_key(capsys) == key


def test_a_pin_with_a_route_of_its_own_goes_by_that_route(served, monkeypatch, capsys):
    """`test_compiler_pins.py` holds the route itself; this, that it is taken."""
    at, asked = served
    routed = []

    def from_platformio(pin, out):
        routed.append(pin)
        out.write_bytes(BODY)

    monkeypatch.setattr(build_compiler, "_from_platformio", from_platformio)
    pin = build_compiler.CMSIS_ATMEL._replace(sha256=SHA256, size=len(BODY))
    code, _ = _run(monkeypatch, capsys, [pin, _compiler_pin(at, "good")])
    assert code == 0
    assert routed == [pin] and asked == ["/good"]


def test_a_server_that_never_answers_fails_its_own_pin(served, monkeypatch, capsys):
    at, _ = served
    monkeypatch.setattr(check_pinned_downloads, "SILENCE_S", 0.5)
    with socket.create_server(("127.0.0.1", 0)) as silent:
        silent_at = f"http://127.0.0.1:{silent.getsockname()[1]}"
        code, out = _run(monkeypatch, capsys,
                         [_compiler_pin(silent_at, "silent"), _compiler_pin(at, "good")])
    assert code == 1
    assert "1 of 2 pinned downloads failed twice:" in out
    assert f"FAILED {silent_at}/silent" in out
    assert f"ok     {at}/good" in out


def test_the_workflow_asks_every_day():
    workflow = yaml.safe_load((build_site.REPO / ".github" / "workflows"
                               / "pinned-downloads.yml").read_text(encoding="utf-8"))
    [schedule] = workflow[True]["schedule"]  # YAML 1.1 reads the key `on` as true
    minute, hour, *days = schedule["cron"].split()
    assert minute.isdigit() and hour.isdigit() and days == ["*", "*", "*"]
    assert workflow["permissions"] == {"contents": "read"}
    [job] = workflow["jobs"].values()
    assert not {"if", "continue-on-error", "permissions"} & set(job)
    [check] = [step for step in job["steps"] if "run" in step]
    assert check == {"run": "python tools/check_pinned_downloads.py"}
