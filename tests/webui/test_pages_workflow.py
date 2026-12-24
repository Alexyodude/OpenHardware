# OpenHardware - tests of the workflow that publishes the static site (OH-376)
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""`.github/workflows/pages.yml`, read as YAML, and each step of it that needs a
release tag, run here because it otherwise first runs while releasing. `gh` is
a stand-in; `curl` is the real one, asking a local server. What the site itself
holds is `test_site_build.py`'s."""

from __future__ import annotations

import ast
import collections
import contextlib
import copy
import hashlib
import http.server
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import tomllib
import types

import pytest
import yaml

from tools import build_compiler, build_site

WORKFLOW = build_site.REPO / ".github" / "workflows" / "pages.yml"


def _jobs() -> dict[str, dict]:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _step(job: str, name: str) -> dict:
    [step] = [step for step in _jobs()[job]["steps"] if step.get("name") == name]
    return step


#: Steps that need a tag and that no test here can run, and why.
NOT_RUN_HERE = {
    ("deploy", "Deploy to Cloudflare Pages"): "it needs Cloudflare's token",
}


def _run(job: str, name: str, tmp_path: pathlib.Path, *, cwd: pathlib.Path | None = None,
         **env: str) -> subprocess.CompletedProcess[str]:
    """Run a step's script in the shell the runner gives it, with the stand-ins
    in `tmp_path`. Write `job` and `name` out in the call:
    `test_every_step_that_needs_a_tag_is_run_here` reads them there."""
    if os.name == "nt":
        pytest.skip("the step is a bash script for the Linux runner")
    step = _step(job, name)
    strict = ["--noprofile", "--norc", "-eo", "pipefail"]
    return subprocess.run(
        ["bash", *(strict if step.get("shell") == "bash" else ["-e"]), "-c", step["run"]],
        cwd=cwd or tmp_path, capture_output=True, text=True, check=False, timeout=120,
        env={"PATH": f"{tmp_path / 'bin'}:{os.environ['PATH']}",
             "CURL_HOME": str(tmp_path), "RUNNER_TEMP": str(tmp_path), **env})


def _stand_in(tmp_path: pathlib.Path, tool: str, script: str) -> None:
    path = tmp_path / "bin" / tool
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"#!/bin/bash\n{script}\n", encoding="utf-8")
    path.chmod(0o755)


@contextlib.contextmanager
def _served(tmp_path: pathlib.Path, origin: str,
            handler: type[http.server.BaseHTTPRequestHandler]):
    """While this is open, the real curl asks `handler`, on this machine, for
    whatever a step asks of `origin`. A URL anywhere else is refused."""
    # curl waits 1, 2, 4... s between retries; no test waits for all of them.
    (tmp_path / ".curlrc").write_text("retry-max-time = 3\n", encoding="utf-8")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        _stand_in(tmp_path, "curl", f"""\
origin={origin} here=http://127.0.0.1:{server.server_port}
set -- "${{@/#"$origin"/$here}}"
for arg; do [[ $arg != *://* || $arg == "$here"* ]] || exit 3; done
exec {shutil.which("curl")} "$@" """)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield
        finally:
            server.shutdown()


def _steps_that_need_a_tag(jobs: dict[str, dict]) -> set[tuple[str, str]]:
    """The `run:` steps an ordinary run of the workflow leaves out. Any `if:`
    counts, the step's, its job's or that of a job it waits for: each one here
    asks for a tag, and one that asked for something else would run as seldom."""
    def conditional(job: str) -> bool:
        needs = jobs[job].get("needs", [])
        return "if" in jobs[job] or any(
            map(conditional, [needs] if isinstance(needs, str) else needs))

    return {(job, step.get("name", step["run"]))
            for job in jobs for step in jobs[job].get("steps", [])
            if "run" in step and ("if" in step or conditional(job))}


def test_every_step_that_needs_a_tag_is_run_here():
    calls = [node for node in ast.walk(ast.parse(pathlib.Path(__file__).read_text("utf-8")))
             if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_run"]
    run_here = {tuple(arg.value for arg in call.args[:2]) for call in calls}
    need_a_tag = _steps_that_need_a_tag(_jobs())
    assert need_a_tag - run_here - NOT_RUN_HERE.keys() == set(), (
        "these first run while releasing. Run each in a test here, with a server that "
        "fails once if it fetches, or say in NOT_RUN_HERE why it cannot be")
    assert NOT_RUN_HERE.keys() <= need_a_tag - run_here, "an exception nothing needs"
    for key in NOT_RUN_HERE:
        _step(*key)  # fails if a second step has the exception's name


def test_a_new_step_that_needs_a_tag_is_noticed():
    tag, new = "github.ref_type == 'tag'", {"name": "New", "run": "true"}
    for job, step, noticed in (
            ("build", new | {"if": tag}, True), ("build", {"run": "true", "if": tag}, True),
            ("build", new, False), ("release", new, True), ("deploy", new, True)):
        jobs = copy.deepcopy(_jobs())
        jobs[job]["steps"].append(step)
        found = _steps_that_need_a_tag(jobs) - _steps_that_need_a_tag(_jobs())
        assert found == ({(job, step.get("name", "true"))} if noticed else set())
    after = _jobs() | {"after": {"needs": ["deploy"], "steps": [new]}}
    assert ("after", "New") in _steps_that_need_a_tag(after)


def test_a_tag_that_is_not_the_stated_version_stops_the_build(tmp_path):
    stated = tomllib.loads((build_site.REPO / "pyproject.toml").read_text("utf-8"))
    version = stated["project"]["version"]
    _stand_in(tmp_path, "python", f'exec "{sys.executable}" "$@"')
    for tag, matches in ((f"v{version}", True), (version, False), (f"v{version}.1", False)):
        done = _run("build", "The tag names the version pyproject.toml states", tmp_path,
                    cwd=build_site.REPO, GITHUB_REF_NAME=tag)
        assert (done.returncode == 0) == matches, (tag, done.stdout, done.stderr)


def test_the_site_is_deployed_only_from_a_tag_and_after_its_source_is_released():
    jobs = _jobs()
    assert jobs["release"]["needs"] == "build"
    assert jobs["deploy"]["needs"] == "release"
    for job in ("release", "deploy"):
        assert jobs[job]["if"] == "github.ref_type == 'tag'"


def test_the_site_leaves_the_build_only_with_its_source_and_only_from_a_tag():
    """Anyone signed in to GitHub can download a run's artifact, so one with
    the compiler in it is a copy given out, and its source goes with it."""
    upload = _step("build", "Hand on the site and its source")
    assert upload["if"] == "github.ref_type == 'tag'"
    assert upload["with"]["path"].split() == ["build/site", "build/release"]


def test_the_site_is_built_and_tested_every_week():
    """The site's browser tests run in no other workflow, so without this a test
    first meets a hosted runner while a release is being made. A scheduled run
    is on a branch, so the two tests above hold it to publishing nothing."""
    # YAML 1.1 reads the key `on` as true.
    [weekly] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))[True]["schedule"]
    minute, hour, day, month, weekday = weekly["cron"].split()
    assert minute.isdigit() and hour.isdigit(), "once in its day"
    assert (day, month) == ("*", "*") and weekday.isalnum(), "one day of every week"


def test_only_a_tags_run_waits_with_the_releases():
    """GitHub keeps one waiting run per group and cancels an older waiting one."""
    concurrency = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["concurrency"]
    assert concurrency["cancel-in-progress"] is False
    # Python's `and` and `or` give what `&&` and `||` give in an expression.
    expression = concurrency["group"].removeprefix("${{").removesuffix("}}").strip()
    python = expression.replace("&&", "and").replace("||", "or")

    def group(ref_type: str, run_id: int) -> object:
        github = types.SimpleNamespace(ref_type=ref_type, run_id=run_id)
        return eval(python, {"github": github, "pages": "pages"})

    assert group("tag", 1) == group("tag", 2) == "pages"
    assert len({"pages", group("branch", 1), group("branch", 2)}) == 3


def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
    names = [step.get("name") for step in _jobs()["build"]["steps"]]
    fetch = "The pinned file PlatformIO's registry gives only its own client"
    assert names.index(fetch) < names.index("Build the site")
    package = re.search(r"--tool platformio/(\S+)", _step("build", fetch)["run"])[1]
    assert build_compiler.CMSIS_ATMEL.name == package.replace("@", "-") + ".tar.gz"


def _publish_source(tmp_path: pathlib.Path, *, on_release: bytes | None,
                    served: bytes | None, first: str = "") -> tuple[int, list[str]]:
    """Run the workflow's own release step, with a stand-in for `gh`.

    `on_release` is the archive the release already has, None for no release;
    `served` is what its address answers, None for a failure, and `first` how
    the first request for it goes wrong: "522" or "cut". Returns the
    step's exit status and the `gh` commands it ran."""
    name = "openhardware-0.1.0-compiler-source.tar"
    url = f"{build_site.RELEASES}/download/v0.1.0/{name}"
    (tmp_path / "build" / "release").mkdir(parents=True)
    (tmp_path / "build" / "release" / name).write_bytes(b"source")
    (tmp_path / "build" / "site" / "compiler").mkdir(parents=True)
    (tmp_path / "build" / "site" / "compiler" / "NOTICE.txt").write_text(
        build_site.SOURCE_ON_RELEASE.format(
            url=url, sha256=hashlib.sha256(b"source").hexdigest()), encoding="utf-8")
    (tmp_path / "on_release").write_bytes(on_release or b"")
    _stand_in(tmp_path, "gh", f"""echo "$*" >> "{tmp_path}/gh.log"
if [ "$2" = view ]; then
  {"exit 1" if on_release is None else f"case $* in *assets*) echo {name};; esac"}
elif [ "$2" = download ]; then
  cat "{tmp_path}/on_release"
fi""")
    asked = []

    class Release(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asked.append(self.path)
            wrong = first if len(asked) == 1 else ""
            content = served or b""
            self.send_response(522 if served is None or wrong == "522" else 200)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content[:3] if wrong == "cut" else content)

        def log_message(self, *_args):
            pass

    with _served(tmp_path, "https://github.com", Release):
        done = _run("release", "Put the source on the release", tmp_path, TAG="v0.1.0")
    assert set(asked) <= {url.removeprefix("https://github.com")}
    return done.returncode, (tmp_path / "gh.log").read_text(encoding="utf-8").splitlines()


def test_a_new_release_is_public_only_once_its_source_is_on_it(tmp_path):
    status, asked = _publish_source(tmp_path, on_release=None, served=b"source")
    assert status == 0
    changes = [line.split()[1] for line in asked if line.split()[1] != "view"]
    assert changes == ["create", "upload", "edit"]
    assert "--draft" in next(line for line in asked if line.startswith("release create")).split()


def test_a_release_that_has_the_source_already_is_not_written_over(tmp_path):
    status, asked = _publish_source(tmp_path, on_release=b"source", served=b"source")
    assert status == 0
    assert not [line for line in asked if line.startswith("release upload")]


def test_source_that_is_not_what_the_notice_says_stops_the_deploy(tmp_path):
    assert _publish_source(tmp_path, on_release=b"source", served=b"other")[0] != 0


def test_a_draft_holding_other_source_is_not_made_public(tmp_path):
    status, asked = _publish_source(tmp_path, on_release=b"other", served=b"source")
    assert status != 0
    assert not [line for line in asked if line.startswith("release edit")]


def test_source_nobody_can_download_stops_the_deploy(tmp_path):
    assert _publish_source(tmp_path, on_release=None, served=None)[0] != 0


def test_a_download_that_fails_once_does_not_stop_the_deploy(tmp_path):
    for first in ("522", "cut"):
        at = tmp_path / first
        at.mkdir()
        assert _publish_source(at, on_release=None, served=b"source", first=first)[0] == 0, first


def _check_domain(tmp_path: pathlib.Path, *, passing: str = "",
                  answers: dict[str, tuple[int, bytes]] | None = None,
                  policies: tuple[str, str] = ("frame-ancestors 'none'",) * 2,
                  ) -> subprocess.CompletedProcess[str]:
    """Run the workflow's own check of the live site, with the real curl,
    against a local server that has the built site.

    `passing` is what goes wrong with every other request for a path: "522",
    Cloudflare's, or "cut", a reply that ends half way. `answers` is what a path
    always answers instead of its file, and `policies` the
    Content-Security-Policy of a 522 and of every other answer."""
    page = b"<p>This is OpenHardware 0.1.0, built from 2e4d01f1b746.</p>"
    files = {"/index.html": page, "/_headers": b"", "/app.js": b"app",
             "/compiler/cc1.wasm": b"\0asm"}
    for path, content in files.items():
        file = tmp_path / "build" / "site" / path[1:]
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(content)
    served = {path: (200, content) for path, content in files.items()}
    served |= {"/": (200, page)} | (answers or {})
    asked = collections.Counter()

    class Domain(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            asked[self.command, self.path] += 1
            status, content = served.get(self.path, (404, b""))
            fails = passing if asked[self.command, self.path] % 2 else ""
            if fails == "522":
                status, content = 522, b""
            self.send_response(status)
            self.send_header("Content-Security-Policy", policies[status != 522])
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(content[:len(content) // 2] if fails == "cut" else content)

        do_HEAD = do_GET

        def log_message(self, *_args):
            pass

    _stand_in(tmp_path, "sleep", "")
    with _served(tmp_path, "https://sim.haas-lab.com", Domain):
        return _run("deploy", "The domain answers with this site", tmp_path)


def test_requests_that_fail_once_with_522_do_not_fail_the_deploy(tmp_path):
    """Run 51412199538: the site was right, eight files answered 522 once in the
    first seconds, and the release was reported failed. Here every path does."""
    done = _check_domain(tmp_path, passing="522")
    assert done.returncode == 0, done.stderr


def test_replies_cut_off_once_do_not_fail_the_deploy(tmp_path):
    done = _check_domain(tmp_path, passing="cut")
    assert done.returncode == 0, done.stderr


def test_a_domain_that_does_not_serve_this_site_fails_the_deploy(tmp_path):
    for case, (path, answer) in enumerate([
        ("/", (200, b"<p>This is OpenHardware 0.0.9, built from 0123456789ab.</p>")),
        ("/app.js", (200, b"other")),
        ("/app.js", (404, b"")),
        ("/compiler/cc1.wasm", (522, b"")),
        ("/compiler/not-there", (200, b"")),
        ("/compiler/not-there", (522, b"")),
    ]):
        done = _check_domain(tmp_path / str(case), answers={path: answer})
        assert done.returncode != 0, (path, answer)


def test_a_page_without_its_header_fails_the_deploy(tmp_path):
    """Also when a 522 before it had the header."""
    for passing in ("", "522"):
        done = _check_domain(tmp_path / f"passing{passing}", passing=passing,
                             policies=("frame-ancestors 'none'", ""))
        assert done.returncode != 0, passing


def test_a_file_that_differs_is_named(tmp_path):
    done = _check_domain(tmp_path, answers={"/app.js": (200, b"other")})
    assert "app.js is not what was built" in done.stdout
