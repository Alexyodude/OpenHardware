#!/usr/bin/env python3
# OpenHardware - where each vendor's hardware files are, and what they contain.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Answer, for one named hardware source: what is in it, and how to get it.

`tools/get_seeed_hardware.sh` was one vendor hard-coded into one shell script
-- repository URL, library directory name and the `--all` flag all Seeed's.
A second vendor written that way is a second script and fifteen is fifteen, so
the vendor-specific part is moved into a table and the fetching is done once,
generically, by `tools/get_board_sources.py`.

**This table is the only hand-written thing here**, in the shape
`webui/boards/catalogue.py` uses for `CHIPS`, and for the same reason: what a
vendor publishes cannot be computed from this repository. It is a fact about
somebody else's git server. Every row cites the survey row it came from, and
`tests/rules/test_board_sources.py` checks the rows against that survey
whenever the survey is present — and says SKIPPED, loudly, when it is not.

## A row records what a vendor does *not* publish

The most decision-relevant thing the survey produced is a negative. Seeed --
the vendor this project already imports 25 boards from — publishes no
schematic, in any format, and no PCB layout at all. Only footprints and
symbols. A schema that can only describe what a vendor *has* would render that
as five empty fields and read as "not looked into yet", which is the opposite
of the truth.

So every artefact class carries `Published` **and** `Evidence`: `no` with
`ABSENT` means a complete listing was searched and it is not there, while a
missing row means nobody looked. Those are different claims and the gap
between them is where a survey stops being useful.

## A licence may belong to one repository rather than to a vendor

`Licence.sampled` exists because of a specific finding, and it is the reason
this is not a `dict[vendor, str]`. Seeed ships one repository for its whole
range, so its MIT covers everything fetched from it. Adafruit and SparkFun
ship **one repository per board** — 634 and 1,413 of them — and the survey
found a SparkFun board repository whose README points at a `LICENSE.md` that
the repository does not contain, while three sibling repositories have one.
The failure mode is not a vendor changing its mind; it is a single repository
missing a file. A registry that stored one licence per vendor would state
terms for 1,412 repositories it never opened, which is precisely the licence
claim `rules/licence-hygiene.md` says we have no right to make.

So a licence read from one sampled repository says so, and a caller that needs
the licence of a *different* board from that vendor is told to go and read it.
"""

from __future__ import annotations

import enum
import pathlib
import typing

#: Downloads land here, and it is git-ignored. See
#: `tools/get_board_sources.py` for why fetching rather than vendoring is the
#: boundary that makes this table able to cover vendors at all.
THIRD_PARTY = pathlib.Path("third_party")
#: The survey these rows are drawn from, marked unadopted in the manner of
#: `docs/research/peripheral-layer/`. Read by the drift test, never at runtime:
#: adopting research is a decision, and this table is where the decision is
#: written down.
SURVEY = pathlib.Path("docs/research/board-sources/sources.json")
#: The artefact classes a row must answer for, in report order. Named once so
#: the renderer and the drift test cannot disagree about what "all of them"
#: means.
ARTEFACT_CLASSES = (
    "schematic_source",
    "schematic_pdf",
    "pcb_layout",
    "footprints_symbols",
    "model_3d",
    "board_support",
)


class SourceError(Exception):
    """A source is not in the registry, or cannot be fetched as described."""


class Published(enum.Enum):
    """Whether a source publishes an artefact class.

    Three values rather than a boolean because the survey found a real middle:
    Seeed ships 13 `.stl` meshes and no STEP or WRL, which is neither a 3D
    model you can use nor an absence.
    """

    YES = "yes"
    PARTIAL = "partial"
    NO = "no"


class Evidence(enum.Enum):
    """How a cell is known — OH-23's five classes, copied rather than reworded.

    Copied deliberately: the drift test compares these strings against the
    survey's own `evidence_classes`, so a synonym invented here would look
    like a disagreement about the world rather than about vocabulary. They are
    *not* `tools/inventory.py`'s classes, which grade files on this disk; these
    grade claims about somebody else's server.
    """

    OPENED = ("opened", "the artefact was fetched here and its contents read")
    LISTED = ("listed", "the host's own file listing was read; the files were not opened")
    STATED = ("stated", "a vendor page asserts it; nobody opened the artefact")
    ABSENT = ("absent", "a complete listing was searched and it is not there")
    UNREACHABLE = ("unreachable", "the source could not be reached; what was tried is recorded")

    def __init__(self, label: str, gloss: str) -> None:
        self.label = label
        self.gloss = gloss


class Transport(enum.Enum):
    """How a source is retrieved.

    `tools/get_board_sources.py` performs two. `GIT_SPARSE` is a repository,
    narrowed before anything is transferred. `HTTPS_FILE` is one published
    file -- a schematic PDF, say -- fetched only against the `Pin` its row
    recorded when the file was opened (OH-331).

    `HTTPS_ARCHIVE` is in the table because six of the surveyed vendors publish
    a per-board zip behind a product page and leaving them out would
    misrepresent the market as uniformly git-shaped. The fetcher refuses it by
    name and prints the URL, rather than the table pretending those vendors do
    not exist.
    """

    GIT_SPARSE = "git-sparse"
    HTTPS_ARCHIVE = "https-archive"
    HTTPS_FILE = "https-file"


class Pin(typing.NamedTuple):
    """One file, by the size and sha256 it had when its row was written.

    A URL names a place and not a file: the server can put a new revision
    there under the old name. The pin is what says which file the row's
    cells were read from, so a file that does not match it is not that file.
    """

    size: int
    sha256: str


class Artefact(typing.NamedTuple):
    """One artefact class for one source: whether it is there, and how we know."""

    published: Published
    evidence: Evidence
    #: The value behind the claim — the filenames seen, or what was searched
    #: and not found. Never a bare yes or no.
    note: str


class Artefacts(typing.NamedTuple):
    """The six classes, all of them answered. There is no "not filled in yet"."""

    schematic_source: Artefact
    schematic_pdf: Artefact
    pcb_layout: Artefact
    footprints_symbols: Artefact
    model_3d: Artefact
    board_support: Artefact


class Licence(typing.NamedTuple):
    """The licence, and the extent of what it was actually read over."""

    name: str
    #: What the grant covers in its own words: design files, documentation
    #: only, or something the vendor left to inference.
    covers: str
    #: True when this was read from **one sampled repository** -- or one
    #: published file -- out of many that the vendor ships, so a sibling may
    #: say something else. See the module docstring: this is not hypothetical.
    sampled: bool
    evidence: Evidence
    cite: str
    #: The file in this source's fetched tree the licence was read from, and
    #: words it contains; empty where it was read anywhere else.
    #: `tests/rules/test_board_sources.py` reads the file for the words.
    file: str = ""
    quote: str = ""
    #: Text that same file says any redistribution must include, in full, as
    #: the file writes it; empty where it asks for none. A board file written
    #: from the source carries it (OH-194), and the same test reads it.
    notice: str = ""


class Fetch(typing.NamedTuple):
    """What to retrieve, and what is deliberately left on the server."""

    transport: Transport
    url: str
    #: Directories or files worth fetching. Empty means the whole tree —
    #: there is nothing to narrow.
    wanted: tuple[str, ...]
    #: `(path, why it is not fetched)`. The reason is required, because the
    #: only thing that stops a skip list becoming folklore is the sentence
    #: next to each entry.
    skipped: tuple[tuple[str, str], ...]
    #: The file an `HTTPS_FILE` row fetches, as it was when it was opened.
    #: Required there and meaningless elsewhere.
    pin: Pin | None = None
    #: The commit a `GIT_SPARSE` row fetches, in full; empty is whatever the
    #: vendor's default branch is at. Required of a source a published board
    #: model is drawn from (OH-385): a vendor's push must not change what is
    #: published after its licence was read. To move one, read the licence
    #: file at the new commit and change both together.
    commit: str = ""
    #: The files a reader of an `HTTPS_ARCHIVE` row takes out of the zip they
    #: downloaded, by the name each has beside it: the fetcher names them
    #: (OH-417), because a tool that reads one reports it absent otherwise.
    extract: tuple[str, ...] = ()


class Source(typing.NamedTuple):
    """One fetchable hardware source."""

    #: The registry key and the directory under `third_party/`. Stable: other
    #: tools hold paths built from it.
    name: str
    vendor: str
    #: What the vendor's delivery looks like — one repository for a range, or
    #: one per board. It decides whether `licence.sampled` can ever be False.
    model: str
    size: str
    licence: Licence
    fetch: Fetch
    artefacts: Artefacts
    #: The survey row this came from.
    cite: str

    def dest(self, root: pathlib.Path) -> pathlib.Path:
        """Where this source lands, under a repository root."""
        return root / THIRD_PARTY / self.name

    def absent(self) -> tuple[str, ...]:
        """The artefact classes this source is known not to publish.

        Known, not merely unrecorded: only cells whose evidence is `ABSENT`
        count, so "we searched and it is not there" never blurs into "nobody
        looked". This is the answer OH-27 needed and could not get — that
        Seeed publishes no schematic at all is a fact about the vendor, and
        the reason `docs/tickets/OH-28` cannot be satisfied from this source.
        """
        return tuple(
            name
            for name in ARTEFACT_CLASSES
            if getattr(self.artefacts, name).evidence is Evidence.ABSENT
        )


#: Shared by the rows OH-177 added, which did not come from the OH-23 survey.
_LISTED_FOR_OH_177 = (
    "OH-177: GitHub's tree listing of the default branch, read 2026-09-29; "
    "the board file and the licence fetched here and opened"
)
_ADAFRUIT_CC_BY_SA_3 = Licence(
    name="CC BY-SA 3.0 Unported",
    covers="not stated: license.txt is the licence's legal code and names no work",
    sampled=True,
    evidence=Evidence.OPENED,
    cite="license.txt at the repository root, fetched here and read 2026-09-29",
    file="license.txt",
    quote="Attribution-ShareAlike 3.0 Unported",
)
#: The licence of both PCBCUPID Glyph ESP32 repositories (OH-194): neither
#: holds a licence file, and each README links CC BY-SA 4.0's deed under the
#: same words. Recorded as the README states it, and graded so.
_PCBCUPID_README_CC_BY_SA_4 = Licence(
    name="CC BY-SA 4.0",
    covers="not stated: the README says the repository 'contains open source "
    "PCB files' and links the deed, and names no file the licence covers",
    sampled=True,
    evidence=Evidence.STATED,
    cite="README.md at the repository root, fetched here and read 2026-09-30: "
    "the tree GitHub lists holds no licence file, so the licence is the one the "
    "README states, by a link to the CC BY-SA 4.0 deed",
    file="README.md",
    quote="[Creative Commons Attribution, Share-Alike license]"
    "(https://creativecommons.org/licenses/by-sa/4.0/deed.en)",
)


def _seeed_nrf52840_licence(covers: str, seen: str) -> Licence:
    """The licence of a file Seeed's XIAO nRF52840 wiki page links (OH-371).

    All five name none: the PDFs and the KiCad projects carry a 'CC BY-SA 4.0'
    label in their schematic title blocks and nothing else, and the page links
    no licence for any of them. `seen` says where the label is."""
    return Licence(
        name=NONE_STATED,
        covers=covers,
        sampled=True,
        evidence=Evidence.OPENED,
        cite=f"opened 2026-12-20: {seen}. Recorded as seen and not taken as a "
        "grant; whether it is one is the owner's, OH-234, as the "
        "seeed-xiao-stm32c5 row records it, with the wiki's /License/ page "
        "(https://wiki.seeedstudio.com/License/, whose five sections that row "
        "quotes as read 2026-10-14; not read again here). The wiki page, "
        "https://wiki.seeedstudio.com/XIAO_BLE/, read 2026-12-20, links no "
        "licence for this file",
    )


_XIAO_BLE_WIKI = "https://files.seeedstudio.com/wiki/XIAO-BLE/"
_NRF52840_BOARD_SUPPORT = Artefact(
    Published.YES,
    Evidence.STATED,
    "Seeed-Studio/Adafruit_nRF52_Arduino variants/Seeed_XIAO_nRF52840/ at "
    "667f05f and Zephyr's boards/seeed/xiao_ble/ at 0a2e408, as OH-275 "
    "records them; not fetched here",
)


def _pcbcupid_notice(board: str, image: str, product: str) -> str:
    """A Glyph README in full, which ends "All text above must be included
    in any redistribution": the two differ only in the board's name, its
    picture and its product page."""
    return (
        f"# PCBCUPID-GLYPH-{board}-PCB\n\n"
        f"![PCBCUPID-GLYPH-{board}]({image})\n\n"
        f"This repo contains open source PCB files for PCBCUPID Glyph {board}\n"
        "This particular PCB is designed using Kicad v8.0\n\n"
        "**This design has been built and tested successfully!**\n"
        "For more details, check out the product pages at\n\n"
        f"   * [Glyph-{board}]({product})\n\n"
        "We are here to build India's largest open source hardware community, If you "
        "like to support\n"
        "please consider buying the product from the above link!\n\n"
        "[Creative Commons Attribution, Share-Alike license]"
        "(https://creativecommons.org/licenses/by-sa/4.0/deed.en)\n"
        "All text above must be included in any redistribution"
    )


_PINOUT_PICTURE = "a pinout diagram, opened 2026-09-29: no pad coordinates and no nets"
_ADAFRUIT_README = "not needed: the licence is read from license.txt, which is fetched"
_NO_LBR = "no .lbr in the tree listing; the .brd carries the libraries it uses"
_NO_MESH = "no .step, .stp, .wrl or .stl in the tree listing"
_NO_PIN_HEADER = "no pin definitions in the tree listing; factory-reset/ holds a firmware image"

#: The licence name of a row whose archive states none. Not "OSHW", not an SPDX
#: id: a name the vendor did not write is not recorded as theirs.
NONE_STATED = "none stated"

#: The registry. **The only hand-written thing in this module**, and the only
#: place a vendor's name appears anywhere in the fetch path — see
#: `test_the_fetcher_names_no_vendor`, which reads the fetcher's source and
#: fails if it does.
#:
#: Keyed by `name`, not by vendor: the survey carries two separate Raspberry Pi
#: rows for two different download portals, so a vendor is not a unique key
#: and never was.
SOURCES: tuple[Source, ...] = (
    Source(
        name="seeed-xiao",
        vendor="Seeed Studio",
        model="one repository for the whole XIAO range",
        size="196,037 KiB",
        licence=Licence(
            name="MIT",
            covers="design files",
            sampled=False,
            evidence=Evidence.OPENED,
            cite="LICENSE at the repository root, read here in third_party/seeed-xiao",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/Seeed-Studio/OSHW-XIAO-Series.git",
            wanted=("Seeed Studio XIAO Series Library", "document"),
            skipped=(
                (
                    "pinout",
                    "two 2-5 MB marketing PNGs per board. Those are pictures of a "
                    "pinout, not a pinout, and they are nearly the whole 196 MB",
                ),
                (
                    "projects",
                    "community demo firmware and DIY enclosure STLs; no board CAD, "
                    "and the 13 .stl in here are cases for a clock project rather "
                    "than models of any board",
                ),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .sch, .kicad_sch, .schdoc or .dsn anywhere in 675 blobs",
            ),
            schematic_pdf=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "exactly two PDFs and neither is a schematic: "
                "document/Seeed_Studio_XIAO_Slides.pdf and "
                "projects/community-diy-projects/XIAO_USE_CASE.pdf",
            ),
            pcb_layout=Artefact(
                Published.NO, Evidence.ABSENT, "no .kicad_pcb, .brd or .pcbdoc"
            ),
            footprints_symbols=Artefact(
                Published.YES,
                Evidence.OPENED,
                "37 .kicad_mod and 1 .kicad_sym; the pad coordinates in "
                "webui/boards/*.json were imported from them",
            ),
            model_3d=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no STEP, WRL or board mesh of any kind. All 13 .stl sit under "
                "projects/community-diy-projects/XIAO_ESP32_NTP_Clock/3d_models/ "
                "and are printable clock-case parts contributed by a user -- not "
                "board geometry, and not Seeed's output. This cell said PARTIAL "
                "on the strength of the extension tally alone until the survey "
                "opened the paths",
            ),
            board_support=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no pin-definition headers; Seeed's board support ships in the "
                "Arduino core, not here",
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "Seeed Studio / Seeed-Studio-OSHW-XIAO-Series",
    ),
    Source(
        name="seeed-xiao-stm32c5",
        vendor="Seeed Studio",
        model="per-board KiCad project, a zip linked from the board's wiki page",
        size="1,559,346 bytes, sha256 "
        "676070c1e35935869c39a52a624dec7cb937850e6d6e12401b061786aab35b1b",
        licence=Licence(
            name=NONE_STATED,
            covers="not stated for the archive: the zip holds no LICENSE file, and "
            "the site-wide /License/ page the wiki links licenses product "
            "documents, tutorials and associated images under CC BY-SA 4.0 and "
            "demo software and code examples under MIT, without saying which, "
            "if either, covers a linked KiCad archive",
            sampled=False,
            evidence=Evidence.OPENED,
            cite="a LOGO_CC_BY-SA_4.0 symbol reading 'CC BY-SA 4.0' on each of "
            "the zip's six .kicad_sch files: recorded as seen, not taken as a "
            "grant; whether it is one is for the owner, OH-234. "
            "https://wiki.seeedstudio.com/License/, fetched 2026-10-14 (HTTP "
            "200, 52,586 bytes; first read 2026-10-13), has five sections. "
            "'IMPORTANT NOTICE AND DISCLAIMER': 'No license, express, implied "
            "or otherwise, is granted hereby under any patents, copyrights or "
            "other intellectual property rights of Seeed Studio or others.' and "
            "'You should not alter, modify, copy, or otherwise misappropriate "
            "any Seeed Studio product, whether in whole or in part.'; "
            "'board design files' appears only in its military-use clause. "
            "'Documents and Images': 'This work (product documents, tutorials "
            "and associated images) are licensed under a Creative Commons "
            "Attribution-ShareAlike 4.0 International License.' 'Software "
            "Library': 'All demo software, code examples embedded in the "
            "document and any software libraray provided with the product "
            "document are licensed under MIT License unless otherwise "
            "specified.' 'Thirdparty content': 'The resources provided with the "
            "product documents also contains datasheets, software examples, "
            "images and other content copyrighted by 3rd party authors and "
            "companies. All such items are copyright of respective owners. The "
            "use of such items are governed by their respective licenses.' "
            "'Tech Support & Product Discussion' is not about licensing. The "
            "page does not say which section, if any, covers a KiCad archive "
            "on files.seeedstudio.com: that is the owner's, OH-234",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            # Fetched by hand: the fetcher refuses an https archive and prints
            # this URL, where the zip goes and what to extract from it.
            url="https://files.seeedstudio.com/wiki/XIAO_STM32C5/res/"
            "XIAO_STM32C5_v1.0_SCH%26PCB.zip",
            wanted=(),
            skipped=(),
            extract=("XIAO STM32C5.kicad_pcb",),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "six .kicad_sch files: 01 Descriptions, 02 Block Diagram, 03 "
                "Power, 04 XIAO Header&STM32C5, 05 Peripherals, and the root "
                "XIAO STM32C5.kicad_sch",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.STATED,
                "linked separately as Seeed-Studio-XIAO-STM32C5-v1.0.pdf, "
                "1,397,144 bytes, no text layer; not in this zip",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "XIAO STM32C5.kicad_pcb, KiCad version 20260206, 1,883,494 "
                "bytes; U10 is the castellated XIAO-Add-On-PRO footprint and U4 "
                "the STM32C5A3CG",
            ),
            footprints_symbols=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "the zip holds no .kicad_mod, .kicad_sym or library; footprints "
                "exist only embedded in the board and schematic files",
            ),
            model_3d=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl in the zip's listing",
            ),
            board_support=Artefact(
                Published.YES,
                Evidence.STATED,
                "Seeed-Studio/platform-seeedboards zephyr/stm32/boards/seeed/"
                "xiao_stm32c5/ at 57250b6f9157a5600eb2b232cc90618b3ed1b3be, as "
                "OH-231's re-check of 2026-10-13 records it; not fetched here",
            ),
        ),
        cite="OH-231: the wiki's getting-started page, "
        "https://wiki.seeedstudio.com/xiao_stm32c5_getting_started/, read "
        "2026-10-13; the zip fetched and opened the same day",
    ),
    Source(
        name="seeed-xiao-nrf52840-schematic",
        vendor="Seeed Studio",
        model="one schematic PDF per board revision, linked from the board's wiki page",
        size="126,968 bytes, sha256 "
        "b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572",
        licence=Licence(
            name=NONE_STATED,
            covers="not stated for the PDF: its title block, its metadata and "
            "its one page name no licence, and it has no text layer",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="the PDF, opened 2026-12-20 and rendered: no licence in the "
            "title block or anywhere on the page, and none in its metadata "
            "(EAGLE 6.4.0, 'Seeed Studio XIAO nRF52840 v1.1.sch'). The KiCad "
            "project the wiki now links for the Sense carries a "
            "LOGO_CC_BY-SA_4.0 symbol reading 'CC BY-SA 4.0' on each of its "
            "three .kicad_sch files, recorded as seen and not taken as a grant "
            "over this PDF; whether that logo is one is the owner's, OH-234, as "
            "the seeed-xiao-stm32c5 row records it, with the wiki's /License/ page",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_FILE,
            url="https://files.seeedstudio.com/wiki/XIAO-BLE/"
            "Seeed-Studio-XIAO-nRF52840-Sense-v1.1.pdf",
            wanted=(),
            skipped=(),
            pin=Pin(126_968, "b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572"),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the wiki links "
                "Seeed-Studio-XIAO-nRF52840V1.1-KiCad-Project-260105.zip, "
                "545,981 bytes, opened 2026-12-20, holding three .kicad_sch "
                "files; not fetched here",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.OPENED,
                "this file: one page of three sheets, the title block 'Seeed "
                "Studio XIAO nRF52840 v1.1' dated 2022/6/24, so the plain board's "
                "sheet whatever the filename says. On sheet 2 RGB6 is a "
                "common-anode RGB LED on 3V3, its cathodes through R7, R4 and R3 "
                "to P0.26_USER_RED, P0.30_USER_GREEN and P0.06_USER_BLUE, so a "
                "pin driven low lights its colour (OH-275)",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the same KiCad zip holds 'Seeed Studio XIAO "
                "nRF52840 v1.1.kicad_pcb', 1,241,738 bytes; not fetched here",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL,
                Evidence.OPENED,
                "not this file: the same KiCad zip holds one symbol library, "
                "'Seeed Studio XIAO nRF52840 v1.1-eagle-import.kicad_sym', and no "
                ".kicad_mod; footprints exist only embedded in the board file",
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the wiki links "
                "seeed-studio-xiao-nrf52840-3d-model.zip, 8,849,412 bytes, "
                "holding 'XIAO-nRF52840 v15.step' and two PNG renders; not "
                "fetched here",
            ),
            board_support=Artefact(
                Published.YES,
                Evidence.STATED,
                "Seeed-Studio/Adafruit_nRF52_Arduino variants/Seeed_XIAO_nRF52840/ "
                "at 667f05f and Zephyr's boards/seeed/xiao_ble/ at 0a2e408, as "
                "OH-275 records them; not fetched here",
            ),
        ),
        cite="OH-331: the URL OH-275 settled the LED polarity from, fetched "
        "2026-12-03 and again 2026-12-20 at the same size and sha256; the "
        "wiki, https://wiki.seeedstudio.com/XIAO_BLE/, read 2026-12-20, no "
        "longer links it",
    ),
    Source(
        name="seeed-xiao-nrf52840-sense-schematic",
        vendor="Seeed Studio",
        model="one schematic PDF per board revision, linked from the board's wiki page",
        size="646,363 bytes, sha256 "
        "1cec202595d8a1ad33ee3bfd3bed94f6c0229574ad55d29a804dd021ec605342",
        licence=_seeed_nrf52840_licence(
            "not stated for the PDF: its title block names no licence and the "
            "page it is linked from states none",
            "the PDF's three pages, rendered: each title block carries a 'CC BY-SA "
            "4.0' label beside the Seeed Studio logo, and its metadata (KiCad "
            "PDF, title 'XIAO nRF52840') names no licence",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_FILE,
            url=_XIAO_BLE_WIKI + "Seeed_Studio_XIAO_nRF52840_PDF.pdf",
            wanted=(),
            skipped=(),
            pin=Pin(646_363, "1cec202595d8a1ad33ee3bfd3bed94f6c0229574ad55d29a804dd021ec605342"),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-sense-kicad row's zip "
                "holds the three .kicad_sch this PDF was printed from",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.OPENED,
                "this file: three pages, A4, printed by KiCad's Eeschema with a "
                "text layer (5,171 characters); the title block reads 'XIAO "
                "nRF52840', Rev V1.1, Date 2025-12-19, the sheets being the root "
                "'Seeed Studio XIAO nRF52840 v1.1.kicad_sch', '01 Descriptions' "
                "and '02 XIAO Header & nRF52840'. The wiki lists it under the "
                "Sense. It is a newer revision than the seeed-xiao-nrf52840-"
                "schematic row's 2022/6/24 EAGLE sheet, which the wiki no longer links",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-sense-kicad row's zip",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-sense-kicad row's zip "
                "holds one .kicad_sym and no .kicad_mod",
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-3d-model row",
            ),
            board_support=_NRF52840_BOARD_SUPPORT,
        ),
        cite="OH-371: the wiki's XIAO nRF52840 page, https://wiki.seeedstudio.com/XIAO_BLE/, "
        "read 2026-12-20; the PDF fetched and opened the same day",
    ),
    Source(
        name="seeed-xiao-nrf52840-sense-kicad",
        vendor="Seeed Studio",
        model="per-board KiCad project, a zip linked from the board's wiki page",
        size="545,981 bytes, sha256 "
        "6315dde8901c11f69d1ab03ea4072fbed2a2ce1232b5634d57097701883853d5",
        licence=_seeed_nrf52840_licence(
            "not stated for the archive: the zip holds no LICENSE file and the "
            "wiki names none for it",
            "a LOGO_CC_BY-SA_4.0 symbol reading 'CC BY-SA 4.0' on each of the "
            "zip's three .kicad_sch files (six occurrences of the symbol in "
            "each) and three in its .kicad_pcb",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            # Fetched by hand: the fetcher refuses an https archive and prints
            # this URL. Put the zip in third_party/seeed-xiao-nrf52840-sense-kicad/.
            url=_XIAO_BLE_WIKI + "Seeed-Studio-XIAO-nRF52840V1.1-KiCad-Project-260105.zip",
            wanted=(),
            skipped=(),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "three .kicad_sch files: '01 Descriptions', '02 XIAO Header & "
                "nRF52840' and the root 'Seeed Studio XIAO nRF52840 v1.1.kicad_sch', "
                "KiCad 9 (version 20250114), title 'XIAO nRF52840', Rev V1.1, "
                "dated 2025-12-19",
            ),
            schematic_pdf=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .pdf in the zip's ten entries; the wiki links one separately, "
                "the seeed-xiao-nrf52840-sense-schematic row",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "Seeed Studio XIAO nRF52840 v1.1.kicad_pcb, KiCad version "
                "20241229 (pcbnew 9.0), 1,241,738 bytes",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL,
                Evidence.OPENED,
                "one symbol library, 'Seeed Studio XIAO nRF52840 v1.1-eagle-import."
                "kicad_sym', 309,862 bytes, and no .kicad_mod; footprints exist "
                "only embedded in the board and schematic files, with a "
                "57,214-byte fp-info-cache",
            ),
            model_3d=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl in the zip's ten entries; the wiki "
                "links one separately, the seeed-xiao-nrf52840-3d-model row",
            ),
            board_support=_NRF52840_BOARD_SUPPORT,
        ),
        cite="OH-371: the wiki's XIAO nRF52840 page, https://wiki.seeedstudio.com/XIAO_BLE/, "
        "read 2026-12-20, which lists the zip under the Sense's PCB design files; "
        "the zip fetched and opened the same day",
    ),
    Source(
        name="seeed-xiao-nrf52840-3d-model",
        vendor="Seeed Studio",
        model="one 3D model zip for the board, linked from the board's wiki page",
        size="8,849,412 bytes, sha256 "
        "0ee799787103e54f382a784abd425e841401934356d4e083308cb0f083bf63a8",
        licence=_seeed_nrf52840_licence(
            "not stated for the archive: it holds a STEP file and two PNG "
            "renders, no licence file, and the STEP's header names no author, "
            "organization or licence",
            "the zip's three entries listed and the STEP's header read: no "
            "licence anywhere in them (the CC BY-SA 4.0 label is in the "
            "schematics, not here)",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            # Fetched by hand: the fetcher refuses an https archive and prints
            # this URL. Put the zip in third_party/seeed-xiao-nrf52840-3d-model/.
            url=_XIAO_BLE_WIKI + "seeed-studio-xiao-nrf52840-3d-model.zip",
            wanted=(),
            skipped=(),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .kicad_sch, .sch or .brd in the zip's three entries",
            ),
            schematic_pdf=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .pdf in the zip's three entries",
            ),
            pcb_layout=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .kicad_pcb or .brd in the zip's three entries",
            ),
            footprints_symbols=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .kicad_mod, .kicad_sym or library in the zip's three entries",
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.OPENED,
                "'XIAO-nRF52840 v15.step', 2,629,097 bytes, AP214 from "
                "Autodesk Translation Framework v12.6.0.85 by ST-Developer, "
                "stamped 2023-06-02, and two PNG renders (2,487,345 and "
                "3,730,996 bytes). The wiki lists it as the 3D model for the Sense",
            ),
            board_support=_NRF52840_BOARD_SUPPORT,
        ),
        cite="OH-371: the wiki's XIAO nRF52840 page, https://wiki.seeedstudio.com/XIAO_BLE/, "
        "read 2026-12-20; the zip fetched and opened the same day",
    ),
    Source(
        name="seeed-xiao-nrf52840-schematic-v1-2",
        vendor="Seeed Studio",
        model="one schematic PDF per board revision, linked from the board's wiki page",
        size="236,331 bytes, sha256 "
        "b2a1921c2a67e94996662a3348046ae6c35cb7e36f434d4e5036d018fc4d1cd7",
        licence=_seeed_nrf52840_licence(
            "not stated for the PDF: its title block names no licence and the "
            "page it is linked from states none",
            "the PDF's three pages, rendered: each title block carries a 'CC BY-SA "
            "4.0' label beside the Seeed Studio logo, and its metadata (Microsoft "
            "Print To PDF, author 'EDY') names no licence",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_FILE,
            url=_XIAO_BLE_WIKI + "Res/260828_XIAO_nRF52840.pdf",
            wanted=(),
            skipped=(),
            pin=Pin(236_331, "b2a1921c2a67e94996662a3348046ae6c35cb7e36f434d4e5036d018fc4d1cd7"),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-kicad-v1-2 row's zip "
                "holds the .kicad_sch files, and this PDF is also inside it",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.OPENED,
                "this file: three A4 pages, each a 845- or 598-pixel-wide JPEG "
                "image and no text layer (the file was made by Microsoft Print "
                "To PDF), so its nets cannot be read from text. The title block "
                "reads 'XIAO nRF52840', Rev V1.2, Date 2026-08-28, for the plain "
                "board",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-kicad-v1-2 row's zip",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-kicad-v1-2 row's zip "
                "holds one .kicad_sym and no .kicad_mod",
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.OPENED,
                "not this file: the seeed-xiao-nrf52840-3d-model row",
            ),
            board_support=_NRF52840_BOARD_SUPPORT,
        ),
        cite="OH-371: the wiki's XIAO nRF52840 page, https://wiki.seeedstudio.com/XIAO_BLE/, "
        "read 2026-12-20; the PDF fetched and opened the same day",
    ),
    Source(
        name="seeed-xiao-nrf52840-kicad-v1-2",
        vendor="Seeed Studio",
        model="per-board KiCad project, a zip linked from the board's wiki page",
        size="6,259,390 bytes, sha256 "
        "973a5543514b2a6799fdb658666a803c0694a784f21ef8633debbccd1511ea95",
        licence=_seeed_nrf52840_licence(
            "not stated for the archive: the zip holds no LICENSE file and the "
            "wiki names none for it",
            "a LOGO_CC_BY-SA_4.0 symbol reading 'CC BY-SA 4.0' on each of the "
            "zip's three top-level .kicad_sch files and three in its .kicad_pcb",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            # Fetched by hand: the fetcher refuses an https archive and prints
            # this URL. Put the zip in third_party/seeed-xiao-nrf52840-kicad-v1-2/.
            url=_XIAO_BLE_WIKI + "Res/260828_Seeed_Studio_XIAO_nRF52840_v1.2.zip",
            wanted=(),
            skipped=(),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "three top-level .kicad_sch files: '01 Descriptions', '02 XIAO "
                "Header & nRF52840' and the root 'Seeed Studio XIAO nRF52840 "
                "v1.2.kicad_sch', KiCad 10 (version 20260306), title 'XIAO "
                "nRF52840', Rev V1.2, dated 2026-08-28. A .history/ directory "
                "repeats them as KiCad's local snapshots",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.OPENED,
                "260828_XIAO_nRF52840.pdf, 236,331 bytes, the file the "
                "seeed-xiao-nrf52840-schematic-v1-2 row pins; image only",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "Seeed Studio XIAO nRF52840 v1.2.kicad_pcb, KiCad version "
                "20260206 (pcbnew 10.0), 1,515,300 bytes",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL,
                Evidence.OPENED,
                "one symbol library, 'Seeed Studio XIAO nRF52840 v1.1-eagle-import."
                "kicad_sym', 309,862 bytes, the v1.1 zip's own file, and no "
                ".kicad_mod; footprints exist only embedded in the board and "
                "schematic files",
            ),
            model_3d=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl among the zip's 212 entries; the "
                "wiki links one separately, the seeed-xiao-nrf52840-3d-model row",
            ),
            board_support=_NRF52840_BOARD_SUPPORT,
        ),
        cite="OH-371: the wiki's XIAO nRF52840 page, https://wiki.seeedstudio.com/XIAO_BLE/, "
        "read 2026-12-20, which lists the zip under the plain board's PCB design "
        "files; the zip fetched and opened the same day. It also holds KiCad's "
        "own backup zips, .git directories and agent logs, which the row does not read",
    ),
    Source(
        name="adafruit-huzzah32",
        vendor="Adafruit",
        model="one repository per board; 634 match 'PCB' in the name under org:adafruit",
        size="1,614 KiB",
        licence=_ADAFRUIT_CC_BY_SA_3,
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/adafruit/Adafruit-HUZZAH32-ESP32-Feather-PCB.git",
            commit="e23514c6f9e124a60f9d1de6567c791561b43e73",
            wanted=(),
            skipped=(),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "'Adafruit HUZZAH32 ESP32 Feather.sch' -- EAGLE 6.6 XML, text, "
                "parseable to a netlist (OH-248 opened it; an earlier cell here "
                "called it a proprietary binary). Fetched here, so the survey "
                "upgraded this cell from LISTED to OPENED",
            ),
            schematic_pdf=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "the only PDF is a pinout diagram, not a schematic",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.LISTED,
                "'Adafruit HUZZAH32 ESP32 Feather.brd' — EagleCAD board",
            ),
            footprints_symbols=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .lbr here; Adafruit keeps its Eagle libraries in a separate "
                "repository, which this row does not cover",
            ),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, "no STEP, WRL or STL"),
            board_support=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "software lives in separate repositories",
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "Adafruit / one GitHub repository per board",
    ),
    Source(
        name="sparkfun-thing-plus-esp32-c6",
        vendor="SparkFun",
        model="one repository per board; 1,413 repositories under org:sparkfun",
        size="34,208 KiB",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="the board design its sentence is placed in; the repository "
            "holds no licence file, and its README points at a LICENSE.md it "
            "does not contain",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="Hardware/Thing_Plus_ESP32_C6.brd, fetched here and read "
            "2026-10-10: the package of its FRAME1, SparkFun-Aesthetics/"
            "CREATIVE_COMMONS, carries the sentence, as the Qwiic Pocket's does "
            "(OH-213). **This repository's own README points at a LICENSE.md it "
            "does not contain**, while three sibling board repositories have "
            "one, so the survey read the licence from LICENSE.md in "
            "sparkfun/RP2040_Thing_Plus, a sibling's",
            file="Hardware/Thing_Plus_ESP32_C6.brd",
            quote="Released under the Creative Commons Attribution Share-Alike 4.0 License",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/sparkfun/SparkFun_Thing_Plus_ESP32_C6.git",
            commit="fb7352f770b885fa9d5767bd25a168b90a11d4e5",
            wanted=("Hardware",),
            skipped=(
                (
                    "Production",
                    "11 gerber layers, drill files, a panelised .brd and design "
                    "rules. Fabrication output, derived from the design source "
                    "in Hardware/ rather than a second copy of it",
                ),
                (
                    "docs",
                    "the product documentation site, images included. The "
                    "schematic PDF lives in here and is a rendering of the .sch "
                    "that Hardware/ already carries",
                ),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "Hardware/Thing_Plus_ESP32_C6.sch — EagleCAD. Fetched here, so the "
                "survey upgraded this cell from LISTED to OPENED",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.LISTED,
                "docs/assets/board_files/Thing_Plus_ESP32_C6.pdf, which this "
                "row deliberately does not fetch",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.LISTED,
                "Hardware/Thing_Plus_ESP32_C6.brd, plus a Production/ tree of "
                "gerbers",
            ),
            footprints_symbols=Artefact(
                Published.YES,
                Evidence.LISTED,
                "Hardware/ESP32-C6-WROOM-1.lbr — an Eagle library for the module",
            ),
            model_3d=Artefact(
                Published.NO, Evidence.ABSENT, "a dimensions PNG; no STEP or WRL"
            ),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT, "not in the board repository"
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "SparkFun / one GitHub repository per board",
    ),
    Source(
        name="raspberrypi-pico",
        vendor="Raspberry Pi",
        model="per-board zip linked from the product page",
        size="651,151 bytes",
        licence=Licence(
            name="bespoke permissive grant",
            covers="design files",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="LICENSE.txt inside the zip: 'These design files are made "
            "available openly, with no limitations.' The adjacent Pico W zip "
            "ships no LICENSE.txt at all, which is why this is marked sampled",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            url="https://datasheets.raspberrypi.com/pico/RPi-Pico-R3-PUBLIC-20200119.zip",
            wanted=(),
            skipped=(),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "RPI-PICO-R3-PUBLIC.DSN — OrCAD Capture, proprietary binary",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.OPENED,
                "RPI-PICO-R3-PUBLIC-SCHEMATIC.pdf, 260,692 bytes",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "RPI-PICO-R3a-PUBLIC.brd — Cadence Allegro, proprietary binary",
            ),
            footprints_symbols=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "the zip has five entries and none is a library",
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.OPENED,
                "a separate download, Pico-R3-step.zip, holding Pico-R3.step",
            ),
            board_support=Artefact(
                Published.YES,
                Evidence.LISTED,
                "142 headers under src/boards/include/boards/ in "
                "raspberrypi/pico-sdk, BSD-3-Clause",
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "Raspberry Pi / Pico design files (datasheets.raspberrypi.com)",
    ),
    Source(
        name="olimex-esp32-poe",
        vendor="Olimex",
        model="one repository per board; 144 under org:OLIMEX, HARDWARE/ per revision",
        size="36,801 KiB for the sampled board",
        licence=Licence(
            name="Apache-2.0",
            covers="design files",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="LICENSE at repo root, read 2026-08-25. Sampled per repository "
            "and not per organisation, because the sibling OLIMEX/ESP32-POE-ISO "
            "has no LICENSE at all -- only a Licensee.pdf -- and GitHub reports "
            "no licence for it",
            file="LICENSE",
            quote="Apache License Version 2.0, January 2004",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/OLIMEX/ESP32-POE.git",
            wanted=("HARDWARE", "LICENSE"),
            skipped=(
                (
                    "SOFTWARE",
                    "85 .c, 41 .h and 34 .ino of example firmware. This project "
                    "models the board rather than compiling for it, and the "
                    "geometry OH-29 reads is entirely under HARDWARE/",
                ),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.LISTED,
                "15 .sch and 3 .kicad_sch across revisions -- KiCad, text, "
                "parseable to a netlist; also 23 .lib and 3 .dcm",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.LISTED,
                "37 PDFs including per-revision colour and black-and-white "
                "schematics and a BOM PDF",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.LISTED,
                "16 .kicad_pcb plus 142 .gbr gerbers, 28 .drl drill files and "
                "9 .net netlists. **This is the cell OH-29 turns on**: the board "
                "outline lives on the .kicad_pcb Edge.Cuts layer, in millimetres, "
                "beside the pads it has to agree with",
            ),
            footprints_symbols=Artefact(
                Published.YES, Evidence.LISTED, "23 .lib and 3 .dcm"
            ),
            model_3d=Artefact(
                Published.YES,
                Evidence.LISTED,
                "279 .step, 15 .stp and 151 .wrl -- the largest 3D holding in the "
                "survey by file count, and all of it component-level, under "
                "HARDWARE/<rev>/3d/: BAT54.step, C_0402_1005Metric.wrl, connector "
                "bodies. This is KiCad's per-footprint 3D library, not a model of "
                "the assembled board. Paired with the .kicad_pcb in the same "
                "directory it renders a board; on its own it does not",
            ),
            board_support=Artefact(
                Published.YES,
                Evidence.LISTED,
                "SOFTWARE/ in the same repository: 85 .c, 41 .h, 34 .ino",
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "Olimex / OLIMEX/ESP32-POE (sampled)",
    ),
    Source(
        name="arduino-uno",
        vendor="Arduino",
        model="per-board CAD zip linked from the board's docs page",
        size="303,265 bytes",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="design files",
            sampled=False,
            evidence=Evidence.OPENED,
            cite="License.txt inside A000066-cad-files.zip, 211 bytes, says so "
            "explicitly and covers the hardware",
            file="License.txt",
            quote="This project's hardware is licensed under the Creative Commons "
            "Attribution-ShareAlike 4.0 International License",
        ),
        fetch=Fetch(
            transport=Transport.HTTPS_ARCHIVE,
            # The hash in the path is the docs site's content-addressed asset
            # name and is not a version anybody publishes. It is the only URL
            # the board page links, so it is the one recorded; if it 404s, the
            # page at docs.arduino.cc/hardware/uno-rev3/ names the current one.
            url="https://docs.arduino.cc/static/"
            "6bb7a3ca51ebee82a252f60c0b418787/A000066-cad-files.zip",
            wanted=(),
            skipped=(),
            # The composer reads the first two out of this zip; the schematic
            # says which kind each passive is. The licence above is read from
            # the third.
            extract=("UNO-TH_Rev3e.brd", "UNO-TH_Rev3e.sch", "License.txt"),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES,
                Evidence.OPENED,
                "UNO-TH_Rev3e.sch, 2,222,276 bytes. EAGLE 9.3.1, and the file "
                "is XML rather than a binary",
            ),
            schematic_pdf=Artefact(
                Published.YES,
                Evidence.STATED,
                "linked separately as A000066-schematics.pdf, not in this zip",
            ),
            pcb_layout=Artefact(
                Published.YES,
                Evidence.OPENED,
                "UNO-TH_Rev3e.brd, 707,996 bytes. EAGLE 9.3.1 XML: a 68.580 x "
                "53.340 mm outline in 12 segments on layer 20, 4 holes and 116 "
                "placed elements. tools/eagle.py reads it",
            ),
            footprints_symbols=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no .lbr in the zip; it has five entries and two are __MACOSX "
                "resource forks",
            ),
            model_3d=Artefact(
                Published.NO,
                Evidence.ABSENT,
                "no STEP, WRL or mesh of any kind, in the zip or linked from "
                "the board page. Re-checked 2026-08-27 against KiCad's "
                "kicad-packages3D as well, whose Module.3dshapes holds two "
                "files and both are a Wemos D1 Mini. OH-75 composes a model "
                "from this .brd's placements instead of fetching one",
            ),
            board_support=Artefact(
                Published.YES,
                Evidence.LISTED,
                "arduino/ArduinoCore-avr, 19,021 KiB. GitHub reports no licence "
                "for it and there is no LICENSE file at the repository root",
            ),
        ),
        cite="OH-23 survey, docs/research/board-sources/sources.json: "
        "Arduino / per-board CAD zip on docs.arduino.cc. Fetched and opened "
        "again 2026-08-27 for OH-75",
    ),
    Source(
        name="adafruit-qt-py-esp32-c3",
        vendor="Adafruit",
        model="one repository per board",
        size="652,776 + 332,929 + 22,239 bytes, the three blobs fetched, as "
        "GitHub's tree lists them",
        licence=_ADAFRUIT_CC_BY_SA_3,
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/adafruit/Adafruit-QT-Py-ESP32-C3-PCB.git",
            commit="8618fb52d806fb184ec5807490db0a9b084ffa9c",
            wanted=(
                "Adafruit QT Py ESP32-C3.brd", "Adafruit QT Py ESP32-C3.sch", "license.txt",
            ),
            skipped=(
                ("Adafruit QT Py ESP32-C3 Pinout.pdf", _PINOUT_PICTURE),
                ("README.md", _ADAFRUIT_README),
                ("assets", "one product photograph, 5405.jpg"),
                ("factory-reset", "QTPy_ESP32_C3_FactoryTest.zip and a README: "
                 "a firmware image to flash, not a description of the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit QT Py ESP32-C3.sch', EAGLE XML; fetched here for its devices' "
                "pin-to-pad connects",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT,
                "the one PDF, 'Adafruit QT Py ESP32-C3 Pinout.pdf', was opened "
                "and is a pinout diagram",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit QT Py ESP32-C3.brd', EAGLE 9.6.2 XML, read by tools/eagle.py",
            ),
            footprints_symbols=Artefact(Published.NO, Evidence.ABSENT, _NO_LBR),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(Published.NO, Evidence.ABSENT, _NO_PIN_HEADER),
        ),
        cite=_LISTED_FOR_OH_177,
    ),
    Source(
        name="adafruit-feather-esp32-c6",
        vendor="Adafruit",
        model="one repository per board",
        size="2,161,595 + 580,205 + 22,239 bytes, the three blobs fetched, as "
        "GitHub's tree lists them",
        licence=_ADAFRUIT_CC_BY_SA_3,
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/adafruit/Adafruit-ESP32-C6-Feather-PCB.git",
            commit="7376e394a3a889550e0092d7dbe3bea453b309b3",
            wanted=(
                "Adafruit Feather ESP32-C6.brd", "Adafruit Feather ESP32-C6.sch", "license.txt",
            ),
            skipped=(
                ("Adafruit Feather ESP32-C6 PrettyPins 2.pdf", _PINOUT_PICTURE),
                ("Adafruit Feather ESP32-C6 PrettyPins 2.svg",
                 "named as the pinout PDF beside it is; not opened"),
                ("README.md", _ADAFRUIT_README),
                ("assets", "one product photograph, 5933.jpg"),
                ("factory-reset", "Adafruit_ESP32-C6_Feather_FactoryReset.bin and "
                 "a README: a firmware image to flash, not a description of the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit Feather ESP32-C6.sch', EAGLE XML; fetched here for its devices' "
                "pin-to-pad connects",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT,
                "the one PDF, 'Adafruit Feather ESP32-C6 PrettyPins 2.pdf', was "
                "opened and is a pinout diagram",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit Feather ESP32-C6.brd', EAGLE 9.6.2 XML, read by tools/eagle.py",
            ),
            footprints_symbols=Artefact(Published.NO, Evidence.ABSENT, _NO_LBR),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(Published.NO, Evidence.ABSENT, _NO_PIN_HEADER),
        ),
        cite=_LISTED_FOR_OH_177,
    ),
    Source(
        name="adafruit-kb2040",
        vendor="Adafruit",
        model="one repository per board",
        size="1,105,914 + 304,799 + 22,239 bytes, the three blobs fetched, as "
        "GitHub's tree lists them",
        licence=_ADAFRUIT_CC_BY_SA_3,
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/adafruit/Adafruit-KB2040-PCB.git",
            commit="b4160dcf4385ef2cc30e9652489328321720ee4b",
            wanted=("Adafruit KB2040.brd", "Adafruit KB2040.sch", "license.txt"),
            skipped=(
                ("Adafruit KB2040 Pinout.pdf", _PINOUT_PICTURE),
                ("README.md", _ADAFRUIT_README),
                ("assets", "one product photograph, 5302.jpg"),
                ("factory-reset", "kb2040-factory-reset.uf2 and a README: a "
                 "firmware image to flash, not a description of the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit KB2040.sch', EAGLE XML; fetched here for its devices' "
                "pin-to-pad connects",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT,
                "the one PDF, 'Adafruit KB2040 Pinout.pdf', was opened and is a "
                "pinout diagram",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "'Adafruit KB2040.brd', EAGLE 9.6.2 XML, read by tools/eagle.py",
            ),
            footprints_symbols=Artefact(Published.NO, Evidence.ABSENT, _NO_LBR),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(Published.NO, Evidence.ABSENT, _NO_PIN_HEADER),
        ),
        cite=_LISTED_FOR_OH_177,
    ),
    Source(
        name="pcbcupid-glyph-mini-2040",
        vendor="PCBCUPID",
        model="one repository per board, this one among 46 under org:pcbcupid",
        size="597,832 + 1,066 bytes, the two blobs fetched, as GitHub's tree lists them",
        licence=Licence(
            name="MIT",
            covers="not stated beyond MIT's own 'this software and associated "
            "documentation files'",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="LICENSE at the repository root, fetched here and read 2026-09-29",
            file="LICENSE",
            quote="MIT License",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/pcbcupid/glyph-mini-2040.git",
            commit="5d78c06193aeb61b7ce8f4cb0f90ef9573c6c01e",
            wanted=("glyph-mini-rp2040.kicad_pcb", "LICENSE"),
            skipped=(
                ("glyph-mini-rp2040.kicad_sch", "the KiCad schematic. Nothing "
                 "reads it yet; the pads and nets are in the .kicad_pcb"),
                ("glyph-mini-rp2040.kicad_pro", "KiCad's project settings file; "
                 "nothing here reads one"),
                ("README.md", "34 bytes, as the tree lists it; the licence is read "
                 "from LICENSE, which is fetched"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "glyph-mini-rp2040.kicad_sch, KiCad; listed, not fetched",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT, "the tree holds five files and no PDF"
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "glyph-mini-rp2040.kicad_pcb, KiCad version 20241229, read by "
                "tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .kicad_mod or .kicad_sym among the five files; the "
                "footprints are inside the .kicad_pcb",
            ),
            model_3d=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl among the five files",
            ),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT,
                "none of the five files defines pins for firmware",
            ),
        ),
        cite=_LISTED_FOR_OH_177,
    ),
    Source(
        name="sparkfun-pro-micro-esp32-c3",
        vendor="SparkFun",
        model="one repository per board",
        size="336,944 + 986,014 + 2,883 bytes, the three blobs fetched, as GitHub's "
        "tree lists them",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="SparkFun hardware, in License.md's words; the same file puts "
            "SparkFun code, firmware and software under MIT",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="License.md at the repository root, fetched here and read 2026-09-30",
            file="License.md",
            quote="SparkFun hardware is released under [Creative Commons Share-alike "
            "4.0 International](http://creativecommons.org/licenses/by-sa/4.0/)",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/sparkfun/SparkFun_Pro_Micro-ESP32C3.git",
            commit="b302fbc429a90b87865145877b96f189ad4d5460",
            wanted=(
                "Hardware/SparkFun_Dev_ESP32_C3_MINI.brd",
                "Hardware/SparkFun_Dev_ESP32_C3_MINI.sch",
                "License.md",
            ),
            skipped=(
                ("Production", "a panelised gerber set, its drill file and a zip of "
                 "them: fabrication output derived from the design in Hardware/"),
                ("Documents", "copies of Espressif's module datasheet, design "
                 "guidelines and technical reference manual; the pin table cites "
                 "Espressif's own download of the datasheet"),
                ("Arduino_Board_Files", "SparkFun's boards.txt entry and "
                 "pins_arduino.h for this board; the pins are read from "
                 "arduino-esp32's variants/sparkfun_pro_micro_esp32c3, which the "
                 "manifest row names"),
                ("docs", "the product documentation site: photographs, a schematic "
                 "PDF rendering the .sch fetched here, a zip of the EAGLE files, and "
                 "copies of Documents/"),
                ("README.md", "names the product and its hookup guide; the licence "
                 "is read from License.md, which is fetched"),
                ("mkdocs.yml", "the documentation site's configuration, with "
                 "overrides/, .github/ and .cache/ beside it; none describes the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.OPENED,
                "Hardware/SparkFun_Dev_ESP32_C3_MINI.sch, EAGLE 9.6.2 XML; fetched "
                "here for its devices' pin-to-pad connects",
            ),
            schematic_pdf=Artefact(
                Published.YES, Evidence.LISTED,
                "docs/assets/board_files/SparkFun_ESP32_C3_Pro_Micro_Schematic.pdf, "
                "which this row does not fetch",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "Hardware/SparkFun_Dev_ESP32_C3_MINI.brd, EAGLE 9.6.2 XML, read by "
                "tools/eagle.py",
            ),
            footprints_symbols=Artefact(Published.NO, Evidence.ABSENT, _NO_LBR),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(
                Published.YES, Evidence.LISTED,
                "Arduino_Board_Files/sparkfun_boards.txt and "
                "Arduino_Board_Files/sparkfun_pro_micro_esp32c3/pins_arduino.h, "
                "not fetched",
            ),
        ),
        cite="OH-188: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file, the schematic and the licence fetched here and opened",
    ),
    Source(
        name="sparkfun-qwiic-pocket-esp32-c6",
        vendor="SparkFun",
        model="one repository per board",
        size="326,995 + 1,240,410 bytes, the two blobs fetched, as GitHub's tree "
        "lists them",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="the board design its sentence is placed in; the repository "
            "holds no licence file, and its README points at a LICENSE.md that "
            "GitHub's tree listing does not hold",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="Hardware/Qwiic_Pocket_Dev_ESP32_C6.brd, fetched here and read "
            "2026-09-30: the package of its FRAME1, SparkFun-Aesthetics/"
            "CREATIVE_COMMONS, carries the sentence, as the Thing Plus's does",
            file="Hardware/Qwiic_Pocket_Dev_ESP32_C6.brd",
            quote="Released under the Creative Commons Attribution Share-Alike 4.0 License",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/sparkfun/SparkFun_Qwiic_Pocket_Dev_Board_ESP32_C6.git",
            commit="242b9740cadc2667aff62b3298838541b47ff371",
            wanted=(
                "Hardware/Qwiic_Pocket_Dev_ESP32_C6.brd",
                "Hardware/Qwiic_Pocket_Dev_ESP32_C6.sch",
            ),
            skipped=(
                ("Hardware/ESP32-C6-MINI-1.lbr", "the module's EAGLE library; the "
                 ".brd and .sch carry every library they use"),
                ("Production", "panel gerbers, a panelised .brd, a zip of them and "
                 "design rules: fabrication output derived from the design in Hardware/"),
                ("Documents", "copies of Espressif's chip and module datasheets, "
                 "design guidelines and technical reference manual; the pin table "
                 "cites Espressif's own download of the module datasheet"),
                ("Examples", "WatchDemoC6.ino, one demonstration sketch; no pin "
                 "definitions"),
                ("docs", "the product documentation site: photographs, the "
                 "schematic as a PDF, a zip of the EAGLE files, and copies of "
                 "Documents/"),
                ("README.md", "points at a LICENSE.md the repository does not hold; "
                 "the licence is read from the board file, which is fetched"),
                ("mkdocs.yml", "the documentation site's configuration, with "
                 "overrides/ and .github/ beside it; none describes the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.OPENED,
                "Hardware/Qwiic_Pocket_Dev_ESP32_C6.sch, EAGLE 9.6.2 XML; fetched "
                "here for its devices' pin-to-pad connects",
            ),
            schematic_pdf=Artefact(
                Published.YES, Evidence.OPENED,
                "docs/assets/board_files/Qwiic_Pocket_Dev_ESP32_C6.pdf, opened "
                "2026-09-30 and a rendering of the schematic; this row does not "
                "fetch it",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "Hardware/Qwiic_Pocket_Dev_ESP32_C6.brd, EAGLE 9.6.2 XML, read by "
                "tools/eagle.py",
            ),
            footprints_symbols=Artefact(
                Published.YES, Evidence.LISTED,
                "Hardware/ESP32-C6-MINI-1.lbr, an EAGLE library for the module; "
                "not fetched",
            ),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT,
                "no pin definitions in the tree listing; Examples/ holds one "
                "demonstration sketch",
            ),
        ),
        cite="OH-188: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file and the schematic fetched here and opened, the licence "
        "read from the board file",
    ),
    Source(
        name="pcbcupid-glyph-c3",
        vendor="PCBCUPID",
        model="one repository per board, this one among 46 under org:pcbcupid",
        size="1,293,159 + 732 bytes, the two blobs fetched, as GitHub's tree lists them",
        licence=_PCBCUPID_README_CC_BY_SA_4._replace(notice=_pcbcupid_notice(
            "C3", "https://files.pcbcupid.com/Documentation/Boards/glyph_c3/"
            "PCBCUPID_ESP32C3-Overview_result.avif",
            "https://shop.pcbcupid.com/product/gd001/")),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/pcbcupid/PCBCUPID-Glyph-C3.git",
            wanted=("esp32c3.kicad_pcb", "README.md"),
            skipped=(
                ("esp32c3.kicad_sch", "the KiCad schematic. Nothing reads it; the "
                 "pads and nets are in the .kicad_pcb"),
                ("esp32c3.kicad_pro", "KiCad's project settings file; nothing here "
                 "reads one"),
                ("esp32c3.kicad_prl", "KiCad's per-user project state, layer "
                 "visibility and the like; nothing here reads one"),
                ("fp-info-cache", "KiCad's cache of the footprint libraries on the "
                 "designer's machine, 3,474,341 bytes; no board is in it"),
                ("fp-lib-table", "opened 2026-09-30: one footprint library, by a "
                 "path on the designer's machine that the tree does not hold"),
                ("sym-lib-table", "opened 2026-09-30: one symbol library, by a path "
                 "on the designer's machine that the tree does not hold"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "esp32c3.kicad_sch, KiCad; listed, not fetched",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT, "the tree holds eight files and no PDF"
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "esp32c3.kicad_pcb, KiCad version 20240108, read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .kicad_mod or .kicad_sym among the eight files; the footprints "
                "are inside the .kicad_pcb",
            ),
            model_3d=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl among the eight files",
            ),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT,
                "none of the eight files defines pins for firmware",
            ),
        ),
        cite="OH-194: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file and the README fetched here and opened",
    ),
    Source(
        name="pcbcupid-glyph-c6",
        vendor="PCBCUPID",
        model="one repository per board, this one among 46 under org:pcbcupid",
        size="1,319,294 + 732 bytes, the two blobs fetched, as GitHub's tree lists them",
        licence=_PCBCUPID_README_CC_BY_SA_4._replace(notice=_pcbcupid_notice(
            "C6", "https://files.pcbcupid.com/Documentation/Boards/glyph_c6/"
            "PCBCUPID_esp32c6-overview_result.avif",
            "https://shop.pcbcupid.com/product/gd002/")),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/pcbcupid/PCBCUPID-Glyph-C6.git",
            wanted=("esp32c6.kicad_pcb", "README.md"),
            skipped=(
                ("esp32c6.kicad_sch", "the KiCad schematic. Nothing reads it; the "
                 "pads and nets are in the .kicad_pcb"),
                ("esp32c6.kicad_pro", "KiCad's project settings file; nothing here "
                 "reads one"),
                ("esp32c6.kicad_prl", "KiCad's per-user project state, layer "
                 "visibility and the like; nothing here reads one"),
                ("fp-lib-table", "opened 2026-09-30: two footprint libraries, by "
                 "paths on the designer's machine that the tree does not hold"),
                ("sym-lib-table", "opened 2026-09-30: one symbol library, by a path "
                 "on the designer's machine that the tree does not hold"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "esp32c6.kicad_sch, KiCad; listed, not fetched",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.ABSENT, "the tree holds seven files and no PDF"
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "esp32c6.kicad_pcb, KiCad version 20240108, read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .kicad_mod or .kicad_sym among the seven files; the footprints "
                "are inside the .kicad_pcb",
            ),
            model_3d=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .step, .stp, .wrl or .stl among the seven files",
            ),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT,
                "none of the seven files defines pins for firmware",
            ),
        ),
        cite="OH-194: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file and the README fetched here and opened",
    ),
    Source(
        name="olimex-esp32-c3-devkit-lipo",
        vendor="Olimex",
        model="one repository per board, this one among 154 under org:OLIMEX; "
        "HARDWARE/ holds one directory per revision",
        size="862,423 + 504 bytes, the two blobs fetched, as GitHub's tree lists them",
        licence=Licence(
            name="CERN-OHL-S-2.0",
            covers="hardware, in the README's words; the same README puts software "
            "under GPL3 and documentation under CC BY-SA 3.0",
            sampled=True,
            evidence=Evidence.STATED,
            cite="README.md at the repository root, fetched here and read "
            "2026-09-30. The repository's LICENSE is the GPL-3.0's text, the "
            "README's licence for software, so the hardware's rests on the README",
            file="README.md",
            quote="Hardware is released under CERN Open Hardware Licence Version 2 - "
            "Strongly Reciprocal https://spdx.org/licenses/CERN-OHL-S-2.0.html",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/OLIMEX/ESP32-C3-DevKit-Lipo.git",
            # The newest of the four revisions, D: the variant names none.
            # HARDWARE/Hardware-revision-changes.txt calls it "Preliminary,
            # unreleased", and says D swaps back from C which of GPIO1 and
            # GPIO5 senses the battery and which the external power. Both
            # are header pads; in D their nets are /GPIO1\BAT_MEASURE and
            # /GPIO5\EXT_PWR_SENSE. C's way round is that file's word: C's
            # board is not fetched or read, so it is not traced (OH-294).
            wanted=(
                "HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D/ESP32-C3-DevKit-Lipo_Rev_D.kicad_pcb",
                "README.md",
            ),
            skipped=(
                ("HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D", "the rest of revision D's "
                 "directory: its KiCad schematic, project files, a schematic PDF, a "
                 "BOM, fp-info-cache, Gerbers/ (9 .gbr, 2 .drl) and packages3D/ (13 "
                 ".step, 2 .stp, 6 .wrl, one model per component); the pads and nets "
                 "are in the .kicad_pcb"),
                ("HARDWARE/ESP32-C3-DevKit-Lipo_Rev_A", "revision A, KiCad 5: board, "
                 "schematic, netlist, two symbol libraries, sym-lib-table, BOM, "
                 "PDFs, Gerbers/ (9 .gbr, 2 .drl) and 3d/ (8 .step, 2 .stp, 6 "
                 ".wrl, one model per component); revision D is the one read"),
                ("HARDWARE/ESP32-C3-DevKit-Lipo_Rev_B", "revision B, KiCad 5: board, "
                 "schematic, netlist, two symbol libraries, sym-lib-table, BOM, "
                 "PDFs, Gerbers/ (9 .gbr, 2 .drl) and 3d/ (8 .step, 2 .stp, 6 "
                 ".wrl, one model per component); revision D is the one read"),
                ("HARDWARE/ESP32-C3-DevKit-Lipo_Rev_C", "revision C: KiCad board, "
                 "schematic and project files, a schematic PDF, a BOM, fp-info-cache, "
                 "Gerbers/ (9 .gbr, 2 .drl) and packages3D/ (13 .step, 2 .stp, 6 "
                 ".wrl, one model per component); revision D is the one read"),
                ("HARDWARE/ESP32-C3-DevKit-Lipo-dimensions-revision-B.pdf",
                 "a dimensioned drawing of revision B"),
                ("HARDWARE/ESP32-C3-DevKit-Lipo-dimensions.jpg", "a dimensioned "
                 "drawing, opened 2026-09-30, of the board whose silkscreen reads "
                 "Rev.C; the outline is read from revision D's .kicad_pcb"),
                ("HARDWARE/Hardware-revision-changes.txt", "the changes between "
                 "revisions B, C and D, 664 bytes; opened 2026-09-30 and quoted in "
                 "this row's comment, not fetched"),
                ("DOCS", "user manuals per revision, copies of Espressif's chip "
                 "and module datasheets and reference manual, and five .jpg under "
                 "Images/; the pin table cites Espressif's own download"),
                ("SOFTWARE", "Arduino, ESPHome, PlatformIO and Telegram examples and "
                 "Arduino-board-settings.jpg; the pins are read from "
                 "arduino-esp32's variants/esp32c3-devkit-lipo, which the manifest "
                 "row names"),
                ("LICENSE", "the GPL-3.0's text, which the README gives the software"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D/ESP32-C3-DevKit-Lipo_Rev_D."
                "kicad_sch and one per earlier revision; listed, not fetched",
            ),
            schematic_pdf=Artefact(
                Published.YES, Evidence.LISTED,
                "HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D/ESP32-C3-DevKit-Lipo_Rev_D.pdf "
                "and one per earlier revision; listed, not fetched",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "HARDWARE/ESP32-C3-DevKit-Lipo_Rev_D/ESP32-C3-DevKit-Lipo_Rev_D."
                "kicad_pcb, KiCad version 20221018, read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL, Evidence.LISTED,
                "revisions A and B carry a .lib and a -cache.lib, KiCad 5 symbol "
                "libraries; no .kicad_mod or .kicad_sym",
            ),
            model_3d=Artefact(
                Published.YES, Evidence.LISTED,
                "42 .step, 8 .stp and 24 .wrl, all component-level: 16 in each of "
                "HARDWARE/<rev A and B>/3d/ and 21 in each of HARDWARE/<rev C and "
                "D>/packages3D/, a model per footprint -- C_0402_1005Metric, "
                "HN1x9-PinHeader_1x09_P2.54mm_Vertical, revision D's "
                "ESP32-C3-MINI-1-N4.STEP and the like. KiCad's per-footprint 3D "
                "library, as the olimex-esp32-poe row finds, not a model of the "
                "assembled board; not fetched",
            ),
            board_support=Artefact(
                Published.YES, Evidence.LISTED,
                "SOFTWARE/PLATFORMIO/esp32-c3-devkit-lipo.json, a PlatformIO board "
                "definition, and example sketches; not fetched",
            ),
        ),
        cite="OH-194: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file of revision D and the README fetched here and opened",
    ),
    Source(
        name="sparkfun-thing-plus-esp32-c5",
        vendor="SparkFun",
        model="one repository per board",
        size="1,636,441 bytes, the one blob fetched, as GitHub's tree lists it",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="the board design its sentence is placed in; the repository "
            "holds no licence file, and its README is one line naming the board",
            sampled=True,
            evidence=Evidence.OPENED,
            cite="Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pcb, fetched here and "
            "read 2026-09-30: its footprint SparkFun-Aesthetic:Creative_Commons_"
            "License carries the sentence on the layer the file names "
            "License.Info, as the Qwiic Pocket's FRAME1 carries it",
            file="Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pcb",
            quote="Released under the Creative Commons Attribution Share-Alike 4.0 License",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/sparkfun/SparkFun_Thing_Plus_ESP32-C5.git",
            commit="54d6828b4ddf66997be65d3cfeeec9deda37174d",
            wanted=("Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pcb",),
            skipped=(
                ("Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_sch", "the KiCad "
                 "schematic. Nothing reads it; the pads and nets are in the .kicad_pcb"),
                ("Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pro", "KiCad's project "
                 "settings file; nothing here reads one"),
                ("Hardware/Production", "a panelised .kicad_pcb of 19,386,731 bytes, "
                 "its gerbers, a zip of them and the panelizer's logs: fabrication "
                 "output derived from the design in Hardware/"),
                ("docs", "the product documentation site: pages, its configuration, "
                 "the schematic as a PDF, a zip of the design files and a copy of "
                 "Espressif's module datasheet"),
                ("README.md", "30 bytes, one heading naming the board; the licence "
                 "is read from the board file, which is fetched"),
                (".github", "the documentation site's deploy workflow; nothing about "
                 "the board"),
                (".gitignore", "the repository's ignore list; nothing about the board"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_sch, KiCad; listed, not "
                "fetched",
            ),
            schematic_pdf=Artefact(
                Published.YES, Evidence.OPENED,
                "docs/static/ref/SparkFun_Thing_Plus_ESP32_C5.pdf, opened 2026-09-30 "
                "and a rendering of the schematic; this row does not fetch it",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "Hardware/SparkFun_Thing_Plus_ESP32_C5.kicad_pcb, KiCad version "
                "20241229, read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.NO, Evidence.ABSENT,
                "no .kicad_mod or .kicad_sym in the tree listing; the footprints are "
                "inside the .kicad_pcb",
            ),
            model_3d=Artefact(Published.NO, Evidence.ABSENT, _NO_MESH),
            board_support=Artefact(
                Published.NO, Evidence.ABSENT,
                "no pin definitions in the tree listing; docs/ describes the Arduino "
                "setup in prose",
            ),
        ),
        cite="OH-194: GitHub's tree listing of the default branch, read 2026-09-30; "
        "the board file fetched here and opened, the licence read from it",
    ),
    # KiCad 5 (OH-198): its board file is version 20171130, which
    # tools/kicad.py reads by respelling it as KiCad 6 spells it. Revision A
    # is the only one HARDWARE/ publishes; its changes log calls it "initial
    # release". Read at commit 7b66d23cabba3c573a1e63d83363675b5fb74f06, the
    # default branch's head on 2026-10-08; the fetch takes the head, so a
    # later commit is re-read before it is trusted.
    Source(
        name="olimex-esp32-c6-evb",
        vendor="Olimex",
        model="one repository per board; HARDWARE/ holds one directory per "
        "revision, and revision A is the only one",
        size="651,418 + 1,115,980 + 344 bytes, the three blobs fetched, as "
        "GitHub's tree lists them",
        licence=Licence(
            name="CERN-OHL-1.2",
            covers="hardware, in the README's words; the same README puts software "
            "under GPL3 and documentation under CC BY-SA 3.0",
            sampled=True,
            evidence=Evidence.STATED,
            cite="README.md at the repository root, fetched here and read "
            "2026-10-08 at commit 7b66d23cabba3c573a1e63d83363675b5fb74f06. "
            "HARDWARE/README.md says the same of the design files. The root's "
            "Hardware-License-CERN_OHL_v_1_2.pdf, opened 2026-10-08, is the CERN "
            "OHL v1.2's own text and names no work, and the repository's LICENSE "
            "is the GPL-3.0's text, the README's licence for software, so the "
            "hardware's rests on the README",
            file="README.md",
            quote="Hardware is released under CERN OHL v1.2 license",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/OLIMEX/ESP32-C6-EVB.git",
            # The KiCad 7 copy in HARDWARE/Dimensions/ is fetched for the
            # tests that hold the KiCad 5 reading against it, and is read by
            # nothing else: it is a drawing derived from the board, not the
            # board.
            wanted=(
                "HARDWARE/Hardware-revision-A/ESP32-C6-EVB_Rev_A.kicad_pcb",
                "HARDWARE/Dimensions/ESP32-C6-EVB_DIMM_Rev_A.kicad_pcb",
                "README.md",
            ),
            skipped=(
                ("HARDWARE/Hardware-revision-A", "the rest of revision A's "
                 "directory: its KiCad 5 schematic, netlist, project file, symbol "
                 "library and its cache, sym-lib-table, a schematic PDF, a BOM as "
                 ".ods and .pdf, fp-info-cache, Gerbers/ (9 .gbr, 2 .drl) and 3d/ "
                 "(15 .step, 4 .stp, 7 .wrl, one model per footprint); the pads and "
                 "nets are in the .kicad_pcb"),
                ("HARDWARE/Dimensions", "the rest of the directory: "
                 "ESP32-C6-EVB_rev_A_dimensions.pdf, a dimensioned drawing. The "
                 "KiCad 7 copy of the board beside it is fetched, and read only "
                 "to cross-check the KiCad 5 reading"),
                ("HARDWARE/3D printed case", "two .stl meshes, a printed case's top "
                 "and bottom, made with Fusion 360 as HARDWARE/README.md says; not "
                 "the board"),
                ("HARDWARE/Hardware-revision-changes-log.txt", "133 bytes, opened "
                 "2026-10-08: revision A, the initial release, is its only entry"),
                ("HARDWARE/README.md", "281 bytes, opened 2026-10-08: the design "
                 "files are made with KiCAD and released under CERN OHL v1.2, as the "
                 "root README states"),
                ("Hardware-License-CERN_OHL_v_1_2.pdf", "the CERN OHL v1.2's own "
                 "text, 98,023 bytes, opened 2026-10-08; it names no work, and the "
                 "README says what it covers"),
                ("LICENSE", "the GPL-3.0's text, which the README gives the software"),
                ("DOCUMENTS", "the user manual, as .odt and as .pdf"),
                ("SOFTWARE", "Arduino, ESP-IDF, ESPHome and PlatformIO examples and "
                 "settings; the pins are read from arduino-esp32's "
                 "variants/esp32c6-evb, which the manifest row names"),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "HARDWARE/Hardware-revision-A/ESP32-C6-EVB_Rev_A.sch, KiCad 5; "
                "listed, not fetched",
            ),
            schematic_pdf=Artefact(
                Published.YES, Evidence.OPENED,
                "HARDWARE/Hardware-revision-A/ESP32-C6-EVB_Rev_A.pdf, opened "
                "2026-10-08 and a rendering of ESP32-C6-EVB_Rev_A.sch; this row does "
                "not fetch it",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "HARDWARE/Hardware-revision-A/ESP32-C6-EVB_Rev_A.kicad_pcb, KiCad "
                "version 20171130, KiCad 5, read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.PARTIAL, Evidence.LISTED,
                "revision A carries a .lib and a -cache.lib, KiCad 5 symbol "
                "libraries; no .kicad_mod or .kicad_sym",
            ),
            model_3d=Artefact(
                Published.YES, Evidence.LISTED,
                "15 .step, 4 .stp, 7 .wrl and 2 .stl. All but the two .stl are "
                "component-level, in HARDWARE/Hardware-revision-A/3d/, a model per "
                "footprint -- R_0402_1005Metric, ESP32-WROOM-32D-56544.STEP and the "
                "like -- KiCad's per-footprint 3D library, not a model of the "
                "assembled board; the two .stl are a printed case. Not fetched",
            ),
            board_support=Artefact(
                Published.YES, Evidence.LISTED,
                "SOFTWARE/PLATFORMIO/esp32-c6-evb.json, a PlatformIO board "
                "definition, and example sketches; not fetched",
            ),
        ),
        cite="OH-198: GitHub's tree listing of commit "
        "7b66d23cabba3c573a1e63d83363675b5fb74f06, the default branch's head, read "
        "2026-10-08; the board file of revision A, its KiCad 7 copy in "
        "HARDWARE/Dimensions/ and the README fetched here and opened",
    ),
    Source(
        name="seeed-opl-kicad-library",
        vendor="Seeed Studio",
        model="one library repository, with a KiCad project for two XIAO boards",
        size="946,818 + 908,800 + 20,137 bytes, the three blobs fetched",
        licence=Licence(
            name="CC BY-SA 4.0",
            covers="everything in the repository: a whole licence text at its "
            "root, naming no particular work",
            sampled=False,
            evidence=Evidence.OPENED,
            cite="LICENSE at the repository root, read 2026-12-24: the whole "
            "Creative Commons Attribution-ShareAlike 4.0 International Public "
            "License and nothing else, so it names no copyright holder. Seeed "
            "added it 2025-11-24 in 3cbc92c, 'Added the Creative Commons "
            "Attribution-ShareAlike 4.0 International Public License to the "
            "project.' It is the only licence file of the tree's 345 entries, "
            "and the README states no other terms. Neither board file carries "
            "a title block or a notice of its own",
            file="LICENSE",
            quote="Creative Commons Attribution-ShareAlike 4.0 International "
            "Public License",
        ),
        fetch=Fetch(
            transport=Transport.GIT_SPARSE,
            url="https://github.com/Seeed-Studio/OPL_Kicad_Library.git",
            commit="b0035c51eb0348bb3e165fdb2f2765fa3d1d17bd",
            wanted=(
                "Seeed Studio XIAO ESP32S3/ESP32S3.kicad_pcb",
                "Seeed Studio XIAO nRF52840 v1.3/Seeed Studio XIAO nRF52840 v1.3.kicad_pcb",
                "LICENSE",
            ),
            skipped=(
                (
                    "the component library",
                    "symbols and footprints of Seeed's Open Parts Library. The "
                    "composer reads the footprints embedded in each board file",
                ),
            ),
        ),
        artefacts=Artefacts(
            schematic_source=Artefact(
                Published.YES, Evidence.LISTED,
                "a .kicad_sch beside each board file; not fetched, because each "
                "board file's own footprints say what every passive is",
            ),
            schematic_pdf=Artefact(
                Published.NO, Evidence.LISTED, "no .pdf beside either board file",
            ),
            pcb_layout=Artefact(
                Published.YES, Evidence.OPENED,
                "ESP32S3.kicad_pcb and 'Seeed Studio XIAO nRF52840 "
                "v1.3.kicad_pcb', read by tools/kicad.py",
            ),
            footprints_symbols=Artefact(
                Published.YES, Evidence.LISTED,
                "the library the repository is named for; not fetched",
            ),
            model_3d=Artefact(
                Published.NO, Evidence.LISTED,
                "no mesh of either board. Seeed's STEPs of them are on their "
                "wiki, which states no licence for them",
            ),
            board_support=Artefact(
                Published.NO, Evidence.LISTED, "a KiCad library, no firmware",
            ),
        ),
        cite="OH-425: read 2026-12-24 by cloning the repository and "
        "comparing both boards with the pads this project simulates and with "
        "Seeed's own STEPs; not in the OH-23 survey",
    ),
)


def sources() -> tuple[Source, ...]:
    """Every source in the registry, in table order."""
    return SOURCES


def source(name: str) -> Source:
    """The source called `name`, or an error naming every source there is."""
    for candidate in SOURCES:
        if candidate.name == name:
            return candidate
    raise SourceError(
        f"no source called {name!r}. The registry holds: "
        f"{', '.join(candidate.name for candidate in SOURCES)}"
    )


def fetchable() -> tuple[Source, ...]:
    """The sources `tools/get_board_sources.py` can actually retrieve.

    Separated from `sources()` so that a vendor publishing behind a transport
    this project does not perform is *listed and excluded*, rather than
    quietly missing from the registry.
    """
    return tuple(
        candidate
        for candidate in SOURCES
        if candidate.fetch.transport in (Transport.GIT_SPARSE, Transport.HTTPS_FILE)
    )
