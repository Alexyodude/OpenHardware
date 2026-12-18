# OpenHardware - tests for joining a vendor's PCB repositories to BSP variants.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

import hashlib
import json
import os
import pathlib
import subprocess
import sys
import urllib.error

import pytest

from tools import board_manifest, discover_boards
from tools.discover_boards import (
    DiscoveryError,
    Listing,
    Repository,
    Tree,
    join,
    load,
    read_boards,
    report,
    serialise,
    words,
)

ROW = discover_boards.vendor("adafruit")
GH = "https://github.com/adafruit/"
REPO = pathlib.Path(__file__).resolve().parents[2]


def _repo(name, fork=False, detected=None):
    return Repository(name, GH + name, fork, False, detected)


#: Two packages, because read_boards reads every flat package the manifest
#: knows and refuses if one is missing.
ESP32 = """\
adafruit_feather_esp32c6.name=Adafruit Feather ESP32-C6
adafruit_feather_esp32c6.build.variant=adafruit_feather_esp32c6
adafruit_feather_esp32c6.build.mcu=esp32c6
adafruit_metro_esp32s3.name=Adafruit Metro ESP32-S3
adafruit_metro_esp32s3.build.variant=adafruit_metro_esp32s3
adafruit_metro_esp32s3.build.mcu=esp32s3
adafruit_matrixportal_esp32s3.name=Adafruit MatrixPortal ESP32-S3
adafruit_matrixportal_esp32s3.build.variant=adafruit_matrixportal_esp32s3
adafruit_matrixportal_esp32s3.build.mcu=esp32s3
esp32c6.name=ESP32C6 Dev Module
esp32c6.build.variant=esp32c6
esp32c6.build.mcu=esp32c6
"""
PICO = """\
adafruit_kb2040.name=Adafruit KB2040
adafruit_kb2040.build.variant=adafruit_kb2040
adafruit_kb2040.build.chip=rp2040
adafruit_kb2040b.name=Adafruit KB2040
adafruit_kb2040b.build.variant=adafruit_kb2040_b
adafruit_kb2040b.build.chip=rp2040
adafruit_bare.name=Adafruit
adafruit_bare.build.variant=adafruit_bare
adafruit_bare.build.chip=rp2040
"""


def _bsp(tmp_path: pathlib.Path) -> pathlib.Path:
    bsp = tmp_path / "bsp"
    for package, text in zip(board_manifest.FLAT_PACKAGES, (ESP32, PICO)):
        (bsp / package).mkdir(parents=True)
        (bsp / package / "boards.txt").write_text(text, encoding="utf-8")
    return bsp


LISTING = Listing(
    (
        _repo("Adafruit-ESP32-C6-Feather-PCB", detected="NOASSERTION"),
        _repo("Adafruit-Metro-ESP32-S3-PCB"),
        # A fork is somebody else's copy, so it reads as nothing here.
        _repo("Adafruit-MatrixPortal-ESP32-S3-PCB", fork=True),
        # Not a PCB repository: its name holds no CAD word.
        _repo("Adafruit_CircuitPython_KB2040"),
        _repo("Adafruit-Ghost-Board-PCB"),
    ),
    {
        "Adafruit-ESP32-C6-Feather-PCB": Tree("a" * 40, (
            "license.txt", "README.md",
            "Adafruit ESP32-C6 Feather.brd", "Adafruit ESP32-C6 Feather.sch",
        )),
        "Adafruit-Metro-ESP32-S3-PCB": Tree("b" * 40, (
            "Rev B/Adafruit Metro ESP32-S3.brd", "docs/LICENSE.md",
        )),
        # Every PCB repository's tree is read, joined or not (OH-284).
        "Adafruit-Ghost-Board-PCB": Tree("d" * 40, ("Adafruit Ghost Board.brd",)),
    },
)


def _result(tmp_path, listing=LISTING):
    return join(ROW, listing, read_boards(ROW, _bsp(tmp_path)))


def _pinned(tmp_path, listing=LISTING):
    """Write `listing` under a scratch root; the vendor row pinning it."""
    data = serialise(listing)
    path = discover_boards.listing_path(ROW, tmp_path)
    path.parent.mkdir(parents=True)
    path.write_bytes(data)
    return ROW._replace(sha256=hashlib.sha256(data).hexdigest())


def test_words_ignore_order_case_and_punctuation_and_nothing_else():
    assert words("Adafruit-ESP32-C6-Feather-PCB", ("adafruit", "pcb")) == \
        words("Adafruit Feather ESP32-C6", ("adafruit",))
    # A digit run is a word, so a C3 is never a C6.
    assert words("Feather ESP32-C3") != words("Feather ESP32-C6")
    assert words("Feather ESP32-C6 Rev B") != words("Feather ESP32-C6")


def test_a_join_names_the_repository_and_the_boards_txt_line_it_matched(tmp_path):
    result = _result(tmp_path)
    joined = {each.repositories[0].name: each for each in result.joined}
    feather = joined["Adafruit-ESP32-C6-Feather-PCB"]
    assert not feather.ambiguous
    assert [b.board for b in feather.boards] == ["adafruit_feather_esp32c6"]
    text = "\n".join(discover_boards.describe(ROW, feather, LISTING, ["ESP32-C6"]))
    assert "repository name 'Adafruit-ESP32-C6-Feather-PCB'" in text
    assert "arduino-esp32/boards.txt adafruit_feather_esp32c6.name='Adafruit Feather ESP32-C6'" in text
    assert "variant: arduino-esp32/variants/adafruit_feather_esp32c6" in text
    assert "'Adafruit ESP32-C6 Feather.brd'" in text
    assert "'Adafruit ESP32-C6 Feather.sch'" in text
    assert "licence file: license.txt" in text
    assert "GitHub detects NOASSERTION" in text
    assert "firmware runs on it" in text


def test_a_name_the_listing_does_not_hold_is_never_joined(tmp_path):
    # The DONE WHEN test: every joined repository is one the listing holds,
    # and a board whose words no listed PCB repository reads is listed as a
    # variant with no CAD, not joined to anything.
    result = _result(tmp_path)
    held = set(LISTING.repositories)
    for each in result.joined:
        assert set(each.repositories) <= held
    variant_only = {b.board for b in result.variant_only}
    # No repository at all; and one that is not a PCB repository.
    assert "adafruit_kb2040" in variant_only and "adafruit_kb2040b" in variant_only
    # A fork of the board's PCB is not the vendor's own.
    assert "adafruit_matrixportal_esp32s3" in variant_only
    # Not the vendor's: its name does not start with the vendor's prefix.
    assert "esp32c6" not in {b.board for b in read_boards(ROW, tmp_path / "bsp")}
    joined = {b.board for each in result.joined for b in each.boards}
    assert joined == {"adafruit_feather_esp32c6", "adafruit_metro_esp32s3"}
    # And removing the repository from the listing removes the join.
    without = Listing(
        tuple(r for r in LISTING.repositories if r.name != "Adafruit-Metro-ESP32-S3-PCB"),
        LISTING.trees,
    )
    result = join(ROW, without, read_boards(ROW, tmp_path / "bsp"))
    assert "adafruit_metro_esp32s3" in {b.board for b in result.variant_only}
    assert "adafruit_metro_esp32s3" not in {
        b.board for each in result.joined for b in each.boards
    }


def test_cad_with_no_variant_is_listed(tmp_path):
    result = _result(tmp_path)
    assert [r.name for r in result.cad_only] == ["Adafruit-Ghost-Board-PCB"]


def test_an_empty_name_never_joins(tmp_path):
    listing = Listing(LISTING.repositories + (_repo("Adafruit-PCB"),), LISTING.trees)
    result = _result(tmp_path, listing)
    assert "adafruit_bare" in {b.board for b in result.variant_only}
    assert all(each.key for each in result.joined)
    assert "Adafruit-PCB" not in {r.name for r in result.cad_only}


def test_two_variants_reading_one_name_are_ambiguous_and_neither_is_chosen(tmp_path):
    listing = Listing(LISTING.repositories + (_repo("Adafruit-KB2040-PCB"),), LISTING.trees)
    result = _result(tmp_path, listing)
    (kb2040,) = [each for each in result.joined if each.key == ("2040", "kb")]
    assert kb2040.ambiguous
    lines = report(ROW, listing, result, [])
    joined = lines[lines.index(next(l for l in lines if l.startswith("joined"))):
                   lines.index(next(l for l in lines if l.startswith("ambiguous")))]
    assert not any("KB2040" in line for line in joined)
    (line,) = [l for l in lines if l.startswith("  '2040 kb'")]
    assert "adafruit_kb2040 (adafruit_kb2040)" in line and "adafruit_kb2040b (adafruit_kb2040_b)" in line


def test_two_repositories_reading_one_name_are_ambiguous(tmp_path):
    listing = Listing(
        LISTING.repositories + (_repo("Adafruit-Feather-ESP32-C6-PCBs"),), LISTING.trees
    )
    result = _result(tmp_path, listing)
    (feather,) = [each for each in result.joined if "feather" in each.key]
    assert feather.ambiguous and len(feather.repositories) == 2
    lines = report(ROW, listing, result, [])
    assert not any(l.startswith("  Adafruit Feather ESP32-C6 <-") for l in lines)


def test_a_chip_not_firmware_verified_reaches_three_layers(tmp_path):
    result = _result(tmp_path)
    (metro,) = [each for each in result.joined if "metro" in each.key]
    text = "\n".join(discover_boards.describe(ROW, metro, LISTING, ["ESP32-C6", "RP2040"]))
    assert "chip: esp32s3" in text
    assert "not in catalogue.FIRMWARE_VERIFIED: reaches three layers" in text


def test_the_licence_is_the_repository_s_own_and_never_inherited(tmp_path):
    result = _result(tmp_path)
    (metro,) = [each for each in result.joined if "metro" in each.key]
    text = "\n".join(discover_boards.describe(ROW, metro, LISTING, []))
    # docs/LICENSE.md is not at the root; the sibling's license.txt is not its.
    assert "licence file: none in this repository tree" in text
    assert "GitHub detects no licence" in text
    assert "not inherited from the organisation" in text


def test_a_pinned_listing_replays_with_no_network(tmp_path, monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("replay touched the network")
    for name in ("_get", "list_repositories", "read_tree"):
        monkeypatch.setattr(discover_boards, name, refuse)
    monkeypatch.setattr(discover_boards.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(discover_boards.subprocess, "run", refuse)
    row = _pinned(tmp_path)
    replayed = load(row, tmp_path)
    assert serialise(replayed) == serialise(LISTING)
    assert {r.name for r in replayed.repositories} == {r.name for r in LISTING.repositories}


def test_a_listing_that_is_not_the_pinned_one_is_refused(tmp_path):
    row = _pinned(tmp_path)
    path = discover_boards.listing_path(row, tmp_path)
    path.write_bytes(path.read_bytes().replace(b"Ghost", b"Ghast"))
    with pytest.raises(DiscoveryError, match="re-pinned"):
        load(row, tmp_path)
    with pytest.raises(DiscoveryError, match="re-pinned"):
        load(ROW._replace(sha256=""), tmp_path)


def test_a_missing_listing_or_bsp_says_how_to_fetch_it(tmp_path):
    with pytest.raises(DiscoveryError, match="--fetch"):
        load(ROW, tmp_path)
    with pytest.raises(DiscoveryError, match="import_pindefs.py --fetch"):
        read_boards(ROW, tmp_path / "nothing")


def test_every_vendor_pins_its_listing():
    for row in discover_boards.VENDORS:
        assert len(row.sha256) == 64 and row.listed, row.name


def _offline_fetch(monkeypatch, repositories):
    """`fetch` reading `repositories` and LISTING's trees, with no network."""
    trees = {GH + name: tree for name, tree in LISTING.trees.items()}
    monkeypatch.setattr(discover_boards, "list_repositories", lambda row: repositories)
    monkeypatch.setattr(discover_boards, "read_tree",
                        lambda url: trees.get(url, Tree("e" * 40, ())))


def test_a_fetch_never_overwrites_the_pinned_listing(tmp_path, monkeypatch):
    row = _pinned(tmp_path)
    pinned = discover_boards.listing_path(row, tmp_path)
    before = pinned.read_bytes()
    # The same listing read again is the pinned one, byte for byte.
    _offline_fetch(monkeypatch, LISTING.repositories)
    path, digest = discover_boards.fetch(row, _bsp(tmp_path), tmp_path)
    assert (path, digest) == (pinned, row.sha256) and pinned.read_bytes() == before
    # A listing that changed is written beside it, and the pin still replays.
    _offline_fetch(monkeypatch, LISTING.repositories + (_repo("Adafruit-New-Board-PCB"),))
    path, digest = discover_boards.fetch(row, tmp_path / "bsp", tmp_path)
    assert path.name == "adafruit.json.new" and digest != row.sha256
    assert pinned.read_bytes() == before
    assert serialise(load(row, tmp_path)) == serialise(LISTING)


def test_a_fetch_that_cannot_reach_github_says_so_and_writes_nothing(tmp_path, monkeypatch):
    def unreachable(row):
        raise urllib.error.URLError("no route to host")
    monkeypatch.setattr(discover_boards, "list_repositories", unreachable)
    with pytest.raises(DiscoveryError, match="no route to host"):
        discover_boards.fetch(ROW, _bsp(tmp_path), tmp_path)
    assert not discover_boards.listing_path(ROW, tmp_path).parent.exists()


def _vendor_repository(tmp_path):
    """A bare repository holding one board file with a non-ASCII name."""
    work = tmp_path / "Adafruit-Ä-PCB"
    name = "Adafruit Ä Feather.brd"
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C"]
    discover_boards.subprocess.run(["git", "init", "-q", str(work)], check=True)
    (work / name).write_text("x", encoding="utf-8")
    discover_boards.subprocess.run([*git, str(work), "add", "."], check=True)
    discover_boards.subprocess.run([*git, str(work), "commit", "-qm", "x"], check=True)
    discover_boards.subprocess.run(
        ["git", "clone", "-q", "--bare", str(work), str(work) + ".git"], check=True)
    return work, name


def test_a_tree_s_paths_are_read_as_the_vendor_wrote_them(tmp_path):
    # git quotes a non-ASCII path unless asked not to; a quoted path is a
    # board file named in octal escapes.
    work, name = _vendor_repository(tmp_path)
    assert discover_boards.read_tree(work.as_uri()).paths == (name,)


def test_a_tree_s_paths_are_read_as_utf_8_whatever_the_locale(tmp_path):
    # OH-314: git writes UTF-8 with core.quotepath off, and text=True decodes
    # in the locale's code page -- cp949 on the Windows machine that found it,
    # where the name above came back mangled. The test above cannot see that
    # on a UTF-8 locale, so this reads the same tree in a Python whose locale
    # is C with neither coercion nor UTF-8 mode, which decodes as ASCII.
    work, name = _vendor_repository(tmp_path)
    env = {**os.environ, "LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    read = subprocess.run(
        [sys.executable, "-c",
         "import json, sys\n"
         "from tools import discover_boards\n"
         "print(json.dumps(discover_boards.read_tree(sys.argv[1]).paths))",
         work.as_uri()],
        cwd=REPO, env=env, capture_output=True, text=True, encoding="utf-8")
    assert read.returncode == 0, read.stderr
    assert tuple(json.loads(read.stdout)) == (name,)


def test_an_empty_repository_reads_as_a_tree_with_no_commit_and_no_file(tmp_path):
    # OH-283: a vendor whose tree is the mark has every repository read, and
    # one nobody has pushed to (sparkfun/pxt-gator-faker) has no HEAD; that
    # ended the whole fetch, and now it states nothing and is no board.
    empty = tmp_path / "Empty"
    subprocess.run(["git", "init", "-q", "--bare", str(empty) + ".git"], check=True)
    assert discover_boards.read_tree(empty.as_uri()) == Tree("", ())
    assert not discover_boards.has_board_file(Tree("", ()))


def test_every_board_a_join_matched_is_named(tmp_path):
    feather = next(each for each in _result(tmp_path).joined if "feather" in each.key)
    twin = feather.boards[0]._replace(board="adafruit_feather_esp32c6_n4")
    both = feather._replace(boards=(feather.boards[0], twin))
    assert not both.ambiguous
    (matched,) = [line for line in discover_boards.describe(ROW, both, LISTING, [])
                  if "matched:" in line]
    assert "adafruit_feather_esp32c6.name=" in matched
    assert "adafruit_feather_esp32c6_n4.name=" in matched


def test_licence_files_are_read_at_the_root_by_their_name():
    tree = Tree("c" * 40, ("LICENSE", "COPYING.md", "LICENSE-CC-BY-SA.txt", "licence_hw",
                           "docs/LICENSE", "licenses.txt", "README.md"))
    assert discover_boards.licence_files(tree) == \
        ("LICENSE", "COPYING.md", "LICENSE-CC-BY-SA.txt", "licence_hw")


def test_main_replays_the_pinned_listing_offline(tmp_path, monkeypatch, capsys):
    from tools import import_pindefs
    row = _pinned(tmp_path)
    monkeypatch.setattr(discover_boards, "VENDORS", (row,))
    monkeypatch.setattr(discover_boards, "REPO", tmp_path)
    monkeypatch.setattr(import_pindefs, "BSP_DIR", _bsp(tmp_path))
    def refuse(*args, **kwargs):
        raise AssertionError("replay touched the network")
    monkeypatch.setattr(discover_boards.urllib.request, "urlopen", refuse)
    monkeypatch.setattr(discover_boards.subprocess, "run", refuse)
    assert discover_boards.main(["adafruit"]) == 0
    out = capsys.readouterr().out
    assert "joined (2):" in out and "CAD with no variant (1):" in out
    assert "Adafruit Feather ESP32-C6 <- Adafruit-ESP32-C6-Feather-PCB" in out
    # The replay names which of the vendor's names each join matched (OH-284).
    assert ("matched: repository name 'Adafruit-ESP32-C6-Feather-PCB', board file title "
            "'Adafruit ESP32-C6 Feather.brd' and arduino-esp32/boards.txt") in out


def test_main_exits_3_on_a_missing_listing_and_2_on_an_unknown_vendor(
        tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(discover_boards, "REPO", tmp_path)
    assert discover_boards.main(["adafruit"]) == 3
    assert "SKIPPED" in capsys.readouterr().err
    with pytest.raises(SystemExit) as exited:
        discover_boards.main(["nope"])
    assert exited.value.code == 2
    assert "no vendor 'nope'" in capsys.readouterr().err


#: A repository named differently from its boards.txt entry, as Adafruit's
#: HUZZAH32 is from 'Adafruit ESP32 Feather', whose board file is titled as
#: the boards.txt entry is.
MATRIXPORTAL = Listing(
    LISTING.repositories + (_repo("Adafruit-Matrix-Portal-S3-PCB"),),
    {**LISTING.trees, "Adafruit-Matrix-Portal-S3-PCB": Tree("f" * 40, (
        "LICENSE", "Adafruit MatrixPortal ESP32-S3.brd", "Adafruit MatrixPortal ESP32-S3.sch",
    ))},
)


def test_a_board_is_joined_on_its_board_file_title_and_cites_it(tmp_path):
    # The OH-284 DONE WHEN test: the repository's name reads '3 matrix portal
    # s', which no boards.txt name reads; its board file's own title reads what
    # 'Adafruit MatrixPortal ESP32-S3' reads, and that is the join.
    result = _result(tmp_path, MATRIXPORTAL)
    (portal,) = [each for each in result.joined if "matrixportal" in each.key]
    assert not portal.ambiguous
    assert [r.name for r in portal.repositories] == ["Adafruit-Matrix-Portal-S3-PCB"]
    assert [b.board for b in portal.boards] == ["adafruit_matrixportal_esp32s3"]
    assert [(n.kind, n.text) for n in portal.names] == \
        [("board file title", "Adafruit MatrixPortal ESP32-S3.brd")]
    assert "adafruit_matrixportal_esp32s3" not in {b.board for b in result.variant_only}
    assert "Adafruit-Matrix-Portal-S3-PCB" not in {r.name for r in result.cad_only}
    text = "\n".join(discover_boards.describe(ROW, portal, MATRIXPORTAL, []))
    assert ("matched: board file title 'Adafruit MatrixPortal ESP32-S3.brd' and "
            "arduino-esp32/boards.txt adafruit_matrixportal_esp32s3.name="
            "'Adafruit MatrixPortal ESP32-S3'") in text
    # The name that did not match is printed as not matched, never dropped.
    assert "not matched: repository name 'Adafruit-Matrix-Portal-S3-PCB' reads '3 matrix portal s'" in text


def test_a_board_file_title_alone_never_makes_a_pcb_repository(tmp_path):
    # Which repositories are Adafruit's PCBs is still the name's 'PCB'; a
    # library whose tree holds a .brd is not joined on that file's title.
    library = Listing(
        LISTING.repositories + (_repo("Adafruit_MatrixPortal_Library"),),
        {**LISTING.trees, "Adafruit_MatrixPortal_Library": Tree(
            "f" * 40, ("Adafruit MatrixPortal ESP32-S3.brd",))},
    )
    result = _result(tmp_path, library)
    assert "adafruit_matrixportal_esp32s3" in {b.board for b in result.variant_only}


def test_names_of_one_repository_that_disagree_are_ambiguous_and_neither_is_chosen(tmp_path):
    # The Metro repository's name reads the Metro; a board file in its tree is
    # titled as the Feather is. Neither name is preferred: both joins it would
    # make are printed as ambiguous, and the disagreement is printed.
    trees = dict(LISTING.trees)
    trees["Adafruit-Metro-ESP32-S3-PCB"] = Tree("b" * 40, (
        "Rev B/Adafruit Metro ESP32-S3.brd", "Adafruit Feather ESP32-C6.brd",
    ))
    listing = Listing(LISTING.repositories, trees)
    result = _result(tmp_path, listing)
    metro = next(each for each in result.joined if "metro" in each.key)
    feather = next(each for each in result.joined if "feather" in each.key)
    assert metro.ambiguous and feather.ambiguous
    assert [(n.kind, n.text) for n in metro.disagreeing] == \
        [("board file title", "Adafruit Feather ESP32-C6.brd")]
    lines = report(ROW, listing, result, [])
    joined = lines[lines.index(next(l for l in lines if l.startswith("joined"))):
                   lines.index(next(l for l in lines if l.startswith("ambiguous")))]
    assert joined == ["joined (0):", ""]
    text = "\n".join(lines)
    assert ("Adafruit-Metro-ESP32-S3-PCB's names disagree: repository name "
            "'Adafruit-Metro-ESP32-S3-PCB', board file title "
            "'Rev B/Adafruit Metro ESP32-S3.brd' read '3 32 esp metro s'; board file title "
            "'Adafruit Feather ESP32-C6.brd' reads '32 6 c esp feather'") in text


def test_a_fetch_reads_every_pcb_repository_s_tree_not_only_the_joined(tmp_path, monkeypatch):
    # A title join needs the tree before the join, so the fetch cannot choose
    # which trees to read by joining on the repository name first.
    read: list[str] = []
    trees = {GH + name: tree for name, tree in MATRIXPORTAL.trees.items()}
    monkeypatch.setattr(discover_boards, "list_repositories",
                        lambda row: MATRIXPORTAL.repositories)
    monkeypatch.setattr(discover_boards, "read_tree",
                        lambda url: read.append(url) or trees[url])
    path, _ = discover_boards.fetch(ROW, _bsp(tmp_path), tmp_path)
    # Not the fork, and not the repository with no PCB word in its name.
    assert sorted(read) == sorted(GH + name for name in (
        "Adafruit-ESP32-C6-Feather-PCB", "Adafruit-Metro-ESP32-S3-PCB",
        "Adafruit-Ghost-Board-PCB", "Adafruit-Matrix-Portal-S3-PCB"))
    assert "Adafruit-Matrix-Portal-S3-PCB" in json.loads(path.read_bytes())["trees"]


# --- SparkFun: a PCB repository is one whose tree holds a board file (OH-283) ---

SPARKFUN = discover_boards.vendor("sparkfun")
SF = "https://github.com/sparkfun/"


def _sf(name, fork=False):
    return Repository(name, SF + name, fork, False, None)


#: SparkFun's names mark nothing: a board and a library read alike, and only
#: the tree says which is which.
SF_LISTING = Listing(
    (
        _sf("SparkFun_Thing_Plus_ESP32_C6"),
        _sf("SparkFun_Qwiic_OLED_Arduino_Library"),
        _sf("SparkFun-Eagle-Libraries"),
        _sf("SparkFun_Schematic_Only"),
        _sf("SparkFun_KiCad_Board"),
        _sf("SparkFun_Forked_Board", fork=True),
        _sf("SparkFun_Unread"),
    ),
    {
        "SparkFun_Thing_Plus_ESP32_C6": Tree("1" * 40, (
            "LICENSE.md", "Hardware/Thing_Plus_ESP32_C6.brd",
            "Hardware/Thing_Plus_ESP32_C6.sch",
        )),
        "SparkFun_Qwiic_OLED_Arduino_Library": Tree("2" * 40, (
            "src/SparkFun_Qwiic_OLED.h", "library.properties",
        )),
        # A library of footprints is not a board.
        "SparkFun-Eagle-Libraries": Tree("3" * 40, ("SparkFun-Connectors.lbr",)),
        "SparkFun_Schematic_Only": Tree("4" * 40, ("Hardware/Thing.sch",)),
        "SparkFun_KiCad_Board": Tree("5" * 40, ("hw/Board.KiCad_PCB",)),
        "SparkFun_Forked_Board": Tree("6" * 40, ("Board.brd",)),
    },
)


def test_sparkfun_marks_a_pcb_repository_by_a_board_file_in_its_tree():
    """**The rule OH-283 asks a test to hold**: for a vendor whose names mark
    nothing, a repository is a PCB repository where its own tree holds a
    `.brd` or `.kicad_pcb` at any depth, whatever its name. A schematic alone
    or an EAGLE library is not one, a fork is somebody else's, and a
    repository whose tree the listing does not hold is never one."""
    assert SPARKFUN.marker == "tree" and SPARKFUN.cad_words == ()
    found = discover_boards.pcb_repositories(
        SPARKFUN, SF_LISTING.repositories, SF_LISTING.trees)
    assert [repo.name for repo in found] == [
        "SparkFun_Thing_Plus_ESP32_C6", "SparkFun_KiCad_Board"]


def test_adafruit_still_marks_a_pcb_repository_by_its_name():
    # The tree rule is SparkFun's: Adafruit's names say it, so a library
    # whose tree holds a .brd is still not one of Adafruit's PCBs.
    assert ROW.marker == "name"
    named = discover_boards.pcb_repositories(ROW, LISTING.repositories, LISTING.trees)
    assert {repo.name for repo in named} == {
        "Adafruit-ESP32-C6-Feather-PCB", "Adafruit-Metro-ESP32-S3-PCB", "Adafruit-Ghost-Board-PCB"}


def test_an_unknown_pcb_mark_is_refused_by_name():
    with pytest.raises(DiscoveryError, match="no PCB mark 'topic'"):
        discover_boards.pcb_repositories(ROW._replace(marker="topic"), LISTING.repositories)


def test_a_sparkfun_fetch_reads_every_tree_it_owns_and_joins_on_the_board_files(
        tmp_path, monkeypatch):
    """The fetch cannot choose trees by name, since no name marks a board: it
    reads the tree of every repository SparkFun owns, forks left out, and the
    join then meets the boards on the repository's name and its board files."""
    read: list[str] = []
    trees = {SF + name: tree for name, tree in SF_LISTING.trees.items()}
    monkeypatch.setattr(discover_boards, "list_repositories",
                        lambda row: SF_LISTING.repositories)
    monkeypatch.setattr(discover_boards, "read_tree",
                        lambda url: read.append(url) or trees.get(url, Tree("7" * 40, ())))
    bsp = tmp_path / "bsp"
    texts = ("sparkfun_esp32c6_thing_plus.name=SparkFun ESP32-C6 Thing Plus\n"
             "sparkfun_esp32c6_thing_plus.build.variant=sparkfun_esp32c6_thing_plus\n"
             "sparkfun_esp32c6_thing_plus.build.mcu=esp32c6\n", "")
    for package, text in zip(board_manifest.FLAT_PACKAGES, texts):
        (bsp / package).mkdir(parents=True)
        (bsp / package / "boards.txt").write_text(text, encoding="utf-8")
    path, digest = discover_boards.fetch(SPARKFUN, bsp, tmp_path)
    assert sorted(read) == sorted(SF + repo.name for repo in SF_LISTING.repositories
                                  if not repo.fork)
    data = json.loads(path.read_bytes())
    assert "SparkFun_Qwiic_OLED_Arduino_Library" in data["trees"]
    listing = Listing(
        tuple(Repository(**repo) for repo in data["repositories"]),
        {name: Tree(tree["commit"], tuple(tree["paths"])) for name, tree in data["trees"].items()})
    result = join(SPARKFUN, listing, read_boards(SPARKFUN, bsp))
    assert [(each.repositories[0].name, [b.board for b in each.boards])
            for each in result.joined] == [
        ("SparkFun_Thing_Plus_ESP32_C6", ["sparkfun_esp32c6_thing_plus"])]
    # Only the board repositories reach "CAD with no variant"; the library,
    # the schematic and the footprints never do.
    assert [repo.name for repo in result.cad_only] == ["SparkFun_KiCad_Board"]
