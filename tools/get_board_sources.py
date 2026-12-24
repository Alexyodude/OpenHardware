#!/usr/bin/env python3
# OpenHardware - fetch a hardware source named in the registry.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Fetch one source from `tools/board_sources.py` into `third_party/`.

## Fetch, do not vendor

Downloads land in `third_party/`, which is git-ignored. Nothing fetched here
is ever committed, and that boundary is the whole reason this tool can cover
the market: `rules/licence-hygiene.md` governs what this repository *ships*,
so a vendor whose design files are CC-BY-SA, or under a bespoke grant, or
under terms one of its own repositories forgot to include, can be fetched
without any of that becoming a licence claim we made.

**Size decides, not licence.** This is the precedent the retiring
`tools/get_seeed_hardware.sh` set, and it is worth keeping in the tool that
replaced it. The largest source in the registry is 196,037 KiB, and nearly all
of that is two marketing PNGs per board — pictures of a pinout, not a pinout.
It is MIT, so vendoring it would have been **permitted**. It is fetched
sparsely anyway, because a 191 MiB tree dwarfs the source of this project
several times over and every clone would pay for it. The same judgement is
already recorded for the 2 GB 8088 corpus in `tools/get_8088_tests.sh`.

What is worth fetching and what is deliberately left behind are properties of
each source, so they live in the table as `Fetch.wanted` and `Fetch.skipped`,
with a reason required next to every skip. **No vendor is named in this file**,
and `tests/rules/test_board_sources.py::test_the_fetcher_names_no_vendor` reads
this source and fails if one ever is.

## A single published file is fetched against its pin

Some vendors publish a board's schematic as one PDF and nothing else worth
cloning. A row of that kind carries a `Pin`, the size and sha256 the file had
when its cells were read, and the file is fetched only if it still matches:
a server that now serves something else under the same URL is refused, and
nothing is written. A copy already on disk is checked, not fetched again.

## A git source is fetched at the commit its row names

A row a published board model is drawn from names the commit its licence was
read at, and that commit is what lands, whatever the vendor has pushed since.
A row that names none gets the default branch. Either way the licence file has
to hold the words the row quotes from it, or the fetch is refused: a new
licence is read by somebody before anything is built from it.

## A fetch that lands nothing is an error

The retiring script counted `.kicad_mod` and `.kicad_sym` after checkout and
refused to report success over an empty tree, because a silent empty fetch
makes the importer report zero boards over zero footprints — which reads
exactly like success. That check was written in terms of one vendor's file
extensions. The generic form is: every directory or file the table asked for
must exist afterwards. It is checked here for every source, on every fetch.

    python tools/get_board_sources.py --list
    python tools/get_board_sources.py <source>
    python tools/get_board_sources.py <source> --all

`--list` prints the names, because naming one here would put a vendor in this
file and the test above would rightly object.
"""

from __future__ import annotations

import argparse
import hashlib
import http.client
import pathlib
import re
import subprocess
import sys
import urllib.parse
import urllib.request

try:
    from tools.board_sources import Pin, Source, SourceError, Transport, source, sources
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    # Same reason `tools/inventory.py` does this: running the file directly
    # puts `tools/` on sys.path rather than the repository root, so the
    # package is not importable. Both invocations work after this.
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from tools.board_sources import Pin, Source, SourceError, Transport, source, sources

REPO = pathlib.Path(__file__).resolve().parents[1]


def _git(args: list[str], cwd: pathlib.Path) -> str:
    """Run git, or raise carrying what it said."""
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            check=True,
        )
    except subprocess.CalledProcessError as exc:
        raise SourceError(
            f"git {' '.join(args)} in {cwd}: {(exc.stderr or '').strip() or exc}"
        ) from exc
    except FileNotFoundError as exc:
        raise SourceError(f"git is required to fetch a source: {exc}") from exc
    return result.stdout


def _clone(url: str, dest: pathlib.Path) -> None:
    """Make a blobless, shallow, unchecked-out clone at `dest`.

    Blobless and `--no-checkout` so that narrowing happens before any file
    content is transferred. Cloning first and narrowing afterwards would
    download everything the table said to skip and then hide it.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    _git(
        [
            "clone",
            "--filter=blob:none",
            "--no-checkout",
            "--depth",
            "1",
            url,
            dest.name,
        ],
        cwd=dest.parent,
    )
    _git(["sparse-checkout", "init", "--cone"], cwd=dest)


def _obtain(src: Source, dest: pathlib.Path) -> str:
    """The revision to check out in the clone at `dest`, fetched if need be.

    The clone holds one commit, the branch's when it was made, so a row's own
    commit is fetched by name unless that is the one already checked out.
    """
    commit = src.fetch.commit
    if commit and _git(["rev-parse", "HEAD"], cwd=dest).strip() != commit:
        _git(["fetch", "--filter=blob:none", "--depth", "1", "origin", commit], cwd=dest)
    return commit or "HEAD"


def _top(dest: pathlib.Path, revision: str = "HEAD") -> list[str]:
    """The fetched commit's top level, as git lists it."""
    return sorted(
        {
            line.strip().rstrip("/")
            for line in _git(["ls-tree", "--name-only", revision], cwd=dest).splitlines()
            if line.strip()
        }
    )


def _kinds(src: Source, dest: pathlib.Path, revision: str) -> dict[str, str]:
    """Each wanted name's type in the fetched commit, `blob` or `tree`.

    Matched exactly, case and all, against the path git lists: a name it does
    not list as itself -- `License.txt` for `license.txt`, or `Hardware/`,
    whose listing is its contents -- is refused before anything is checked
    out, rather than guessed to be a directory.
    """
    kinds: dict[str, str] = {}
    for name in src.fetch.wanted:
        for record in _git(["ls-tree", "-z", revision, "--", name], cwd=dest).split("\0"):
            meta, _, path = record.partition("\t")
            if path == name:
                kinds[name] = meta.split()[1]
    missing = [name for name in src.fetch.wanted if name not in kinds]
    if missing:
        # What is on disk is not the useful answer: nothing is checked out
        # yet. The repository's own top level says what the row should have
        # asked for instead.
        raise SourceError(
            f"{src.name}: the table asked for {missing}, which {src.fetch.url} "
            f"does not hold at {revision} under exactly those names. Its top level "
            f"holds {_top(dest, revision) or 'nothing'}. Either it has moved them, or the "
            f"row is wrong."
        )
    return kinds


def _check_licence(src: Source, dest: pathlib.Path, revision: str) -> None:
    """Refuse a commit whose licence file lacks the words the row quotes.

    Read from the commit, and before anything is checked out: what is refused
    is then never on disk for another tool to read.
    """
    if not src.licence.file:
        return
    text = _git(["show", f"{revision}:{src.licence.file}"], cwd=dest)
    if " ".join(src.licence.quote.split()) not in " ".join(text.split()):
        raise SourceError(
            f"{src.name}: {src.licence.file} at {revision} of {src.fetch.url} "
            f"does not hold {src.licence.quote!r}, which the table quotes from it "
            f"for {src.licence.name}. Nothing was checked out. Read the licence "
            f"there again."
        )


def _narrow(dest: pathlib.Path, kinds: dict[str, str], commit: str) -> None:
    """Restrict the working tree to the names in `kinds`, or open it up
    completely when there are none, and check out `commit` if one is named.

    git keeps a local edit across a checkout where it can, so a tree that is
    not the named commit's afterwards is refused, and the edit left alone."""
    if not kinds:
        _git(["sparse-checkout", "disable"], cwd=dest)
    elif "blob" in kinds.values():
        # Cone mode takes directories, and every file at the top level
        # with them, so a file on its own is a gitignore-style pattern,
        # its glob characters escaped so that it matches only itself.
        _git(["sparse-checkout", "set", "--no-cone", *(
            "/" + re.sub(r"([\\*?\[])", r"\\\1", name) + ("/" if kind == "tree" else "")
            for name, kind in kinds.items()
        )], cwd=dest)
    else:
        _git(["sparse-checkout", "set", "--cone", *kinds], cwd=dest)
    _git(["checkout", *(["--detach", commit] if commit else [])], cwd=dest)
    if commit and (edited := _git(
            ["status", "--porcelain", "--untracked-files=no"], cwd=dest).rstrip()):
        raise SourceError(f"{dest} is not {commit} as its vendor published it; "
                          f"it holds local changes:\n{edited}")


def _files_under(dest: pathlib.Path) -> list[pathlib.Path]:
    """Every file in the working tree, ignoring git's own storage."""
    return [
        path
        for path in dest.rglob("*")
        if path.is_file() and ".git" not in path.relative_to(dest).parts
    ]


def _verify(src: Source, dest: pathlib.Path, kinds: dict[str, str]) -> None:
    """Refuse to report success over a tree that is not what the table says.

    The generic form of the retiring script's footprint count: whatever the
    table asked for has to be there afterwards. A fetch that silently lands
    nothing is the failure that reads most like success, so it is the one
    checked hardest. And nothing else may be at the top level, except, in
    cone mode, the top-level files git's cone always checks out.
    """
    if kinds:
        missing = [name for name in kinds if not (dest / name).exists()]
        if missing:
            raise SourceError(
                f"{src.name}: the table asked for {missing} and the fetch did not "
                f"land them in {dest}. The repository's top level holds "
                f"{_top(dest) or 'nothing'}."
            )
        asked = {pathlib.PurePosixPath(name).parts[0] for name in kinds}
        cone = "blob" not in kinds.values()
        stray = sorted(
            path.name for path in dest.iterdir()
            if path.name != ".git" and path.name not in asked
            and not (cone and path.is_file())
        )
        if stray:
            raise SourceError(
                f"{src.name}: {stray} are in {dest} and the table asked for "
                f"{list(kinds)} only. Refusing to report success over them."
            )
        return

    if not _files_under(dest):
        raise SourceError(
            f"{src.name}: {dest} holds no files after fetching {src.fetch.url}. "
            f"Refusing to report success over an empty tree."
        )


def _file_name(url: str) -> str:
    """The name a pinned file lands under: the last segment of its URL's
    path, percent-decoded, so that it is the name the server published."""
    name = urllib.parse.unquote(urllib.parse.urlsplit(url).path).rsplit("/", 1)[-1]
    if not name or name in {".", ".."}:
        raise SourceError(f"{url} names no file to land")
    return name


def _measure(data: bytes) -> Pin:
    return Pin(len(data), hashlib.sha256(data).hexdigest())


def _download(src: Source, dest: pathlib.Path) -> None:
    """Fetch one pinned file into `dest`, or raise and leave nothing new.

    The pin is the row's own record of the file it opened, so a server that
    now serves something else -- a new revision under the old name, an error
    page with a 200, a truncated body -- is refused rather than landed. At
    most one byte past the pinned size is read: that is enough to know the
    file is longer than the one the row describes.

    A file already in `dest` is checked and kept, not fetched again; one
    that does not match is refused and left alone, as the clone above is,
    because somebody else's tool may be reading it.
    """
    pin = src.fetch.pin
    if pin is None:
        raise SourceError(
            f"{src.name} is a {src.fetch.transport.value} row with no pin. A "
            f"single file is fetched only against the size and sha256 the row "
            f"recorded when it was opened."
        )
    target = dest / _file_name(src.fetch.url)
    if target.is_file():
        found = _measure(target.read_bytes())
        if found == pin:
            return
        raise SourceError(
            f"{src.name}: {target} is already there and is {found.size:,} bytes, "
            f"sha256 {found.sha256}; the table pins {pin.size:,} bytes, sha256 "
            f"{pin.sha256}. Refusing to overwrite it or to report success over it."
        )
    try:
        with urllib.request.urlopen(src.fetch.url, timeout=60) as response:
            data = response.read(pin.size + 1)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        raise SourceError(f"{src.name}: fetching {src.fetch.url}: {exc}") from exc
    got = _measure(data)
    if got != pin:
        raise SourceError(
            f"{src.name}: {src.fetch.url} served {got.size:,}"
            f"{'+' if got.size > pin.size else ''} bytes, sha256 {got.sha256}; the "
            f"table pins {pin.size:,} bytes, sha256 {pin.sha256}. Nothing was "
            f"written. Either the file has changed or the row is wrong."
        )
    part = target.with_name(target.name + ".part")
    try:
        dest.mkdir(parents=True, exist_ok=True)
        part.write_bytes(data)
        part.replace(target)
    except OSError as exc:
        part.unlink(missing_ok=True)
        raise SourceError(f"{src.name}: writing {target}: {exc}") from exc


def fetch(src: Source, root: pathlib.Path, everything: bool = False) -> pathlib.Path:
    """Fetch `src` under `root`, and return where it landed.

    Re-running is safe and is how a source is re-narrowed: an existing clone
    is kept and only its working tree is changed. Nothing here deletes a tree
    somebody else's tool is already reading out of. A pinned single file has
    nothing to narrow, so `everything` changes nothing for one.
    """
    if src.fetch.transport is Transport.HTTPS_FILE:
        dest = src.dest(root)
        _download(src, dest)
        return dest
    if src.fetch.transport is not Transport.GIT_SPARSE:
        extract = "".join(
            f" Then extract {name} from it to {src.dest(root) / name}."
            for name in src.fetch.extract
        )
        raise SourceError(
            f"{src.name} is published as {src.fetch.transport.value}, which this "
            f"tool does not fetch. Download it by hand from {src.fetch.url}, into "
            f"{src.dest(root)}.{extract}"
        )

    dest = src.dest(root)
    if not (dest / ".git").is_dir():
        _clone(src.fetch.url, dest)
    revision = _obtain(src, dest)
    kinds = {} if everything else _kinds(src, dest, revision)
    _check_licence(src, dest, revision)
    _narrow(dest, kinds, src.fetch.commit)
    _verify(src, dest, kinds)
    return dest


def _describe(src: Source) -> list[str]:
    """One source, as the lines `--list` prints for it."""
    sampled = "  [read from one of many]" if src.licence.sampled else ""
    lines = [
        f"{src.name}",
        f"    vendor     {src.vendor}",
        f"    model      {src.model}",
        f"    size       {src.size}",
        f"    licence    {src.licence.name} over {src.licence.covers}{sampled}",
        f"    transport  {src.fetch.transport.value}",
        f"    url        {src.fetch.url}",
    ]
    if src.fetch.commit:
        lines.append(f"    commit     {src.fetch.commit}")
    if src.fetch.transport is Transport.HTTPS_FILE:
        fetches = _file_name(src.fetch.url)
    else:
        fetches = ", ".join(src.fetch.wanted) if src.fetch.wanted else "everything"
    lines.append(f"    fetches    {fetches}")
    for path, why in src.fetch.skipped:
        lines.append(f"    skips      {path}: {why}")
    absent = src.absent()
    lines.append(
        f"    publishes no {', '.join(absent)}" if absent
        else "    publishes every artefact class this registry asks about"
    )
    lines.append(f"    cite       {src.cite}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "name", nargs="?", help="the source to fetch; omit with --list"
    )
    parser.add_argument(
        "--list", action="store_true", help="print the registry and fetch nothing"
    )
    parser.add_argument(
        "--all",
        action="store_true",
        dest="everything",
        help="fetch the skipped paths too, reasons and all",
    )
    args = parser.parse_args()

    if args.list:
        for src in sources():
            for line in _describe(src):
                print(line)
            print()
        return 0

    if not args.name:
        parser.error("give a source name, or --list to see them")

    try:
        src = source(args.name)
        dest = fetch(src, REPO, args.everything)
    except SourceError as exc:
        print(f"get_board_sources: {exc}", file=sys.stderr)
        return 2

    files = _files_under(dest)
    print(f"{src.name}: {len(files)} file(s) in {dest.relative_to(REPO).as_posix()}")
    print(f"Licence: {src.licence.name}, {src.licence.covers}.")
    if src.licence.sampled:
        print(
            f"  That licence was read from one of many: this vendor publishes "
            f"{src.model}. Re-read it for any other board."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
