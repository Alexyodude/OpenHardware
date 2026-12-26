# OpenHardware - the rules job downloads with git and pip, and nothing else (OH-672)
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""The rules job runs on every push, so each server it asks can turn a good
commit red. It needs github.com for its checkout and PyPI for its tests; the
corpus once came from a third, which refused five files of fifty and stopped
the run before any test (OH-671).

This reads the `run:` steps of rules.yml and the scripts under tools/ they
name. It does not read what a script imports, nor where a `git clone` goes.
"""

from __future__ import annotations

import io
import pathlib
import re
import tokenize

import yaml

REPO = pathlib.Path(__file__).resolve().parents[2]
WORKFLOW = ".github/workflows/rules.yml"

COMMANDS = r"\b(?:curl|wget)\b"
CALLS = r"\b(?:urlopen|urlretrieve|requests)\b"


def _shell(text: str):
    """(line, code) of each line, without its comment or what pip installs."""
    for number, line in enumerate(text.splitlines(), 1):
        yield number, re.sub(r"(^|\s)#.*|\bpip install\b[^;&|]*", "", line)


def _run_steps(text: str):
    """(line, code) of every `run:` in a workflow."""
    for job in _get(yaml.compose(text), "jobs").value:
        for step in _get(job[1], "steps").value:
            run = _get(step, "run")
            if run:
                start = run.start_mark
                for number, line in _shell(text[start.index:run.end_mark.index]):
                    yield start.line + number, line


def _get(mapping, key: str):
    return next((value for name, value in mapping.value if name.value == key), None)


def _python_downloads(text: str):
    """The line of each download in a Python script. A string that is a
    statement of its own is a docstring, and is not read."""
    starts = True
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type in (tokenize.COMMENT, tokenize.NL):
            continue
        if token.type == tokenize.NAME:
            found = re.finditer(CALLS, token.string)
        elif token.type == tokenize.STRING and starts:
            found = ()
        else:
            found = re.finditer(COMMANDS, token.string)
        for match in found:
            yield token.start[0] + token.string.count("\n", 0, match.start())
        starts = token.type in (tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT)


def _shell_downloads(lines):
    return [number for number, line in lines if re.search(f"{COMMANDS}|{CALLS}", line)]


def downloads(root: pathlib.Path) -> list[str]:
    """`file:line: text` of each download that is not git's or pip's."""
    text = (root / WORKFLOW).read_text(encoding="utf-8")
    steps = list(_run_steps(text))
    scripts = sorted({name for _, line in steps
                      for name in re.findall(r"\btools/[\w./-]+\.(?:py|sh)\b", line)})
    assert scripts, f"no run: step of {WORKFLOW} names a script under tools/"

    found = [(WORKFLOW, text, _shell_downloads(steps))]
    for name in scripts:
        text = (root / name).read_text(encoding="utf-8")
        found.append((name, text, _python_downloads(text) if name.endswith(".py")
                      else _shell_downloads(_shell(text))))
    return [f"{name}:{number}: {text.splitlines()[number - 1].strip()}"
            for name, text, numbers in found for number in numbers]


def test_the_rules_job_downloads_with_git_and_pip_only():
    found = downloads(REPO)
    assert not found, (
        "the rules job asks a server it does not otherwise need, and on a day that "
        "server refuses, a good commit goes red. Get it with git from github.com, or "
        "keep a copy in this repository:\n  " + "\n  ".join(found)
    )


SAMPLE = {
    WORKFLOW: '''\
jobs:
  check:
    steps:
      - uses: actions/checkout@v4
      - name: Not a download, though it says curl
        run: pip install pytest requests==2.32.5  # not curl
      - run: pip install requests && wget https://example.org/a
      # curl, in a comment of the workflow's own
      - run: |
          # curl, in a comment of the shell's
          git clone https://github.com/a/b
          curl -O https://example.org/b
      - name: curl again, on the line after a block
        run: >
          bash tools/get.sh
          --all
      - run: python tools/get.py
      - run: python -c "import requests"
''',
    "tools/get.sh": '''\
#!/bin/bash
# curl is not used
git clone https://github.com/a/b  # nor wget
[ $# -gt 0 ] || curl -fsSL "$1" -o out
python3 -c 'from urllib.request import urlopen'
''',
    "tools/get.py": '''\
# curl is not used

"""Not with curl,
nor with requests."""
import subprocess
import requests

def get(url):
    """Nor with wget."""
    # nor with urlopen
    urllib.request.urlopen(url)
    urllib.request.urlretrieve(url)
    subprocess.run(["git", "clone", url])
    subprocess.run(["curl", url])
    subprocess.run(
        "curl a\\n"
        f"wget {url}")
    subprocess.run("""set -e
        curl a""")
    raise OSError("the server refuses requests")
''',
    "tools/not_named.sh": "curl https://example.org\n",
}


def test_each_download_is_named_by_file_and_line(tmp_path):
    for name, text in SAMPLE.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    assert downloads(tmp_path) == [
        f"{WORKFLOW}:7: - run: pip install requests && wget https://example.org/a",
        f"{WORKFLOW}:12: curl -O https://example.org/b",
        f'{WORKFLOW}:18: - run: python -c "import requests"',
        "tools/get.py:6: import requests",
        "tools/get.py:11: urllib.request.urlopen(url)",
        "tools/get.py:12: urllib.request.urlretrieve(url)",
        'tools/get.py:14: subprocess.run(["curl", url])',
        r'tools/get.py:16: "curl a\n"',
        'tools/get.py:17: f"wget {url}")',
        'tools/get.py:19: curl a""")',
        'tools/get.sh:4: [ $# -gt 0 ] || curl -fsSL "$1" -o out',
        "tools/get.sh:5: python3 -c 'from urllib.request import urlopen'",
    ]
