#!/usr/bin/env python3
# OpenHardware - which of a vendor's published boards a BSP variant names.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Join a vendor's PCB repositories to the BSP variants naming the same board.

Every board in `tools/board_manifest.py` was picked by hand (OH-249). A vendor
that ships one repository per board publishes hundreds of them, and the
Arduino packages already fetched for pins hold hundreds of variants; this
tool lists one side, reads the other, and prints where they meet:

    joined                 a candidate row: its board file, licence file, variant
    CAD with no variant    geometry with no pins: three layers at best
    variant with no CAD    pins with nothing to draw them on: cannot be joined

A join is evidence for a row, not a row. Adding a board stays a manifest row
that `board_manifest.py --check` holds; and a candidate whose chip is not in
`catalogue.FIRMWARE_VERIFIED` is printed as reaching three layers.

## What a join rests on

Names, each the vendor's own. On the repository's side, the **repository's
name** and the **title of each board file in its tree** -- the file's name
less its suffix, which is what the vendor called the board in its CAD (OH-284:
`Adafruit-HUZZAH32-ESP32-Feather-PCB` is a repository name no `boards.txt`
entry reads). On the variant's side, the **`name=` of the `boards.txt`
entry** that builds it. Each is cut into its runs of letters and of digits,
lowercased, with the vendor's own name and the words that mark a repository as
a PCB dropped; they join only where the two sorted lists are equal.
`Adafruit-ESP32-C6-Feather-PCB` and `Adafruit Feather ESP32-C6` both read `6
32 c esp feather`, so word order is free and nothing else is. A near miss is
not joined: a guess that looks like a match is the failure
`rules/board-claims.md` exists to prevent. Every join prints which of the
repository's names it matched, and which it did not.

Where one set of words is read by two repositories, or by boards building two
different variants, the join is **ambiguous and printed so**; neither side is
chosen. So is a repository whose names **disagree** -- its name reads one
board and a board file's title another -- and both joins it would make are
printed beside the names that made them. A README's title is not read: a
blobless clone holds the tree and none of the files, so the listing has no
README text to read it from.

## Which repositories are PCB repositories

Each vendor row says how it marks one, as the vendor does. Adafruit puts
`PCB` in the name, so a repository whose name holds a CAD word is one, and a
library whose tree happens to hold a board file is not. SparkFun's names
carry no such word (OH-283): `SparkFun_Thing_Plus_ESP32_C6` is a board and
`SparkFun_Qwiic_OLED_Arduino_Library` is not, and nothing in either name says
which. For SparkFun a repository is a PCB repository where its own tree holds
a board file (`.brd` or `.kicad_pcb`), so a fetch reads the tree of every
repository the vendor owns, not only of the ones a name already marks. A
schematic alone, or an EAGLE library (`.lbr`), is not a board file.

## The licence is the repository's

Read from the files at the root of that repository's own tree, and never
inherited from the organisation: OH-23 found a SparkFun repository with no
licence file beside three siblings that have one. GitHub's own detection is
printed beside it and graded as GitHub's, since `NOASSERTION` is what it says
for the CC BY-SA text Adafruit ships.

## The listing is pinned

`--fetch` lists the organisation through GitHub's API, reads the tree of each
PCB repository from a blobless clone at its head commit -- every one, joined
or not, since a board file's title is read before the join and not after it --
and writes the
result to `third_party/listings/<vendor>.json`, git-ignored as every other
fetch is. Every run after that replays that file offline, and refuses it
unless its sha256 is the one `VENDORS` pins, so a listing that changed is
re-pinned by an edit here and never silently. A fetch that reads a different
listing writes it beside the pinned one, as `<vendor>.json.new`, and leaves
the pinned file as it was. **Nothing writes the lists
down**: CLAUDE.md forbids a maintained inventory, so they are printed.

    python tools/discover_boards.py --list           # the vendors it knows
    python tools/discover_boards.py adafruit         # replay the pinned listing
    python tools/discover_boards.py adafruit --fetch # list again; prints the pin
    python tools/discover_boards.py sparkfun         # its boards marked by the tree
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import typing
import urllib.request

try:
    from tools import board_manifest, board_sources
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from tools import board_manifest, board_sources

REPO = pathlib.Path(__file__).resolve().parents[1]
LISTINGS = board_sources.THIRD_PARTY / "listings"
API = "https://api.github.com"

#: Suffixes of the files a candidate row names as its CAD.
BOARD_FILES = (".brd", ".kicad_pcb")
SCHEMATICS = (".sch", ".kicad_sch")
#: A file at a tree's root named one of these, alone or before a `.`, `-` or
#: `_` (`LICENSE`, `license.txt`, `LICENSE-CC-BY-SA.md`), is its licence file.
LICENCE_STEMS = ("license", "licence", "copying")
_LICENCE = re.compile(rf"(?:{'|'.join(LICENCE_STEMS)})(?:[-_.].*)?", re.IGNORECASE)


class DiscoveryError(Exception):
    """A listing cannot be read as pinned, or an input is not on disk."""


class Vendor(typing.NamedTuple):
    """One vendor whose boards are found by listing, not picked by hand."""

    #: The key on the command line and the listing's file name.
    name: str
    #: The GitHub organisation that publishes one repository per board.
    org: str
    #: What a `boards.txt` name starts with on this vendor's boards.
    prefix: str
    #: Dropped from both names before they are compared: the vendor's name.
    vendor_words: tuple[str, ...]
    #: A repository whose name holds one of these is a PCB repository, the
    #: vendor's own naming; dropped from its name before it is compared.
    cad_words: tuple[str, ...]
    #: sha256 of the listing file this tool replays, and the day it was read.
    sha256: str
    listed: str
    #: How the vendor marks a PCB repository: "name", a CAD word in its name,
    #: or "tree", a board file in its own tree (OH-283).
    marker: str = "name"


VENDORS: tuple[Vendor, ...] = (
    Vendor(
        name="adafruit",
        org="adafruit",
        prefix="Adafruit",
        vendor_words=("adafruit",),
        # The convention board_sources.py's Adafruit rows state: "634 match
        # 'PCB' in the name under org:adafruit". `PCBs` names a repository of
        # several boards, Adafruit-Relay-FeatherWing-PCBs.
        cad_words=("pcb", "pcbs"),
        sha256="476bd8ca433dfba6857a56dc2c7951a129d98ca12ce5f8cdf6e4ef6972f19fdd",
        listed="2026-12-03",
    ),
    Vendor(
        name="sparkfun",
        org="sparkfun",
        prefix="SparkFun",
        vendor_words=("sparkfun",),
        # board_sources.py's SparkFun rows: "one repository per board", and
        # nothing in a name marks which repositories those are (OH-283).
        cad_words=(),
        sha256="fc72c1a0a8a95a98ff254f23ee2b80222f25dc97fafb1ea5b081676b6d074e8f",
        listed="2026-12-18",
        marker="tree",
    ),
)


def vendor(name: str) -> Vendor:
    """The row named, or refuse naming the ones there are."""
    for row in VENDORS:
        if row.name == name:
            return row
    raise DiscoveryError(f"no vendor {name!r}; known: {', '.join(v.name for v in VENDORS)}")


def words(text: str, drop: typing.Iterable[str] = ()) -> tuple[str, ...]:
    """`text`'s runs of letters and of digits, lowercased, less `drop`, sorted."""
    dropped = set(drop)
    return tuple(sorted(
        word for word in re.findall(r"[a-z]+|[0-9]+", text.lower()) if word not in dropped
    ))


class Repository(typing.NamedTuple):
    name: str
    url: str
    fork: bool
    archived: bool
    #: GitHub's own licence detection, its SPDX id, or None where it found
    #: no licence file at all.
    detected: str | None


class Tree(typing.NamedTuple):
    commit: str
    paths: tuple[str, ...]


class Listing(typing.NamedTuple):
    repositories: tuple[Repository, ...]
    trees: dict[str, Tree]


class Name(typing.NamedTuple):
    """One of a vendor's statements of which board a repository is."""

    repository: Repository
    #: "repository name" or "board file title".
    kind: str
    #: What was read: the repository's name, or the board file's path.
    text: str
    #: Its words, as `words` reads them with the vendor's and PCB words dropped.
    key: tuple[str, ...]


class Board(typing.NamedTuple):
    """One `boards.txt` entry naming a vendor's board, and what it builds."""

    package: str
    board: str
    name: str
    variant: str
    chips: tuple[str, ...]


class Join(typing.NamedTuple):
    key: tuple[str, ...]
    repositories: tuple[Repository, ...]
    boards: tuple[Board, ...]
    #: The repositories' names that read `key`: what the join matched.
    names: tuple[Name, ...] = ()
    #: Other names of the same repositories, reading a different key that a
    #: board also reads: the repository's own statements disagree.
    disagreeing: tuple[Name, ...] = ()

    @property
    def ambiguous(self) -> bool:
        return len(self.repositories) > 1 or bool(self.disagreeing) or len({
            (board.package, board.variant) for board in self.boards
        }) > 1


class Result(typing.NamedTuple):
    joined: tuple[Join, ...]
    cad_only: tuple[Repository, ...]
    variant_only: tuple[Board, ...]


# -- the listing --------------------------------------------------------------


def serialise(listing: Listing) -> bytes:
    """The listing's one byte form, which its pin is a hash of."""
    return (json.dumps({
        "repositories": [repo._asdict() for repo in sorted(listing.repositories)],
        "trees": {name: {"commit": tree.commit, "paths": sorted(tree.paths)}
                  for name, tree in sorted(listing.trees.items())},
    }, indent=1, sort_keys=True) + "\n").encode()


def listing_path(row: Vendor, root: pathlib.Path = REPO) -> pathlib.Path:
    return root / LISTINGS / f"{row.name}.json"


def load(row: Vendor, root: pathlib.Path = REPO) -> Listing:
    """The pinned listing from disk, or refuse saying why. No network."""
    path = listing_path(row, root)
    if not path.is_file():
        raise DiscoveryError(
            f"{path.relative_to(root).as_posix()} is not on disk; run "
            f"`python tools/discover_boards.py {row.name} --fetch`"
        )
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != row.sha256:
        raise DiscoveryError(
            f"{path.relative_to(root).as_posix()} has sha256 {digest}, and "
            f"VENDORS pins {row.sha256 or 'none'} for {row.name}: a listing "
            f"that changed is re-pinned in tools/discover_boards.py, not read"
        )
    parsed = json.loads(data)
    return Listing(
        tuple(Repository(**repo) for repo in parsed["repositories"]),
        {name: Tree(tree["commit"], tuple(tree["paths"]))
         for name, tree in parsed["trees"].items()},
    )


def _get(url: str) -> tuple[list, str | None]:
    """One page of a GitHub API listing, and the next page's URL."""
    request = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=60) as response:
        links = response.headers.get("Link") or ""
        following = re.search(r'<([^>]+)>;\s*rel="next"', links)
        return json.load(response), following.group(1) if following else None


def list_repositories(row: Vendor) -> tuple[Repository, ...]:
    """Every public repository of the organisation, through GitHub's API."""
    found: list[Repository] = []
    url: str | None = f"{API}/orgs/{row.org}/repos?type=public&per_page=100"
    while url:
        page, url = _get(url)
        found += [
            Repository(repo["name"], repo["html_url"], repo["fork"], repo["archived"],
                       (repo.get("license") or {}).get("spdx_id"))
            for repo in page
        ]
    return tuple(found)


def read_tree(url: str) -> Tree:
    """A repository's file paths at its head commit, from a blobless clone."""
    with tempfile.TemporaryDirectory() as scratch:
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
             "--bare", url + ".git", scratch],
            check=True, capture_output=True,
        )
        # UTF-8, which is what git writes for a path it does not quote, and
        # not the locale's code page, which text=True alone decodes in: cp949
        # on the Windows machine that found it mangled a non-ASCII name.
        def git(*args: str) -> str:
            return subprocess.run(["git", "-C", scratch, *args], check=True,
                                  capture_output=True, text=True,
                                  encoding="utf-8").stdout
        # A repository nobody has pushed to has no commit and so no tree:
        # sparkfun/pxt-gator-faker is one (OH-283), and reading SparkFun means
        # reading every repository it owns. It states no file at all.
        if subprocess.run(["git", "-C", scratch, "rev-parse", "--verify", "--quiet",
                           "HEAD^{commit}"], capture_output=True).returncode != 0:
            return Tree("", ())
        # -z, so a path git would quote -- a space is fine, a non-ASCII
        # letter is not -- is read as the vendor wrote it.
        return Tree(git("rev-parse", "HEAD").strip(),
                    tuple(path for path in
                          git("ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0")
                          if path))


def has_board_file(tree: Tree | None) -> bool:
    """Whether a tree holds a board file, at any depth."""
    return tree is not None and any(path.lower().endswith(BOARD_FILES)
                                    for path in tree.paths)


def pcb_repositories(row: Vendor, repositories: typing.Iterable[Repository],
                     trees: typing.Mapping[str, Tree] | None = None,
                     ) -> tuple[Repository, ...]:
    """The vendor's own PCB repositories, by the mark its row states.

    "name": a name holding one of its CAD words. "tree": a board file in the
    repository's tree in `trees`; a repository whose tree was not read is
    never one, since nothing then says it is. A fork is somebody else's copy;
    the vendor states its own boards.
    """
    own = [repo for repo in repositories if not repo.fork]
    if row.marker == "tree":
        trees = trees or {}
        return tuple(repo for repo in own if has_board_file(trees.get(repo.name)))
    if row.marker != "name":
        raise DiscoveryError(f"{row.name}: no PCB mark {row.marker!r}; "
                             f"known: 'name', 'tree'")
    return tuple(repo for repo in own if set(words(repo.name)) & set(row.cad_words))


def candidates(row: Vendor, repositories: typing.Iterable[Repository]) -> tuple[Repository, ...]:
    """The repositories whose trees a fetch reads: every one a name marks, or,
    where the tree is the mark, every repository the vendor owns."""
    if row.marker == "tree":
        return tuple(repo for repo in repositories if not repo.fork)
    return pcb_repositories(row, repositories)


def fetch(row: Vendor, bsp: pathlib.Path,
          root: pathlib.Path = REPO) -> tuple[pathlib.Path, str]:
    """List the organisation again and read each PCB repository's tree;
    return where the listing was written and its sha256.

    A listing that is not the pinned one is written beside the pinned file,
    as `<vendor>.json.new`, and never over it: the replay keeps reading what
    was pinned until the pin is edited and the new file moved over it.
    """
    # Refuses before any network call if the variants are not on disk.
    read_boards(row, bsp)
    try:
        repositories = list_repositories(row)
        trees = {repo.name: read_tree(repo.url)
                 for repo in candidates(row, repositories)}
    except (OSError, subprocess.CalledProcessError) as exc:
        said = getattr(exc, "stderr", None)
        said = said.decode(errors="replace").strip() if isinstance(said, bytes) else said
        raise DiscoveryError(f"listing {row.org} failed, nothing written: "
                             f"{said or exc}") from exc
    data = serialise(Listing(repositories, trees))
    digest = hashlib.sha256(data).hexdigest()
    path = listing_path(row, root)
    if digest != row.sha256:
        path = path.with_name(path.name + ".new")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path, digest


# -- the variants -------------------------------------------------------------


def read_boards(row: Vendor, bsp: pathlib.Path) -> tuple[Board, ...]:
    """Every `boards.txt` entry, in each flat package, named as `row`'s."""
    missing = [bsp / package / "boards.txt" for package in board_manifest.FLAT_PACKAGES
               if not (bsp / package / "boards.txt").is_file()]
    if missing:
        raise DiscoveryError(
            "not on disk, so no variant is read: "
            + ", ".join(path.as_posix() for path in missing)
            + "; run `python tools/import_pindefs.py --fetch`"
        )
    found: list[Board] = []
    for package, key in board_manifest.FLAT_PACKAGES.items():
        table = bsp / package / "boards.txt"
        names: dict[str, str] = {}
        variants: dict[str, str] = {}
        for line in table.read_text(encoding="utf-8", errors="replace").splitlines():
            field, _, value = line.strip().partition("=")
            board, _, rest = field.partition(".")
            if rest == "name":
                names[board] = value.strip()
            elif rest == "build.variant":
                variants[board] = value.strip()
        for board, name in names.items():
            if name.startswith(row.prefix) and board in variants:
                chips = board_manifest.chips_building(table, variants[board], key)
                found.append(Board(package, board, name, variants[board], tuple(sorted(chips))))
    return tuple(found)


# -- the join -----------------------------------------------------------------


def stated_names(row: Vendor, repo: Repository, tree: Tree | None) -> tuple[Name, ...]:
    """Every name the vendor gives `repo`: its own, then each board file's title.

    A title is the board file's name less its suffix, read from the tree in the
    listing; a repository whose tree is not in the listing states its name only.
    """
    drop = (*row.vendor_words, *row.cad_words)
    found = [Name(repo, "repository name", repo.name, words(repo.name, drop))]
    for path in sorted(tree.paths if tree else ()):
        if path.lower().endswith(BOARD_FILES):
            title = pathlib.PurePosixPath(path).name.rpartition(".")[0]
            found.append(Name(repo, "board file title", path, words(title, drop)))
    return tuple(found)


def join(row: Vendor, listing: Listing, boards: typing.Iterable[Board]) -> Result:
    """Meet the listing's PCB repositories and the boards on equal words.

    Only a repository the listing holds can be joined: its keys are computed
    from its name and its board files' titles in the listing, and from nothing
    else.
    """
    by_key: dict[tuple[str, ...], list[Name]] = {}
    for repo in pcb_repositories(row, listing.repositories, listing.trees):
        for name in stated_names(row, repo, listing.trees.get(repo.name)):
            if name.key:
                by_key.setdefault(name.key, []).append(name)
    boards_by_key: dict[tuple[str, ...], list[Board]] = {}
    unkeyed: list[Board] = []
    for board in boards:
        key = words(board.name, row.vendor_words)
        (boards_by_key.setdefault(key, []) if key else unkeyed).append(board)
    matched = sorted(by_key.keys() & boards_by_key.keys())
    joined: list[Join] = []
    for key in matched:
        names = tuple(by_key[key])
        repositories = tuple(dict.fromkeys(name.repository for name in names))
        joined.append(Join(
            key, repositories, tuple(boards_by_key[key]), names,
            tuple(other for elsewhere in matched if elsewhere != key
                  for other in by_key[elsewhere] if other.repository in repositories),
        ))
    held = {repo for each in joined for repo in each.repositories}
    return Result(
        tuple(joined),
        tuple(dict.fromkeys(
            name.repository for key in sorted(by_key.keys() - boards_by_key.keys())
            for name in by_key[key] if name.repository not in held
        )),
        tuple(unkeyed) + tuple(board for key in sorted(boards_by_key.keys() - by_key.keys())
                               for board in boards_by_key[key]),
    )


# -- the report ---------------------------------------------------------------


def _norm(chip: str) -> str:
    return chip.lower().replace("-", "")


def _cited(names: typing.Iterable[Name]) -> str:
    """`names` as each is printed: what kind of name, and what was read."""
    return ", ".join(f"{name.kind} {name.text!r}" for name in names)


def licence_files(tree: Tree) -> tuple[str, ...]:
    """Licence files at the root of one repository's own tree."""
    return tuple(path for path in tree.paths
                 if "/" not in path and _LICENCE.fullmatch(path))


def describe(row: Vendor, joined: Join, listing: Listing,
             verified: typing.Iterable[str]) -> list[str]:
    """A joined candidate, each claim beside what it was read from."""
    verified = {_norm(chip) for chip in verified}
    # Not ambiguous, so one repository; and every board builds one variant,
    # each named on the matched line because each is a match.
    repo = joined.repositories[0]
    board = joined.boards[0]
    dropped = ", ".join(repr(word) for word in (*row.vendor_words, *row.cad_words))
    entries = " and ".join(f"{each.package}/boards.txt {each.board}.name={each.name!r}"
                           for each in joined.boards)
    lines = [
        f"  {board.name} <- {repo.name}",
        f"    matched: {_cited(joined.names)} and {entries}, all reading "
        f"{' '.join(joined.key)!r} once {dropped} are dropped",
    ]
    lines += [f"    not matched: {name.kind} {name.text!r} reads {' '.join(name.key) or 'nothing'!r}"
              for name in stated_names(row, repo, listing.trees.get(repo.name))
              if name not in joined.names]
    lines.append(f"    variant: {board.package}/variants/{board.variant}")
    chips = sorted({chip for each in joined.boards for chip in each.chips})
    reach = ("firmware runs on it: catalogue.FIRMWARE_VERIFIED names it"
             if any(_norm(chip) in verified for chip in chips) else
             "not in catalogue.FIRMWARE_VERIFIED: reaches three layers")
    lines.append(f"    chip: {', '.join(chips) or 'none built'} -- {reach}")
    tree = listing.trees.get(repo.name)
    if tree is None:
        lines.append("    tree: not in the pinned listing, so no CAD or licence file "
                     "is named; run --fetch")
    else:
        cad = [path for path in tree.paths if path.lower().endswith(BOARD_FILES)]
        sch = [path for path in tree.paths if path.lower().endswith(SCHEMATICS)]
        lic = licence_files(tree)
        lines += [
            f"    board file: {', '.join(map(repr, cad)) or 'none in the tree'} "
            f"(tree at {tree.commit[:12]})",
            f"    schematic: {', '.join(map(repr, sch)) or 'none in the tree'}",
            f"    licence file: {', '.join(lic) or 'none in this repository tree'} "
            f"(GitHub detects {repo.detected or 'no licence'}; not inherited from "
            f"the organisation)",
        ]
    known = {source.fetch.url.lower().removesuffix(".git"): source.name
             for source in board_sources.SOURCES}
    if repo.url.lower() in known:
        lines.append(f"    already a source: tools/board_sources.py {known[repo.url.lower()]!r}")
    return lines


def report(row: Vendor, listing: Listing, result: Result,
           verified: typing.Iterable[str]) -> list[str]:
    verified = tuple(verified)
    clean = [each for each in result.joined if not each.ambiguous]
    ambiguous = [each for each in result.joined if each.ambiguous]
    lines = [f"{row.name}: {len(listing.repositories)} repositories under "
             f"org:{row.org}, listed {row.listed or 'unpinned'}",
             "", f"joined ({len(clean)}):"]
    for each in clean:
        lines += describe(row, each, listing, verified)
    lines += ["", f"ambiguous, so not joined ({len(ambiguous)}):"]
    for each in ambiguous:
        lines.append(
            f"  {' '.join(each.key)!r}: repositories "
            f"{', '.join(repo.name for repo in each.repositories)}; boards "
            f"{', '.join(f'{b.package}/{b.board} ({b.variant})' for b in each.boards)}"
        )
        for repo in each.repositories:
            elsewhere = [name for name in each.disagreeing if name.repository == repo]
            if elsewhere:
                here = [name for name in each.names if name.repository == repo]
                lines.append(
                    f"    {repo.name}'s names disagree: {_cited(here)} "
                    f"read{'s' if len(here) == 1 else ''} {' '.join(each.key)!r}; "
                    + "; ".join(f"{name.kind} {name.text!r} reads {' '.join(name.key)!r}"
                                for name in elsewhere)
                )
    lines += ["", f"CAD with no variant ({len(result.cad_only)}):"]
    lines += [f"  {repo.name}" for repo in result.cad_only]
    lines += ["", f"variant with no CAD ({len(result.variant_only)}):"]
    lines += [f"  {board.name} -- {board.package}/variants/{board.variant}"
              for board in result.variant_only]
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("vendor", nargs="?")
    parser.add_argument("--list", action="store_true", help="the vendors known")
    parser.add_argument("--fetch", action="store_true",
                        help="list the organisation again and print the new pin")
    args = parser.parse_args(argv)
    if args.list or not args.vendor:
        print("\n".join(row.name for row in VENDORS))
        return 0
    from tools import import_pindefs
    from webui.boards import catalogue

    try:
        row = vendor(args.vendor)
    except DiscoveryError as exc:
        parser.error(str(exc))
    try:
        if args.fetch:
            path, digest = fetch(row, import_pindefs.BSP_DIR, REPO)
            print(f"wrote {path.relative_to(REPO).as_posix()}, sha256 {digest}")
            if digest != row.sha256:
                print(f"not the pinned listing, which is left as it was: to re-pin, "
                      f"set VENDORS' {row.name} sha256 (now {row.sha256 or 'none'}) "
                      f"to this one and move the .new file over it")
                return 1
        listing = load(row, REPO)
        result = join(row, listing, read_boards(row, import_pindefs.BSP_DIR))
    except DiscoveryError as exc:
        print(f"SKIPPED: {exc}", file=sys.stderr)
        return 3
    print("\n".join(report(row, listing, result, catalogue.FIRMWARE_VERIFIED)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
