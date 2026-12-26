#!/usr/bin/env python3
# OpenHardware - draw a recording's folded stacks as an SVG flame graph
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Draw what the Timing panel's "Save stacks" saved, alone or before and after.

    python tools/flame_svg.py run.folded --out run.svg
    python tools/flame_svg.py after.folded --before before.folded --out change.svg

The drawing is Brendan Gregg's FlameGraph: `flamegraph.pl`, and `difffolded.pl`
for a difference. Neither is in this repository. The first run fetches them,
pinned by commit and sha256, into `third_party/`, which is git-ignored, and
each later run holds them to the same sha256.

A box is as wide as its mean time a frame, and boxes side by side are sorted by
name. In a difference a box's colour and its second percentage are the change in
the stage's own time, without the stages above it: red took longer than before
and blue less. A whole stage's change is its first figure in each of the two
files. `--out` is as wide as the run after, where a stage that is gone has no
width, so the same change is drawn as wide as the run before in a second file,
`change.before.svg`.

Needs perl. Exits 3 and says SKIPPED without it.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request

REPO = pathlib.Path(__file__).resolve().parents[1]
CACHE = REPO / "third_party" / "FlameGraph"
COMMIT = "41fee1f99f9276008b7cd112fca19dc3ea84ac32"
# flamegraph.pl is CDDL-1.0 and difffolded.pl GPL-2.0-or-later, each by its own
# header. They are run and never tracked: `rules/licence-hygiene.md` section 5.
SCRIPTS = {
    "flamegraph.pl": "088f82e6848a4f12a56e1e8e8170ee6761fccf12e5615cd64630f6b087c99ea7",
    "difffolded.pl": "55685edab6a33da695474233ff4978865a3e319e906ff27cdcfad0628ea47f5c",
}
SKIPPED = 3
LINE = re.compile(r"(?P<stack>\S.*) (?P<us>\d+)")


def script(name: str) -> pathlib.Path:
    """The pinned script, fetched if it is not here yet."""
    path = CACHE / COMMIT / name
    if not path.is_file():
        url = f"https://raw.githubusercontent.com/brendangregg/FlameGraph/{COMMIT}/{name}"
        with urllib.request.urlopen(url, timeout=60) as response:
            held = response.read()
        check(name, held)
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_name(name + ".part")
        partial.write_bytes(held)
        partial.replace(path)
    try:
        check(name, path.read_bytes())
    except SystemExit as refused:
        raise SystemExit(f"{refused}. Delete {path} to fetch it again") from None
    return path


def check(name: str, held: bytes) -> None:
    found = hashlib.sha256(held).hexdigest()
    if found != SCRIPTS[name]:
        raise SystemExit(f"flame_svg: {name} is not the pinned file: its sha256 is {found}")


def read(path: pathlib.Path) -> tuple[str, int]:
    """The one stage every stack in the file starts with, and its microseconds."""
    roots, total = set(), 0
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        found = LINE.fullmatch(line)
        if found is None:
            raise SystemExit(f"flame_svg: {path}:{number} is not a folded stack: {line!r}")
        roots.add(found["stack"].split(";")[0])
        total += int(found["us"])
    if len(roots) != 1:
        raise SystemExit(f"flame_svg: {path} should hold the frames of one stage, "
                         f"and holds {len(roots)}")
    return roots.pop(), total


def run(name: str, *arguments: str, stdin: bytes = b"") -> bytes:
    done = subprocess.run(["perl", str(script(name)), *arguments], input=stdin,
                          capture_output=True)
    if done.returncode:
        raise SystemExit(f"flame_svg: {name} failed: {done.stderr.decode(errors='replace')}")
    return done.stdout


def draw(stacks: bytes, title: str, subtitle: str, *more: str) -> bytes:
    # --hash: a stage has the same colour in every drawing.
    return run("flamegraph.pl", "--hash", "--title", title, "--subtitle", subtitle,
               "--nametype", "Stage:", "--countname", "microseconds a frame", *more,
               stdin=stacks)


def difference(first: pathlib.Path, second: pathlib.Path) -> bytes:
    """Each stack with its time in both. The files are copied to names of ours:
    difffolded.pl's `open` runs one whose name ends in "|"."""
    with tempfile.TemporaryDirectory() as folder:
        names = []
        for name, source in (("first", first), ("second", second)):
            names.append(str(shutil.copyfile(source, pathlib.Path(folder) / name)))
        return run("difffolded.pl", *names)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("stacks", type=pathlib.Path, help="folded stacks, of the run after "
                                                          "when there is a --before")
    parser.add_argument("--before", type=pathlib.Path, help="folded stacks to compare with")
    parser.add_argument("--out", type=pathlib.Path, required=True, help="the SVG to write")
    args = parser.parse_args(argv)

    if shutil.which("perl") is None:
        print("SKIPPED: this needs perl, which FlameGraph is written in")
        return SKIPPED
    root, after = read(args.stacks)
    # flamegraph.pl escapes the stages' names and not its title.
    title = f"Frames of: {html.escape(root)}"
    if args.before is None:
        args.out.write_bytes(draw(args.stacks.read_bytes(), title,
                                  f"mean {after / 1000:.2f} ms a frame"))
        print(f"wrote {args.out}: {root}, {after / 1000:.2f} ms a frame")
        return 0

    root_before, before = read(args.before)
    if root_before != root:
        raise SystemExit(f"flame_svg: these are frames of two stages, {root_before!r} "
                         f"before and {root!r} after")
    said = f"{before / 1000:.2f} ms a frame before, {after / 1000:.2f} ms after"
    if before:
        said += f" ({after / before - 1:+.1%})"
    other = args.out.with_name(f"{args.out.stem}.before{args.out.suffix}")
    # --negate turns the colours round with the files, so red is longer in both.
    drawings = [(out, whose, draw(
        difference(first, second), title,
        f"{said}. As wide as the run {whose}. Colour is a stage's own time: red longer, "
        "blue shorter", *more)) for out, first, second, whose, more in (
            (args.out, args.before, args.stacks, "after", ()),
            (other, args.stacks, args.before, "before", ("--negate",)))]
    for out, whose, drawing in drawings:
        out.write_bytes(drawing)
        print(f"wrote {out}: as wide as the run {whose}")
    print(f"{root}: {said}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
