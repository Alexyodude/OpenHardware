#!/usr/bin/env python3
# OpenHardware - read EAGLE board files into pads, nets and an outline.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Parse an EAGLE `.brd` into placed pads, the nets on them, and the outline.

`tools/kicad.py` does this for Seeed, who publish KiCad. Nobody else does.
Adafruit and SparkFun publish EAGLE, Arduino publishes both, and the survey in
`docs/research/board-sources/` found EAGLE to be the most common format a
board vendor actually ships. This is the second parser behind
`tools/import_board.py`, which is what makes the importer a front end rather
than a Seeed tool.

## EAGLE 6 and later is XML, whatever the survey said

`docs/research/board-sources/sources.json` records SparkFun's `.sch` and `.brd`
as "EagleCAD, proprietary binary". They are not. Autodesk moved EAGLE to an
XML format at version 6, and the file this module was written against declares
`<eagle version="9.6.2">` with a plain `<?xml ...?>` header. The binary
description is true of EAGLE 5 and earlier, and of Cadence Allegro `.brd`,
which shares the extension and is **not** this format — see `read_board`,
which refuses it by name rather than producing nonsense from a binary blob.

## Units and origin, which are not KiCad's

* **Millimetres.** EAGLE stores coordinates in mm in the XML regardless of
  the grid unit the drawing displays — the file read here has
  `<grid unit="inch">` and mm coordinates throughout.
* **Y increases upward**, from an origin at the bottom-left. KiCad footprints
  put Y downward, and so does every `webui/boards/*.json` in this repository,
  because those are SVG pixel coordinates.

**This module reports the vendor's numbers unchanged.** A pad written
`y="52.07"` is reported as `52.07`. Flipping the axis is the importer's job
and happens once, at the point millimetres become pixels, so that a test can
compare what is parsed here against the literal text of the vendor's file.

## Placement, and how it was checked

A package holds pads at coordinates relative to its own origin; an `<element>`
places that package at a board coordinate with an optional rotation like
`R90`, `MR180` (mirrored) or `SR90` (spun). `place` turns counter-clockwise
first, then mirrors in x, then translates (OH-211). KiCad 7's own EAGLE
importer reads `MRd` the same way: `orientFootprintAndText` sets the
footprint's orientation to d + 180 and then flips it top to bottom
(pcbnew/plugins/eagle/eagle_plugin.cpp at tag 7.0.0, lines 1563-1566), and a
half turn followed by a flip top to bottom is a mirror in x.

That order is a convention, not something the file states, so it was checked
against evidence the transform does not use: **a routed signal's copper must
end on the pads it connects.** Over the SparkFun Thing Plus ESP32-C6 board:

* all 131 contact references on routed, unpoured nets land within 0.01 mm of
  the pad centre computed here;
* mirroring first and turning second -- the order this module used until
  OH-211 -- lands 120, with a worst miss of 2.08 mm. The two orders agree at
  MR0 and MR180 and are half a turn apart at MR90 and MR270, and the 11 it
  missed are the contacts of the board's mirrored parts at MR90 and MR270;
* turning clockwise lands 109, dropping the mirror lands 104 with a worst
  residual of 10.7 mm, and dropping the rotation lands 88. So the check is
  sensitive to the thing it is checking, which is the part that makes it
  worth running. Mirroring first scores 120 whichever way it turns, which is
  why the direction of the turn was not pinned here until the order was.

The other 76 contact references sit on poured nets, where there is no wire to
land on, and are excluded rather than counted as failures. Those numbers are
`test_routed_copper_lands_on_the_computed_pad_centres`'s; across all eight
EAGLE boards on disk, every routed contact of a mirrored part on an unpoured
net lands, which is
`test_every_routed_contact_of_a_mirrored_eagle_part_lands_on_its_own_nets_copper`.
"""

from __future__ import annotations

import collections
import dataclasses
import itertools
import math
import pathlib
import xml.etree.ElementTree as ET

#: The EAGLE layer holding the board outline. 20 is `Dimension` in every
#: EAGLE installation; it is a fixed layer number, not a per-file choice.
DIMENSION_LAYER = "20"

#: EAGLE's `Milling` layer: contours a fab routes, as against drills (OH-163).
MILLING_LAYER = "46"

#: The longest chord a flattened arc is drawn with, in mm (OH-235). It is
#: defined here and not in the composer because a reader must not import
#: the composer; `tools/compose_board_3d.ARC_CHORD_MM` is this number, for
#: KiCad arcs and drilled holes. A step of angle t stands off its
#: arc by the sagitta r(1 - cos(t/2)), so no point of a flattened arc is
#: further from the circle than r(1 - cos(min(chord / 2r, pi / 2))).
ARC_CHORD_MM = 0.2


#: A flattened arc drops an axis crossing this close (along the arc) to one of
#: its ends, in mm (OH-235). Keeping it would leave a segment shorter than the
#: composer's `CHAIN_TOLERANCE_MM` = 0.02, which reads as a false one-point
#: ring. Dropping it costs the bounding box at most eps^2 / 2r: 0.0005 mm on
#: the QT Py's r = 2.54 mm corners, and nothing on a wire that starts and ends
#: on an axis, as every fetched board's does. Two cases still leave a segment
#: under that tolerance, and neither is something a board outline draws: an
#: arc shorter than 0.04 mm with no crossing, whose floor of two halves it,
#: and two crossings closer than 0.02 mm, which needs r < 0.0127 mm.
AXIS_EPS_MM = 0.05


def arc_points(x1: float, y1: float, x2: float, y2: float, curve: float,
               chord: float = ARC_CHORD_MM) -> list[tuple[float, float]]:
    """The points of one EAGLE wire, first end to second.

    **`curve` is the angle the arc sweeps, in degrees, and its sign is the
    way round**: positive is counter-clockwise going from (x1, y1) to
    (x2, y2), in EAGLE's y-up frame. Autodesk's UL_WIRE help
    (https://help.autodesk.com/cloudhelp/ENU/Fusion-ECAD/files/ECD-ULP-WIRE.htm)
    says: "The valid range for curve is -360 to +360 ... Positive values for
    curve mean that the arc is drawn in a mathematically positive sense (i.e.
    counterclockwise)." KiCad's EAGLE importer agrees independently
    (`eagle_parser.cpp:512-534`, `ConvertArcCenter`, used for a wire at
    `pcb_io_eagle.cpp:808`). The centre therefore lies to the LEFT of the
    first-to-second direction for a positive minor arc, and to the right for
    a negative one; past 180 degrees the side flips. It is also held by
    `tests/rules/test_eagle.py` against Adafruit's own STEP of the QT Py
    ESP32-C3, whose r = 2.54 mm corners are convex.

    A zero `curve` is a line. Otherwise the sweep is split at the points
    where the arc is due east, north, west or south of its centre, and each
    piece is cut into `ceil(length / chord)` equal steps -- so no step is
    longer than `chord`, no point of the result is further from the true arc
    than `ARC_CHORD_MM` allows, and the arc has at least two segments. **The
    axis crossings are vertices**, so the bounding box is the arc's own, which
    is what `Board.extent_mm` promises -- except that a crossing within
    `AXIS_EPS_MM` of an end is dropped, which costs the box at most
    eps^2 / 2r. The ends are returned exactly as written, so a chain of wires
    still meets end to end.
    """
    where = f"wire ({x1}, {y1}) -> ({x2}, {y2}) curve {curve}"
    if not math.isfinite(curve) or abs(curve) > 360:
        raise EagleError(f"{where}: curve must be a number from -360 to 360")
    if curve == 0:
        return [(x1, y1), (x2, y2)]
    span = math.hypot(x2 - x1, y2 - y1)
    if span == 0:
        raise EagleError(f"{where}: both ends are the same point, so the arc "
                         f"has no radius")
    sweep = math.radians(curve)
    half = sweep / 2
    if abs(math.sin(half)) < 1e-12:
        raise EagleError(f"{where}: a whole turn has no radius from its two "
                         f"ends")
    radius = span / (2 * abs(math.sin(half)))
    # Left of the first-to-second direction, then along it by the apothem.
    offset = (span / 2) / math.tan(half)
    cx = (x1 + x2) / 2 - (y2 - y1) / span * offset
    cy = (y1 + y2) / 2 + (x2 - x1) / span * offset
    start = math.atan2(y1 - cy, x1 - cx)

    length = abs(sweep) * radius
    cuts = [0.0]
    for quarter in range(-8, 9):
        fraction = ((quarter * math.pi / 2) - start) / sweep
        if AXIS_EPS_MM < fraction * length < length - AXIS_EPS_MM:
            cuts.append(fraction)
    cuts = sorted(cuts) + [1.0]

    fractions = [0.0]
    for low, high in itertools.pairwise(cuts):
        steps = max(1, math.ceil((high - low) * length / chord))
        if len(cuts) == 2:
            steps = max(2, steps)
        fractions += [low + (high - low) * step / steps
                      for step in range(1, steps + 1)]
    points = [(cx + radius * math.cos(start + sweep * fraction),
               cy + radius * math.sin(start + sweep * fraction))
              for fraction in fractions]
    points[0], points[-1] = (x1, y1), (x2, y2)
    return points


class EagleError(Exception):
    """A file is not EAGLE XML, or does not hold what was asked of it."""


@dataclasses.dataclass(frozen=True)
class Pad:
    """One pad, placed in the board's millimetre space with Y upward.

    `kind` uses `tools/kicad.py`'s vocabulary rather than EAGLE's own, so the
    importer above can select through-hole pads without knowing which parser
    produced them. EAGLE's `<pad>` is always drilled and its `<smd>` never is,
    so the mapping is exact and needs no inference.
    """

    number: str
    kind: str  # thru_hole | smd
    x_mm: float
    y_mm: float
    width_mm: float
    height_mm: float
    #: The signal on this pad, which is the only place a *name* for it exists.
    #: A package pad is numbered, not named; `GND` and `IO7/SCL` come from
    #: `<signals>`. None means the pad is not connected to anything.
    net: str | None
    #: `rect | roundrect | circle | oval | custom`, and the ANGLE the pad's
    #: own rectangle makes with the board's x axis once it has been placed --
    #: not the angle stored in the file. Both are for DRAWING the copper and
    #: neither affects where a pad is, which is why they default and why every
    #: caller that only wants positions can ignore them.
    #:
    #: Empty and zero for an EAGLE board: `tools/eagle.py` reads `<smd>` and
    #: `<pad>`, neither of which this project has yet needed the shape of.
    shape: str = ""
    rotation_deg: float = 0.0
    #: Which side this pad's copper is on. A through-hole pad is on both, and
    #: says so; a surface-mount pad is on the side its footprint states.
    front: bool = True
    back: bool = False
    #: An unplated hole, which KiCad writes as a pad, `np_thru_hole`, and
    #: `compose_board_3d.from_kicad` gives the kind `smd`. Nothing is soldered
    #: to it and nothing is plated in it, so a placement holding one is not
    #: drawn by its copper (OH-163). Never set by this reader: EAGLE writes a
    #: hole as a `<hole>` and not as a pad, and `Board.holes` carries it.
    hole: bool = False


@dataclasses.dataclass(frozen=True)
class Segment:
    """A drawn line in millimetres. Named to match `tools/kicad.py`'s."""

    layer: str
    x1_mm: float
    y1_mm: float
    x2_mm: float
    y2_mm: float


@dataclasses.dataclass(frozen=True)
class Stroke:
    """A drawn line with the width it was drawn at. Named to match kicad's.

    Silkscreen is ink, so it covers area and the width is most of what makes
    it visible -- which is the whole difference from `Segment`, whose width on
    a board OUTLINE means nothing.
    """

    layer: str
    x1_mm: float
    y1_mm: float
    x2_mm: float
    y2_mm: float
    width_mm: float


@dataclasses.dataclass(frozen=True)
class Fill:
    """A filled polygon of ink, as its outline walks it, with the pen that
    outline is traced at. Named to match `tools/kicad.py`'s, which says why
    nothing is closed or split (OH-163)."""

    layer: str
    points: tuple[tuple[float, float], ...]
    width_mm: float


@dataclasses.dataclass(frozen=True)
class Via:
    """A plated hole joining layers, at its outside diameter. Named to match
    `tools/kicad.py`'s, and carrying no drill for the same reason: a via on
    these boards is covered, so what shows is the ring and not the hole."""

    x_mm: float
    y_mm: float
    diameter_mm: float


@dataclasses.dataclass(frozen=True)
class Hole:
    """An unplated hole drilled through the board (OH-163).

    In board millimetres with y upward. EAGLE writes one as a `<hole>` in the
    board's own `<plain>` -- the Arduino Uno's mounting holes -- or in a
    package, placed by its element as a pad at the same point is: SparkFun's
    standoffs, and the locating pegs of a USB-C socket. A KiCad footprint
    writes the same thing as an `np_thru_hole` pad, and
    `compose_board_3d.from_kicad` makes one of these of each. Neither is on
    the outline layer, so neither is a cutout of the outline.
    """

    x_mm: float
    y_mm: float
    drill_mm: float
    #: The element whose package drills it, or `""` for one the board drills
    #: in its own `<plain>`.
    element: str = ""
    #: A slot's length, where the hole is KiCad's oval drill, `drill_mm`
    #: being its width; `0.0` for a round hole. EAGLE's `<hole>` is round.
    slot_mm: float = 0.0


@dataclasses.dataclass(frozen=True)
class Element:
    """One placed component and the pads it puts on the board.

    **The placement is carried as well as applied.** `pads` already has the
    transform baked in, which is all a pad map needs; putting a *model* of the
    part on the board needs the transform itself, because a mesh has to be
    moved the same way the pads were. Added for OH-75, which stands a DIP-28
    and four headers on an Arduino Uno.
    """

    name: str
    library: str
    package: str
    pads: tuple[Pad, ...]
    #: Where the package's own origin sits on the board, in millimetres.
    x_mm: float = 0.0
    y_mm: float = 0.0
    #: Counter-clockwise degrees, and whether it is mirrored -- EAGLE's `rot`
    #: already decoded, so a caller never parses `"MR180"` a second time.
    #: `place()` is the authority on the order these are applied in.
    rotation: float = 0.0
    mirrored: bool = False
    #: `(min_x, min_y, max_x, max_y)` of the package's silkscreen, in the
    #: package's own local millimetres, or `None` where it draws none.
    #:
    #: **The pads say where the pins are and this says where the BODY is**,
    #: which is a different fact and the only one that pins down which way a
    #: part faces. A barrel jack's pins are symmetric about their own centre
    #: whichever way the barrel points, so anything anchored on pins alone can
    #: be 180 degrees out and measure perfectly -- which is exactly what
    #: happened to the Arduino Uno's, by 7.50 mm, until this was read.
    silk: tuple[float, float, float, float] | None = None
    #: Where the vendor draws the package's PIN-1 MARKER, in the package's own
    #: local millimetres, or `None` where they draw none.
    #:
    #: **A body says where a part sits and this says which way round it is**,
    #: which `silk` cannot: a body outline is symmetric on most packages, so
    #: comparing it against a placed model survives a half turn. The marker is
    #: the one thing on the drawing that does not. See
    #: `compose_board_3d.mark_miss`, and `_silk_mark` for what counts as one.
    mark: tuple[float, float] | None = None
    #: The element's `value`. The package alone can mislead: Adafruit's
    #: Feather ESP32-C6 places its module as package `ESP32-PICO-MINI`, value
    #: `ESP32-C6-MINI_MINI`.
    value: str | None = None
    #: What the package draws on the outline layer IS the board's outer ring,
    #: so it is the board and not a part on it (OH-163). Decided by
    #: `compose_board_3d.from_kicad` from `kicad.Placement.outline`; a
    #: package that draws only a slot or a notch is a part, and is not this.
    #: Never set here, because this reader takes the outline from the
    #: board's plain wires on layer 20 and no package's.
    edge: bool = False
    #: The meshes a KiCad footprint states for the part, by path, its hidden
    #: alternates left out -- `kicad.StatedModel.hidden` is KiCad's own "not
    #: this part" -- carried by `compose_board_3d.from_kicad`. A placement
    #: that puts down no pad and states a mesh claims a body, so it is not
    #: taken for ink (OH-163). Never set here: this reader reads no 3D
    #: package of EAGLE's.
    models: tuple[str, ...] = ()

    def pads_of(self, kind: str) -> tuple[Pad, ...]:
        return tuple(pad for pad in self.pads if pad.kind == kind)

    def pad_extent(self) -> tuple[float, float, float, float]:
        """(min_x, min_y, max_x, max_y) over every pad, in board millimetres.

        What a proposed 3D model for this package is checked against: a mesh
        that does not span the pads its own footprint puts down is not that
        part. Raises rather than returning an empty box, because "this element
        has no pads" is a different answer from "its pads are at the origin".
        """
        if not self.pads:
            raise EagleError(
                f"element {self.name!r} ({self.package}) places no pads, so it "
                f"has no extent to compare anything against"
            )
        xs = [pad.x_mm for pad in self.pads]
        ys = [pad.y_mm for pad in self.pads]
        return min(xs), min(ys), max(xs), max(ys)


@dataclasses.dataclass(frozen=True)
class Board:
    name: str
    version: str
    elements: tuple[Element, ...]
    outline: tuple[Segment, ...]
    #: The ink printed on the board, in board millimetres with y upward: an
    #: EAGLE board's silkscreen wires, its curved wires and ring circles as
    #: the strokes they flatten to (OH-122, OH-262).
    silk: tuple[Stroke, ...] = ()
    #: The ink filled rather than stroked, in the same frame (OH-163): an
    #: EAGLE board's solid `<polygon>`s, curved edges flattened (OH-305), its
    #: rectangles and filled circles and dots (OH-262) on those layers, and a
    #: KiCad board's filled polygons as `compose_board_3d.from_kicad` gives
    #: them.
    silk_fills: tuple[Fill, ...] = ()
    #: What was on those layers and is not in `silk` or `silk_fills`, counted
    #: by kind, so a caption can say what it left out.
    silk_unread: tuple[tuple[str, int], ...] = ()
    #: A KiCad board's silkscreen text, as `kicad.Text` items in KiCad's own
    #: y-down frame -- **the one field here NOT in this module's y-up frame**,
    #: because what turns it into ink is KiCad's own layout arithmetic, done
    #: where KiCad does it; `compose_board_3d.letter` negates y on the strokes
    #: it makes, as `from_kicad` does every other coordinate (OH-163). Empty
    #: for an EAGLE board, whose `<text>` stays counted in `silk_unread`.
    kicad_text: tuple[object, ...] = ()
    #: The routed copper on the two outer layers, and the plated holes joining
    #: them. Both readers fill these; what neither draws is counted below.
    traces: tuple[Stroke, ...] = ()
    trace_arcs: tuple[object, ...] = ()
    vias: tuple[Via, ...] = ()
    traces_unread: tuple[tuple[str, int], ...] = ()
    #: Every unplated hole drilled through the board (OH-163): an EAGLE
    #: board's `<hole>`s, its own and each placed package's, and a KiCad
    #: board's `np_thru_hole` pads, which `from_kicad` gives here as well as
    #: among its elements' pads. A hole KiCad mills on Edge.Cuts is not here:
    #: it is in `outline`.
    holes: tuple[Hole, ...] = ()
    #: What is on the outline layers and is NOT in `outline`, counted by kind
    #: (OH-163, from its review), so the composer says what it did not read
    #: rather than passing over it. See `read_board`. Empty for a KiCad
    #: board, whose reader refuses what it cannot read there instead.
    outline_unread: tuple[tuple[str, int], ...] = ()

    def element(self, name: str) -> Element:
        for candidate in self.elements:
            if candidate.name == name:
                return candidate
        raise EagleError(
            f"{self.name}: no element called {name!r}. This board places: "
            f"{', '.join(candidate.name for candidate in self.elements)}"
        )

    def extent_mm(self) -> tuple[float, float, float, float]:
        """(min_x, min_y, max_x, max_y) of the drawn outline.

        Exact for arcs (OH-235): an outline wire's `curve` is read by
        `read_board` into the points of its arc, and `arc_points` includes the
        points where an arc crosses an axis, so the extreme of a bulge is a
        vertex and not the sagitta short of it -- to within eps^2 / 2r
        (`AXIS_EPS_MM`), where a crossing lies that close to a wire's end.
        """
        if not self.outline:
            raise EagleError(
                f"{self.name}: no wires on layer {DIMENSION_LAYER} (Dimension), so "
                f"the board has no outline to measure. Refusing to invent one."
            )
        xs = [value for seg in self.outline for value in (seg.x1_mm, seg.x2_mm)]
        ys = [value for seg in self.outline for value in (seg.y1_mm, seg.y2_mm)]
        return min(xs), min(ys), max(xs), max(ys)


def place(
    x_mm: float, y_mm: float, origin: tuple[float, float], rot: str | None
) -> tuple[float, float]:
    """Move a package-local point to board coordinates.

    Turn counter-clockwise, then mirror in x, then translate — the order
    checked against routed copper in this module's docstring (OH-211). `rot`
    is EAGLE's own spelling: an optional `S` (spin, which does not move the
    pad), an optional `M` (mirrored), then `R` and the angle in degrees.

    **A turn by d followed by a mirror in x is the same map as the mirror
    followed by a turn by -d**, and it is computed the second way. At MR0 and
    MR180, where turning first and mirroring first agree, that is then the
    very arithmetic this did before OH-211, bit for bit, so a composed board
    changes only where a placement moved.
    """
    degrees, mirrored = _rotation(rot)
    if mirrored:
        x_mm = -x_mm
        degrees = (-degrees) % 360.0
    angle = math.radians(degrees)
    cos, sin = math.cos(angle), math.sin(angle)
    return (
        origin[0] + x_mm * cos - y_mm * sin,
        origin[1] + x_mm * sin + y_mm * cos,
    )


def _rotation(rot: str | None) -> tuple[float, bool]:
    """`"MR90"` to `(90.0, True)`. Errors name the value they could not read."""
    if not rot:
        return 0.0, False
    mirrored = "M" in rot
    digits = rot.lstrip("SMR")
    try:
        return float(digits or 0.0), mirrored
    except ValueError as exc:
        raise EagleError(
            f"cannot read the rotation {rot!r}: expected an optional S and M, "
            f"then R and an angle, as in R90 or MR180"
        ) from exc


def _float(node: ET.Element, attribute: str, where: str) -> float:
    raw = node.get(attribute)
    if raw is None:
        raise EagleError(f"{where}: <{node.tag}> has no {attribute!r} attribute")
    try:
        return float(raw)
    except ValueError as exc:
        raise EagleError(
            f"{where}: <{node.tag}> {attribute}={raw!r} is not a number"
        ) from exc


def _nets(board: ET.Element) -> dict[tuple[str, str], str]:
    """(element, pad) to signal name, from `<signals>`.

    This is the join that gives a pad a *name*. A package pad is numbered; the
    label a person reads off the silkscreen is the net, and the two only meet
    here. `tools/kicad.py` needs a separate `.kicad_sym` file for the same
    thing; EAGLE keeps it in the board.
    """
    named: dict[tuple[str, str], str] = {}
    for signal in board.findall("signals/signal"):
        name = signal.get("name")
        if name is None:
            continue
        for ref in signal.findall("contactref"):
            element, pad = ref.get("element"), ref.get("pad")
            if element is not None and pad is not None:
                named[(element, pad)] = name
    return named


def _packages(board: ET.Element) -> dict[tuple[str, str], ET.Element]:
    """(library, package) to the package node, for placement to look up."""
    found: dict[tuple[str, str], ET.Element] = {}
    for library in board.findall("libraries/library"):
        lib_name = library.get("name")
        if lib_name is None:
            continue
        for package in library.findall("packages/package"):
            pkg_name = package.get("name")
            if pkg_name is not None:
                found[(lib_name, pkg_name)] = package
    return found


def _element_pads(
    node: ET.Element,
    package: ET.Element,
    nets: dict[tuple[str, str], str],
    where: str,
) -> tuple[Pad, ...]:
    name = node.get("name") or ""
    origin = (_float(node, "x", where), _float(node, "y", where))
    rot = node.get("rot")
    turn, mirrored = _rotation(rot)

    pads: list[Pad] = []
    for drilled in package.findall("pad"):
        number = drilled.get("name") or ""
        x, y = place(
            _float(drilled, "x", where), _float(drilled, "y", where), origin, rot
        )
        # `diameter` is optional: EAGLE lets the design rules decide it, and
        # then the attribute is absent. The drill is always there, so it is
        # the fallback. This affects only the drawn size of the pad — the
        # centre, which is the thing this repository actually wires to, is
        # exact either way.
        size = drilled.get("diameter")
        width = float(size) if size else _float(drilled, "drill", where)
        pads.append(Pad(
            number, "thru_hole", x, y, width, width, nets.get((name, number)),
            # **EAGLE's pad shapes are not KiCad's**, so they are translated
            # here rather than passed through: `long` is an oval, `square`
            # and `offset` are rectangles, and `round` and `octagon` are near
            # enough a circle at the size a pad is drawn. A through-hole pad
            # with no `shape` at all takes EAGLE's own default, which is
            # round -- the Uno's 308 pads say nothing and are all round.
            shape=_EAGLE_PAD_SHAPES.get(drilled.get("shape") or "round", "circle"),
            rotation_deg=turn + _rotation(drilled.get("rot"))[0],
            # A drilled pad goes through the board, so its copper is on both
            # sides. EAGLE has no per-pad layer for it and does not need one.
            front=True, back=True,
        ))

    for surface in package.findall("smd"):
        number = surface.get("name") or ""
        x, y = place(
            _float(surface, "x", where), _float(surface, "y", where), origin, rot
        )
        # dx/dy are the pad's own axes and the pad's own ANGLE turns them,
        # which is why that angle is carried now: a pad map only ever wanted
        # centres, and drawing the copper wants the rectangle. Layer 1 is
        # EAGLE's top and 16 its bottom -- **of the PACKAGE**, and a mirrored
        # element puts the whole package on the other face, which `_ink`
        # already did for its silkscreen and this did not do for its copper
        # (OH-180): the Uno's GROUND solder jumper is mirrored and its two
        # pads were drawn on top from OH-110 on, and the QT Py's ESP32-C3's
        # 33 pads with it, on a board whose file puts them underneath.
        layer = surface.get("layer") or "1"
        if mirrored:
            layer = {"1": "16", "16": "1"}.get(layer, layer)
        pads.append(
            Pad(
                number,
                "smd",
                x,
                y,
                _float(surface, "dx", where),
                _float(surface, "dy", where),
                nets.get((name, number)),
                shape="roundrect" if surface.get("roundness") else "rect",
                rotation_deg=turn + _rotation(surface.get("rot"))[0],
                front=layer == "1",
                back=layer == "16",
            )
        )
    if mirrored:
        # A mirrored element is turned and then reflected in x -- the rule
        # `place` applies to every pad centre above (OH-211) -- and a
        # reflection reverses the sense of an angle, so the pad's own angle
        # plus the element's turn comes out negated. The Uno's GROUND jumper
        # is mirrored (MR0), as are the QT Py's ESP32-C3 and the Thing Plus's
        # underside resistors, which is what exercises it. (This said the Uno
        # placed nothing mirrored until OH-180 read the file.)
        pads = [dataclasses.replace(pad, rotation_deg=-pad.rotation_deg)
                for pad in pads]
    return tuple(pads)


#: EAGLE's `<pad shape>` in `tools/kicad.py`'s vocabulary, which is the one
#: `compose_board_3d.pad_outline` draws from. Two libraries, one drawing.
_EAGLE_PAD_SHAPES = {
    "round": "circle", "octagon": "circle",
    "square": "rect", "offset": "rect", "long": "oval",
}


#: EAGLE's silkscreen layers: 21 is `tPlace`, the outline a component's body
#: is drawn as, and 51 is `tDocu`, where a library that keeps the courtyard
#: separate from the assembly drawing puts the rest of it. Both are read
#: because vendors disagree about which to use and this needs the body, not a
#: layer number.
SILK_LAYERS = ("21", "51")


def _silk_extent(package: ET.Element) -> tuple[float, float, float, float] | None:
    """The package's drawn body, in its own local millimetres, or None.

    Wires only. A `<text>` is a reference designator that EAGLE places outside
    the part as often as on it, and including one would make a 5 mm capacitor
    measure 15. Circles and rectangles are not read either: no package in the
    tree this was written against draws its body with them, and a partial
    extent that looks complete is worse than none at all.
    """
    xs: list[float] = []
    ys: list[float] = []
    for wire in package.findall("wire"):
        if wire.get("layer") in SILK_LAYERS:
            xs += [float(wire.get("x1")), float(wire.get("x2"))]
            ys += [float(wire.get("y1")), float(wire.get("y2"))]
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


def _silk_mark(package: ET.Element) -> tuple[float, float] | None:
    """The package's pin-1 marker, in its own local millimetres, or None.

    **What counts as one is CURVATURE**, and that is a reading of the drawing
    rather than a guess at intent. A package body is drawn with straight
    wires; the two things a library curves on the silkscreen are the DIP
    notch, written as a wire with a `curve` attribute, and the corner dot,
    written as a `<circle>`. Arduino's own `DIL28-3` draws the first at
    x -18.542, the end its pad 1 is at, and its `MLF32` draws the second at
    (-1.600, 1.600), the corner its pad 1 is at.

    The centroid of every such feature is returned, and the caller decides
    whether it is off-centre enough to mean anything -- because curvature
    alone does not: `PANASONIC_D` draws its can as two arcs whose centroid is
    the package origin to the micron, and `TS42` draws a button as two
    concentric circles. Both are outlines that happen to be round, and both
    correctly say nothing about which way round the part goes. See
    `compose_board_3d.MARK_OFFSET_FRACTION` for the number that separates them
    and the margin it was measured to have.
    """
    marks: list[tuple[float, float]] = []
    for wire in package.findall("wire"):
        if wire.get("layer") in SILK_LAYERS and wire.get("curve") is not None:
            marks.append(((float(wire.get("x1")) + float(wire.get("x2"))) / 2,
                          (float(wire.get("y1")) + float(wire.get("y2"))) / 2))
    for circle in package.findall("circle"):
        if circle.get("layer") in SILK_LAYERS:
            marks.append((float(circle.get("x")), float(circle.get("y"))))
    if not marks:
        return None
    return (sum(m[0] for m in marks) / len(marks),
            sum(m[1] for m in marks) / len(marks))


def _open(path: pathlib.Path, wanted: str, text: str | None = None) -> ET.Element:
    """The `<eagle>` root of `path`, or an error saying what the file is instead.

    Shared by the board and schematic readers because the way an EAGLE file
    fails to be one is the same either way, and the message that matters --
    naming the binary formats that share these extensions — should not exist
    in two versions that can drift apart. `text`, where given, is parsed in
    place of the file, and `path` only names it.
    """
    try:
        root = ET.fromstring(text) if text is not None else ET.parse(path).getroot()
    except ET.ParseError as exc:
        raise EagleError(
            f"{path}: not XML, so not an EAGLE 6-or-later {wanted} ({exc}). "
            f"EAGLE 5 and earlier are binary, and so are Cadence Allegro .brd "
            f"and Altium .SchDoc; none can be read here."
        ) from exc
    except OSError as exc:
        raise EagleError(f"{path}: {exc}") from exc

    if root.tag != "eagle":
        raise EagleError(
            f"{path}: XML, but the root element is <{root.tag}>, not <eagle>"
        )
    return root


#: EAGLE's two silkscreen INK layers in `tools/kicad.py`'s vocabulary, which
#: is what draws them: 21 is `tPlace` and 22 is `bPlace`. Layer 51 (`tDocu`)
#: deliberately stays out -- `_silk_extent` reads it for a BODY extent, but as
#: ink it holds courtyards and keep-outs a real board does not print.
INK_LAYERS = {"21": "F.SilkS", "22": "B.SilkS"}

#: The fewest segments a silkscreen circle is drawn with (OH-262): a dot of
#: r 0.1 mm flattened at `ARC_CHORD_MM` alone would be a square. A ring's
#: steps are kept no shorter than `CIRCLE_STEP_FLOOR_MM`, the composer's
#: `CHAIN_TOLERANCE_MM`, which a reader must not import; a disc is a fill,
#: never chained, so it always has at least `CIRCLE_SEGMENTS`.
CIRCLE_SEGMENTS = 16
CIRCLE_STEP_FLOOR_MM = 0.02


def _ink(board: ET.Element, elements: list[Element], packages: dict
         ) -> tuple[tuple[Stroke, ...], tuple[Fill, ...], tuple[tuple[str, int], ...]]:
    """Every silkscreen wire and ring circle on the board, as placed strokes,
    and every polygon, rectangle and filled circle, as placed fills.

    **The Arduino Uno printed nothing because this did not exist** (OH-122):
    `read_board` built `Board` with the `silk` default, so `compose` said
    `ink front 0, ink back 0` -- with no `not ink` line either -- while the
    KiCad boards drew 81-1518 strokes a face. Counted in Arduino's file: 428
    layer-21 wires on placed packages and 4 board-level, all straight, NO
    FONT NEEDED.

    Two sources, transformed exactly as their pads are:

      * board-level `<plain>` wires, already in board coordinates;
      * each element's package wires, through `place` with the element's own
        spelling -- and **a mirrored element swaps its ink to the other
        face**, because EAGLE's `MR` puts the whole package on the underside.

    **A polygon is a fill, and SparkFun letter their labels with them**
    (OH-163): each glyph one `<polygon>`, and one with a counter a keyhole
    outline, the rim walking in along a bridge and round the hole -- read as
    walked, every vertex placed as a wire's ends are, and the polygon's
    `width` carried as the pen its outline is traced at, as EAGLE is
    understood to draw a polygon off the copper layers; no fetched plot holds
    that. **So is a rectangle**: Adafruit's Feather logo is thousands of
    them, a bitmap turned into runs a pixel tall, each read as a filled quad,
    turned by its own `rot` about its own centre and then placed.

    **A curved wire is the strokes `arc_points` flattens it to, and a circle
    a ring of them or a disc** (OH-262): the Uno's DIP notches, Adafruit's
    rounded corners, everyone's pin-1 dots.

    What is NOT read is counted by kind, the same contract `kicad._silk_of`
    keeps: text, an arc `arc_points` refuses, a circle with no radius, and a
    polygon poured other than solid or with an edge `arc_points` refuses; so
    the composer prints what it left out instead of leaving silence. A
    polygon's curved edge -- SparkFun's open-hardware gear -- is flattened
    as a curved wire is (OH-305).
    """
    strokes: list[Stroke] = []
    fills: list[Fill] = []
    unread: collections.Counter = collections.Counter()

    def take(wire: ET.Element, layer: str,
             transform=None) -> None:
        # A curved wire is the strokes `arc_points` flattens it to (OH-262),
        # flattened where the package draws it and each point then placed,
        # so a mirror reverses its sweep as it does every other point.
        x1, y1 = float(wire.get("x1")), float(wire.get("y1"))
        x2, y2 = float(wire.get("x2")), float(wire.get("y2"))
        try:
            points = arc_points(x1, y1, x2, y2, float(wire.get("curve") or 0.0))
        except EagleError:
            unread["arc"] += 1
            return
        trace(points, layer, float(wire.get("width") or 0.0), transform)

    def trace(points: list[tuple[float, float]], layer: str, width: float,
              transform=None) -> None:
        if transform is not None:
            points = [transform(x, y) for x, y in points]
        for (ax, ay), (bx, by) in itertools.pairwise(points):
            strokes.append(Stroke(layer, ax, ay, bx, by, width))

    def circle(node: ET.Element, layer: str, transform=None) -> None:
        # EAGLE's `width` is the pen a circle is drawn at, centred on its
        # `radius`, and a width of 0 is a filled disc (OH-262). A pen at
        # least as wide as the radius leaves no hole, so that ring is the
        # disc its outer edge bounds: pin-1 dots of r 0.07-0.127 mm under a
        # 0.13-0.3 mm pen, which as strokes -- each the rectangle its pen
        # sweeps -- drew as notched crosses.
        x, y = float(node.get("x")), float(node.get("y"))
        radius = float(node.get("radius"))
        width = float(node.get("width") or 0.0)
        if not radius > 0:
            unread["circle"] += 1
            return
        dot = width / 2 >= radius
        filled = dot or width == 0
        drawn = radius + width / 2 if dot else radius
        step = 2 * math.pi * drawn / CIRCLE_SEGMENTS
        if not filled:
            # Only strokes are chained end to end, so only a ring's steps
            # are kept above the composer's chaining tolerance; a disc keeps
            # all `CIRCLE_SEGMENTS` however small it is.
            step = max(step, CIRCLE_STEP_FLOOR_MM)
        chord = min(ARC_CHORD_MM, step)
        # Two half turns, because `arc_points` has no radius for a whole one.
        ring = (arc_points(x + drawn, y, x - drawn, y, 180.0, chord)
                + arc_points(x - drawn, y, x + drawn, y, 180.0, chord)[1:])
        if not filled:
            trace(ring, layer, width, transform)
            return
        ring = ring[:-1]
        if transform is not None:
            ring = [transform(px, py) for px, py in ring]
        fills.append(Fill(layer, tuple(ring), 0.0))

    def fill(polygon: ET.Element, layer: str, transform=None) -> None:
        # A vertex's `curve` is the sweep of the edge leaving it, the last
        # vertex's the edge closing the ring (OH-305): read so, each of
        # SparkFun's three gears is a simple ring, and read as the edge
        # arriving, or with the sign flipped, each crosses itself. Each is
        # flattened by `arc_points` before the polygon is placed, so a mirror
        # reverses it.
        corners = polygon.findall("vertex")
        if (polygon.get("pour") or "solid") != "solid":
            unread["polygon"] += 1
            return
        ends = [(float(corner.get("x")), float(corner.get("y"))) for corner in corners]
        points = []
        try:
            for corner, here, there in zip(corners, ends, ends[1:] + ends[:1]):
                points += arc_points(*here, *there, float(corner.get("curve") or 0))[:-1]
        except EagleError:
            unread["polygon"] += 1
            return
        if transform is not None:
            points = [transform(x, y) for x, y in points]
        fills.append(Fill(layer, tuple(points), float(polygon.get("width") or 0.0)))

    def rectangle(node: ET.Element, layer: str, transform=None) -> None:
        # Turned by its own `rot` about its own centre, then placed as a
        # vertex is. Filled, no pen. In `place`'s order a turn by d and then
        # a mirror in x is a turn by -d after the mirror, and a mirror leaves
        # a rectangle the same: so MR30 stands at -30 degrees (OH-163).
        degrees, mirrored = _rotation(node.get("rot"))
        degrees = -degrees if mirrored else degrees
        x1, y1, x2, y2 = (float(node.get(key)) for key in ("x1", "y1", "x2", "y2"))
        centre, half = ((x1 + x2) / 2, (y1 + y2) / 2), ((x2 - x1) / 2, (y2 - y1) / 2)
        turn = math.radians(degrees)
        cos, sin = math.cos(turn), math.sin(turn)
        points = [(centre[0] + dx * cos - dy * sin, centre[1] + dx * sin + dy * cos)
                  for dx, dy in ((-half[0], -half[1]), (half[0], -half[1]),
                                 (half[0], half[1]), (-half[0], half[1]))]
        if transform is not None:
            points = [transform(x, y) for x, y in points]
        fills.append(Fill(layer, tuple(points), 0.0))

    for wire in board.findall("plain/wire"):
        layer = INK_LAYERS.get(wire.get("layer"))
        if layer is not None:
            take(wire, layer)
    for polygon in board.findall("plain/polygon"):
        layer = INK_LAYERS.get(polygon.get("layer"))
        if layer is not None:
            fill(polygon, layer)
    for node in board.findall("plain/rectangle"):
        layer = INK_LAYERS.get(node.get("layer"))
        if layer is not None:
            rectangle(node, layer)
    for node in board.findall("plain/circle"):
        layer = INK_LAYERS.get(node.get("layer"))
        if layer is not None:
            circle(node, layer)
    for node in board.findall("plain/text"):
        if node.get("layer") in INK_LAYERS:
            unread["text"] += 1

    for element in elements:
        package = packages[(element.library, element.package)]
        spelling = (("MR" if element.mirrored else "R")
                    + str(int(element.rotation)))
        origin = (element.x_mm, element.y_mm)

        def placed(x: float, y: float,
                   _origin=origin, _spelling=spelling) -> tuple[float, float]:
            return place(x, y, _origin, _spelling)

        for wire in package.findall("wire"):
            layer = INK_LAYERS.get(wire.get("layer"))
            if layer is None:
                continue
            if element.mirrored:
                layer = "B.SilkS" if layer == "F.SilkS" else "F.SilkS"
            take(wire, layer, placed)
        for polygon in package.findall("polygon"):
            layer = INK_LAYERS.get(polygon.get("layer"))
            if layer is None:
                continue
            if element.mirrored:
                layer = "B.SilkS" if layer == "F.SilkS" else "F.SilkS"
            fill(polygon, layer, placed)
        for node in package.findall("rectangle"):
            layer = INK_LAYERS.get(node.get("layer"))
            if layer is None:
                continue
            if element.mirrored:
                layer = "B.SilkS" if layer == "F.SilkS" else "F.SilkS"
            rectangle(node, layer, placed)
        for node in package.findall("circle"):
            layer = INK_LAYERS.get(node.get("layer"))
            if layer is None:
                continue
            if element.mirrored:
                layer = "B.SilkS" if layer == "F.SilkS" else "F.SilkS"
            circle(node, layer, placed)
        for node in package.findall("text"):
            if node.get("layer") in INK_LAYERS:
                unread["text"] += 1
    return tuple(strokes), tuple(fills), tuple(sorted(unread.items()))


def read_board(path: pathlib.Path, text: str | None = None) -> Board:
    """Read one EAGLE `.brd`, or `text` already read from it.

    Refuses anything that is not EAGLE XML **by name**. The extension is not
    enough: Cadence Allegro writes `.brd` too, and the Raspberry Pi Pico
    design files ship one. Handing a binary Allegro board to an XML parser
    would fail somewhere deep with a message about byte 0, so the check is up
    front and says which format was found instead.
    """
    root = _open(path, "board", text)
    board = root.find("drawing/board")
    if board is None:
        raise EagleError(
            f"{path}: an EAGLE file, but it holds no <board> — a .sch has "
            f"<schematic> and a .lbr has <library>, and neither carries the "
            f"placed geometry this needs"
        )

    nets = _nets(board)
    packages = _packages(board)
    holes = [Hole(_float(hole, "x", str(path)), _float(hole, "y", str(path)),
                  _float(hole, "drill", str(path)))
             for hole in board.findall("plain/hole")]

    elements: list[Element] = []
    for node in board.findall("elements/element"):
        name = node.get("name") or ""
        key = (node.get("library") or "", node.get("package") or "")
        package = packages.get(key)
        if package is None:
            raise EagleError(
                f"{path}: element {name!r} places package {key[1]!r} from library "
                f"{key[0]!r}, which the file does not contain"
            )
        where = f"{path}: element {name!r}"
        # A package's hole is placed by the element's own spelling, as its
        # pads are in `_element_pads` (OH-163).
        origin = (_float(node, "x", where), _float(node, "y", where))
        holes += [Hole(*place(_float(hole, "x", where), _float(hole, "y", where),
                              origin, node.get("rot")),
                       _float(hole, "drill", where), name)
                  for hole in package.findall("hole")]
        degrees, mirrored = _rotation(node.get("rot"))
        elements.append(
            Element(
                name,
                key[0],
                key[1],
                _element_pads(node, package, nets, where),
                _float(node, "x", where),
                _float(node, "y", where),
                degrees,
                mirrored,
                _silk_extent(package),
                _silk_mark(package),
                node.get("value"),
            )
        )
    if not elements:
        raise EagleError(f"{path}: places no elements; refusing to report an empty board")

    # A wire's `curve` is read (OH-235): a curved one becomes the segments of
    # its flattened arc, so the outline is the vendor's shape and not the chord.
    outline: list[Segment] = []
    for wire in board.findall("plain/wire"):
        if wire.get("layer") != DIMENSION_LAYER:
            continue
        ends = (_float(wire, "x1", str(path)), _float(wire, "y1", str(path)),
                _float(wire, "x2", str(path)), _float(wire, "y2", str(path)))
        curve = _float(wire, "curve", str(path)) if wire.get("curve") else 0.0
        try:
            points = arc_points(*ends, curve)
        except EagleError as exc:
            raise EagleError(f"{path}: Dimension {exc}") from exc
        outline += [Segment(DIMENSION_LAYER, ax, ay, bx, by)
                    for (ax, ay), (bx, by) in itertools.pairwise(points)]
    tracks, vias, unrouted = _routing(board, str(path))
    silk, silk_fills, silk_unread = _ink(board, elements, packages)
    return Board(path.stem, root.get("version") or "unknown", tuple(elements),
                 tuple(outline), silk=silk, silk_fills=silk_fills,
                 silk_unread=silk_unread,
                 traces=tracks, vias=vias,
                 traces_unread=unrouted, holes=tuple(holes),
                 outline_unread=_unmilled(board, elements, packages, outline))


#: The shapes a fab mills when they are on Dimension or Milling: what
#: `_unmilled` counts. Text on either layer mills nothing.
MILLED_SHAPES = ("wire", "circle", "rectangle", "polygon")


def _unmilled(board: ET.Element, elements: list[Element], packages: dict,
              outline: list[Segment]) -> tuple[tuple[str, int], ...]:
    """What a fab mills and `read_board` does not read into the outline,
    counted by kind (OH-163, from its review), where it was passed over:

      * a shape on Dimension in the board's `<plain>` other than a wire --
        a `<circle>` there is a round cut, or a round board;
      * any shape on Dimension in a placed package, which EAGLE mills with
        the board's own as KiCad mills a footprint's Edge.Cuts: it is not
        placed into the outline here, so it is counted, once a placement;
      * a shape on Milling in the board's `<plain>` with a point strictly
        inside the outline's extent; one on the extent's edge is not. One
        wholly outside it is no part of the board -- SparkFun's Pro Micro
        marks a v-score above its board so.

    **What the extent test cannot see, both ways.** It looks at a shape's
    stated points only -- a wire's two ends, a circle's centre, a polygon's
    vertices -- so a Milling wire or circle that crosses the board with none
    of those inside is NOT counted, which under-counts. And a concave
    outline's extent takes in its notches, so a Milling mark lying in one,
    off the board, IS counted, which over-counts.

    A package's Milling is not counted: on the boards this composes each
    such shape was found by hand to sit on a plated pad -- closed outlines
    of no width in Adafruit's USB-C socket, open centre lines 0.6 mm wide in
    SparkFun's -- so it is a plated slot, and a plated drill is counted
    nowhere (see `compose_board_3d.compose`).
    """
    unread: collections.Counter = collections.Counter()
    xs = [value for seg in outline for value in (seg.x1_mm, seg.x2_mm)]
    ys = [value for seg in outline for value in (seg.y1_mm, seg.y2_mm)]

    def inside(node: ET.Element) -> bool:
        if not xs:
            return True
        points = [(node.get(f"x{n}"), node.get(f"y{n}")) for n in ("", "1", "2")]
        points += [(vertex.get("x"), vertex.get("y")) for vertex in node.findall("vertex")]
        return any(min(xs) < float(x) < max(xs) and min(ys) < float(y) < max(ys)
                   for x, y in points if x is not None and y is not None)

    for node in board.findall("plain/*"):
        if node.tag not in MILLED_SHAPES:
            continue
        if node.get("layer") == DIMENSION_LAYER and node.tag != "wire":
            unread[f"{node.tag} on Dimension"] += 1
        elif node.get("layer") == MILLING_LAYER and inside(node):
            unread[f"{node.tag} on Milling inside the outline"] += 1
    for element in elements:
        for node in packages[(element.library, element.package)]:
            if node.tag in MILLED_SHAPES and node.get("layer") == DIMENSION_LAYER:
                unread[f"package {node.tag} on Dimension"] += 1
    return tuple(sorted(unread.items()))


#: EAGLE's copper layers by number: 1 is the top and 16 the bottom, named here
#: in `tools/kicad.py`'s vocabulary because that is what draws them.
#:
#: **Layer 19 is `Unrouted` and it must never be in this table.** An airwire is
#: a connection the router has NOT made -- a straight line from one pad to
#: another through whatever is in the way -- and the Arduino Uno carries two.
#: Drawn as copper they would be two traces crossing the board that are not
#: on it.
COPPER_LAYERS = {"1": "F.Cu", "16": "B.Cu"}


def _routing(board: ET.Element, where: str
             ) -> tuple[tuple[Stroke, ...], tuple[Via, ...],
                        tuple[tuple[str, int], ...]]:
    """The routed copper: `<signal>` wires and vias, in board millimetres.

    A signal's wires are already in board space -- EAGLE routes on the board,
    not inside a package -- so unlike a pad there is no placement to apply.

    **A `curve` attribute is not read**, and the Uno has none: EAGLE stores a
    curved wire as its two endpoints plus a bulge in degrees, and taking the
    endpoints alone would draw the chord. Counted rather than silently
    straightened.

    **Still counted after OH-235 read the outline's curves, on purpose**:
    `arc_points` could flatten a track too, but a curved track drawn here
    would move a board whose OUTLINE is straight, and OH-235 holds that only
    boards with a curved outline change. A follow-up can draw them; the
    count names the boards that carry one.
    """
    strokes: list[Stroke] = []
    vias: list[Via] = []
    unread: dict[str, int] = {}
    for signal in board.findall("signals/signal"):
        for wire in signal.findall("wire"):
            layer = COPPER_LAYERS.get(wire.get("layer") or "")
            if layer is None:
                name = f"layer {wire.get('layer')}"
                unread[name] = unread.get(name, 0) + 1
                continue
            if wire.get("curve"):
                unread["curved"] = unread.get("curved", 0) + 1
                continue
            strokes.append(Stroke(
                layer,
                _float(wire, "x1", where), _float(wire, "y1", where),
                _float(wire, "x2", where), _float(wire, "y2", where),
                _float(wire, "width", where),
            ))
        for hole in signal.findall("via"):
            # `diameter` is optional here for the reason it is optional on a
            # pad: the design rules decide it when the file does not, and the
            # drill is always written.
            size = hole.get("diameter")
            across = float(size) if size else _float(hole, "drill", where)
            vias.append(Via(_float(hole, "x", where),
                            _float(hole, "y", where), across))
    return tuple(strokes), tuple(vias), tuple(sorted(unread.items()))


# --- schematics ---------------------------------------------------------------
#
# A board file says where the copper is. A schematic says what is connected to
# what, and that is a different question with a different answer: the header
# pad silkscreened `GPIO5` on the board this was written against is on the
# module's `IO23`, and no amount of reading the layout would reveal it.


@dataclasses.dataclass(frozen=True)
class Part:
    """One component in the schematic, by its reference designator."""

    name: str
    library: str
    deviceset: str
    device: str
    value: str | None


@dataclasses.dataclass(frozen=True)
class PinRef:
    """One end of a net: a named pin on a named part."""

    part: str
    gate: str
    pin: str


@dataclasses.dataclass(frozen=True)
class Net:
    """One net, and everything on it.

    EAGLE splits a net into `<segment>`s, one per drawn run of wire. They are
    the same electrical node, so the segments are flattened here; keeping them
    apart would make a net look like several and break every question worth
    asking of it.
    """

    name: str
    pins: tuple[PinRef, ...]

    def on(self, part: str) -> tuple[PinRef, ...]:
        return tuple(ref for ref in self.pins if ref.part == part)


@dataclasses.dataclass(frozen=True)
class Schematic:
    name: str
    version: str
    parts: tuple[Part, ...]
    nets: tuple[Net, ...]

    def part(self, name: str) -> Part:
        for candidate in self.parts:
            if candidate.name == name:
                return candidate
        raise EagleError(
            f"{self.name}: no part called {name!r}. This schematic has "
            f"{len(self.parts)} parts, among them: "
            f"{', '.join(p.name for p in self.parts[:12])}"
        )

    def pins_of(self, part: str) -> tuple[str, ...]:
        """Every pin of `part` that any net reaches.

        Pins with nothing on them do not appear: a schematic lists a part's
        pins in its library symbol, and this reads the nets. An unconnected
        pin is absent rather than reported as connected to nothing, which is
        the same distinction `absent` and `unsearchable` draw elsewhere.
        """
        return tuple(
            sorted({ref.pin for net in self.nets for ref in net.on(part)})
        )


def read_schematic(path: pathlib.Path) -> Schematic:
    """Read one EAGLE `.sch` into parts and flattened nets.

    Refuses a board file by name: `.sch` and `.brd` are the same XML dialect
    with different payloads, and reading one as the other would report zero
    nets over a file full of them, which reads exactly like a board with
    nothing connected.
    """
    root = _open(path, "schematic")
    schematic = root.find("drawing/schematic")
    if schematic is None:
        holds = "a <board>" if root.find("drawing/board") is not None else "neither"
        raise EagleError(
            f"{path}: an EAGLE file, but it holds no <schematic> ({holds}). "
            f"Connectivity lives in the schematic; the board file has the "
            f"copper and tools/eagle.py's read_board is what reads that."
        )

    parts = tuple(
        Part(
            node.get("name") or "",
            node.get("library") or "",
            node.get("deviceset") or "",
            node.get("device") or "",
            node.get("value"),
        )
        for node in schematic.findall("parts/part")
    )
    if not parts:
        raise EagleError(f"{path}: lists no parts; refusing to report an empty schematic")

    nets = []
    for node in schematic.findall("sheets/sheet/nets/net"):
        name = node.get("name")
        if name is None:
            continue
        refs = tuple(
            PinRef(ref.get("part") or "", ref.get("gate") or "", ref.get("pin") or "")
            for segment in node.findall("segment")
            for ref in segment.findall("pinref")
        )
        nets.append(Net(name, refs))
    if not nets:
        raise EagleError(
            f"{path}: {len(parts)} parts and not one net. A schematic with no "
            f"connectivity is not one; refusing to report it as empty."
        )
    return Schematic(path.stem, root.get("version") or "unknown", parts, tuple(nets))
