# OpenHardware - tests of the workflow that publishes the static site (OH-376)
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""`.github/workflows/pages.yml`, read as YAML, and its release step run with
stand-ins for `gh` and `curl`: the site is published only after the source of
the compiler in it. Its check of the live site runs against a local server.
What the site itself holds is `test_site_build.py`'s."""

from __future__ import annotations

import collections
import hashlib
import http.server
import os
import pathlib
import re
import subprocess
import threading

import pytest
import yaml

from tools import build_compiler, build_site

WORKFLOW = build_site.REPO / ".github" / "workflows" / "pages.yml"


def _jobs() -> dict[str, dict]:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _step(job: str, name: str) -> dict:
    return next(step for step in _jobs()[job]["steps"] if step.get("name") == name)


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


def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
    names = [step.get("name") for step in _jobs()["build"]["steps"]]
    fetch = "The pinned file PlatformIO's registry gives only its own client"
    assert names.index(fetch) < names.index("Build the site")
    package = re.search(r"--tool platformio/(\S+)", _step("build", fetch)["run"])[1]
    assert build_compiler.CMSIS_ATMEL.name == package.replace("@", "-") + ".tar.gz"


def _publish_source(tmp_path: pathlib.Path, *, on_release: bytes | None,
                    served: bytes | None) -> tuple[int, list[str]]:
    """Run the workflow's own release step with stand-ins for `gh` and `curl`.

    `on_release` is the archive the release already has, None for no release;
    `served` is what its address answers, None for a failure. Returns the
    step's exit status and the `gh` commands it ran."""
    if os.name == "nt":
        pytest.skip("the step is a bash script for the Linux runner")
    name = "openhardware-0.1.0-compiler-source.tar"
    url = f"{build_site.RELEASES}/download/v0.1.0/{name}"
    (tmp_path / "build" / "release").mkdir(parents=True)
    (tmp_path / "build" / "release" / name).write_bytes(b"source")
    (tmp_path / "build" / "site" / "compiler").mkdir(parents=True)
    (tmp_path / "build" / "site" / "compiler" / "NOTICE.txt").write_text(
        build_site.SOURCE_ON_RELEASE.format(
            url=url, sha256=hashlib.sha256(b"source").hexdigest()), encoding="utf-8")
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    (stand_ins / "served").write_bytes(served or b"")
    (stand_ins / "on_release").write_bytes(on_release or b"")
    (stand_ins / "gh").write_text(f"""#!/bin/bash
echo "$*" >> "{tmp_path}/gh.log"
if [ "$2" = view ]; then
  {"exit 1" if on_release is None else f"case $* in *assets*) echo {name};; esac"}
elif [ "$2" = download ]; then
  cat "{stand_ins}/on_release"
fi
""", encoding="utf-8")
    (stand_ins / "curl").write_text(f"""#!/bin/bash
[[ "$*" == *"{url}"* ]] || exit 3
{"exit 22" if served is None else f'cat "{stand_ins}/served"'}
""", encoding="utf-8")
    for tool in ("gh", "curl"):
        (stand_ins / tool).chmod(0o755)
    done = subprocess.run(
        ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
         _step("release", "Put the source on the release")["run"]],
        cwd=tmp_path, capture_output=True, text=True, check=False,
        env={"PATH": f"{stand_ins}:{os.environ['PATH']}", "TAG": "v0.1.0"})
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
    if os.name == "nt":
        pytest.skip("the step is a bash script for the Linux runner")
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

    script = _step("deploy", "The domain answers with this site")["run"]
    assert script.count("at=https://sim.haas-lab.com\n") == 1
    stand_ins = tmp_path / "bin"
    stand_ins.mkdir()
    (stand_ins / "sleep").write_text("#!/bin/bash\n", encoding="utf-8")
    (stand_ins / "sleep").chmod(0o755)
    # curl waits 1, 2, 4... s between retries; no test waits for all of them.
    (tmp_path / ".curlrc").write_text("retry-max-time = 3\n", encoding="utf-8")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Domain) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            return subprocess.run(
                ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c",
                 script.replace("https://sim.haas-lab.com",
                                f"http://127.0.0.1:{server.server_port}")],
                cwd=tmp_path, capture_output=True, text=True, check=False, timeout=120,
                env={"PATH": f"{stand_ins}:{os.environ['PATH']}",
                     "CURL_HOME": str(tmp_path)})
        finally:
            server.shutdown()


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
