# OpenHardware — a lead's segments, checked against the solids they cross.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# ## What this file is for
#
# `Rope.contact()` and `worstStretch()` are about NODES, and a solid narrower
# than the gap between two nodes falls between them (OH-165). So
# `segmentThroughSolid` in `webui/static/wires.js` asks the question about the
# segments, and this file holds it to two things: that its answer is exact on
# shapes whose answer is known by hand, and that on a real settled lead -- now
# that `collide` keeps segments out as well as nodes (OH-251) -- nothing it
# asks about is inside anything.
#
# It runs node for the reason `tests/webui/test_wires.py` gives: wires.js
# imports nothing, so its arithmetic can be executed rather than grepped.
#
# ## The fixture
#
# One Arduino Uno female header -- IOL, IOH, AD and POWER are each 2.54 mm
# across and 11.54 mm tall in the Uno's composed model -- at the Uno's own
# scale of 0.5638 scene units per mm, standing on a bench at y = 0, with a
# lead of radius 0.16 pinned 8 units up either side of it. That is the
# fixture whose free and over stretch columns reproduced OH-165's table to the
# digit on the solver before OH-251, and whose 28-span lead then threaded the
# header through its exact centre.

import json
import pathlib
import shutil
import subprocess
import textwrap

import pytest

STATIC = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static"
WIRES = STATIC / "wires.js"

#: Scene units per mm on the Uno, and the header's half-width in them.
SCALE = 0.5638
HALF = 2.54 * SCALE / 2

#: Builds a lead over one header and settles it. A fragment that uses it
#: calls `settle(span, solids)`; ten seconds at 60 Hz is far past settling --
#: 400 frames give the same readings to four places.
FIXTURE = f"""
const SCALE = {SCALE}, HALF = 2.54 * SCALE / 2, TALL = 11.54 * SCALE;
const HEADER = {{ kind: "box", min: [-10, 0, -HALF], max: [10, TALL, HALF] }};
function settle(span, solids) {{
  const rope = new Rope([0, 8, -span / 2], [0, 8, span / 2]);
  rope.floor = 0;
  rope.radius = 0.16;
  rope.colliders = solids;
  for (let frame = 0; frame < 600; frame++) rope.advance(1 / 60);
  return rope;
}}
"""


def run(tmp_path: pathlib.Path, body: str) -> dict:
    """Run a fragment against the real `wires.js`.

    The imports are `file://` URLs for the reason `test_wires.run` gives.
    """
    node = shutil.which("node")
    if node is None:
        pytest.skip("no node on PATH; wires.js is ES module arithmetic "
                    "and needs one to run")
    if not WIRES.is_file():
        pytest.skip(f"no {WIRES}")

    script = tmp_path / "probe.mjs"
    script.write_text(
        f"import {{ Rope, segmentThroughSolid, segmentInBox, segmentInSphere }} "
        f"from {WIRES.as_uri()!r};\n" + FIXTURE + textwrap.dedent(body),
        encoding="utf-8")
    done = subprocess.run([node, str(script)], capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(f"node exited {done.returncode}\n{done.stderr}")
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_a_segment_through_a_box_reports_its_depth_exactly(tmp_path):
    """Shapes whose answer is known by hand, each to the last place.

    The thin-box case is the one sampling misses: a slab 0.01 thick crossed
    between two ends 10 apart has no sample anywhere near it unless there are
    a thousand of them, and its depth is half its thickness.
    """
    result = run(tmp_path, """
        const box = { min: [-1, -2, -3], max: [1, 2, 3] };
        const slab = { min: [-5, -5, -0.005], max: [5, 5, 0.005] };
        console.log(JSON.stringify({
          centre: segmentInBox([-9, 0, 0], [9, 0, 0], box),
          offCentre: segmentInBox([0.5, -9, 0], [0.5, 9, 0], box),
          outside: segmentInBox([-9, 5, 0], [9, 5, 0], box),
          onFace: segmentInBox([-9, 2, 0], [9, 2, 0], box),
          endInside: segmentInBox([0.25, 0, 0], [9, 9, 9], box),
          point: segmentInBox([0.25, 0, 0], [0.25, 0, 0], box),
          slab: segmentInBox([0, 0, -5], [0, 0, 5], slab),
          diagonal: segmentInBox([-9, -9, 0], [9, 9, 0], box),
          lopsided: segmentInBox([-9, 0, 0], [1.5, 0, 0], box),
          across: segmentInBox([1, 5, 5], [5, 1, 5],
                               { min: [0, 0, 0], max: [10, 10, 10] }),
        }));
    """)
    assert result["centre"] == 1, "the nearest faces of the centre are x = +-1"
    assert result["offCentre"] == 0.5, "0.5 from the +X face"
    assert result["outside"] == 0
    assert result["onFace"] == 0, "lying on a face is not inside"
    assert result["endInside"] == 0.75, "the inside end, 0.75 from +X"
    assert result["point"] == 0.75, "a point is its own segment"
    assert abs(result["slab"] - 0.005) < 1e-12
    # Through the centre on the diagonal x = y: the point (0,0,0) is 1 from
    # the X faces, and nowhere along x = y is any deeper.
    assert result["diagonal"] == 1
    # Deepest at x = 0, which is 6/7 of the way along and nowhere near the
    # middle, whose point x = -3.75 is outside: a probe that tried the
    # midpoint for the crossing would report nothing.
    assert abs(result["lopsided"] - 1) < 1e-12
    # Deepest where the -X face and the -Y face cross, at (3, 3, 5): two
    # faces on DIFFERENT axes, so a probe that only tried crossings of a
    # face with its own opposite would report 1 from the ends instead of 3.
    assert abs(result["across"] - 3) < 1e-12


def test_the_segments_at_the_pinned_ends_are_probed_too(tmp_path):
    """A lead whose ends are clear and whose first or last segment is not.

    Built by hand as the duck type the probe reads, so each one has exactly
    one segment through the box and that segment is at an end.
    """
    result = run(tmp_path, """
        const box = { min: [-1, -1, -1], max: [1, 1, 1] };
        const lead = (points) => ({ position: Float64Array.from(points.flat()),
                                    count: points.length, colliders: [box] });
        console.log(JSON.stringify({
          first: segmentThroughSolid(lead([[-9, 0, 0], [9, 0, 0], [9, 9, 0]])),
          last: segmentThroughSolid(lead([[9, 9, 0], [9, 0, 0], [-9, 0, 0]])),
          neither: segmentThroughSolid(lead([[-9, 5, 0], [9, 5, 0], [9, 9, 0]])),
        }));
    """)
    assert result["first"] == 1
    assert result["last"] == 1
    assert result["neither"] == 0


def test_every_collider_is_probed_and_the_worst_one_reported(tmp_path):
    """A sphere is probed as a sphere and not as its bounding box, and the
    answer is the deepest of all the solids rather than the first or last."""
    result = run(tmp_path, """
        const lead = (colliders) => ({
          position: Float64Array.from([-9, 0, 0, 9, 0, 0]), count: 2, colliders });
        const shallow = { min: [-1, -0.5, -9], max: [1, 9, 9] };
        const deep = { min: [3, -2, -2], max: [7, 2, 2] };
        console.log(JSON.stringify({
          order: [segmentThroughSolid(lead([shallow, deep])),
                  segmentThroughSolid(lead([deep, shallow]))],
          ball: segmentThroughSolid(lead([{ kind: "sphere", at: [0, 0.4, 0], r: 1 }])),
          // 1.5 from the centre of a radius-1 ball, and so 0.5 inside the
          // ball's bounding box: a sphere probed as a box would say 0.5.
          missed: segmentThroughSolid(lead([{ kind: "sphere", at: [0, 1.5, 0], r: 1 }])),
        }));
    """)
    assert result["order"] == [2, 2], "the deep box is 2 from its nearest face"
    assert abs(result["ball"] - 0.6) < 1e-12
    assert result["missed"] == 0


def test_a_segment_through_a_sphere_reports_its_depth_exactly(tmp_path):
    result = run(tmp_path, """
        const ball = { kind: "sphere", at: [0, 0, 0], r: 2 };
        console.log(JSON.stringify({
          centre: segmentInSphere([-9, 0, 0], [9, 0, 0], ball),
          grazing: segmentInSphere([-9, 1.5, 0], [9, 1.5, 0], ball),
          tangent: segmentInSphere([-9, 2, 0], [9, 2, 0], ball),
          short: segmentInSphere([5, 0, 0], [9, 0, 0], ball),
          point: segmentInSphere([1, 0, 0], [1, 0, 0], ball),
        }));
    """)
    assert result["centre"] == 2
    assert result["grazing"] == 0.5
    assert result["tangent"] == 0, "touching the surface is not inside"
    assert result["short"] == 0, "the nearest point is the end, 3 off the surface"
    assert result["point"] == 1


def test_a_short_lead_over_a_header_reports_nothing(tmp_path):
    """The 3-span row of OH-165's table: segments of 0.193 units, far under
    the header's 1.432 width, so the nodes catch it and no segment is in it.
    A probe that reported a depth here would be measuring its own error."""
    result = run(tmp_path, """
        const rope = settle(3, [HEADER]);
        console.log(JSON.stringify({
          through: segmentThroughSolid(rope), segment: rope.segment }));
    """)
    assert abs(result["segment"] - 0.193) < 5e-4
    assert result["through"] == 0


def test_the_probe_sees_a_lead_the_node_readings_call_clean(tmp_path):
    """OH-165's table, row by row, at the fixture's own numbers.

    Measured 2026-11-05 with this fixture, on the solver before OH-251:

        span  segment  free %  over %  through  /half
           3   0.193    0.58    0.58   0.0000   0.000
           5   0.321    0.36    0.92   0.0000   0.000
           8   0.514    0.30    1.99   0.0000   0.000
          12   0.771    0.26    1.67   0.0632   0.088
          20   1.286    0.24    1.33   0.2469   0.345
          28   1.800    0.65    1.46   0.7160   1.000

    with `contact()` reading no node inside and none proud in every row: from
    12 on the lead went through the header between two clear nodes, to its
    exact centre at 28. Measured 2026-12-03 once `collide` kept segments out
    (OH-251), worst stretch 0.58 / 1.13 / 1.09 / 1.17 / 1.30 / 1.33 % and
    every row's `through` 0.

    What is asserted is the shape of that, not its digits: every row's node
    readings are clean -- `proud` measured at the lead's own radius, since
    at none it is not measured -- its stretch a couple of per cent at most,
    and no segment of any of them inside the header. The test beside this
    one is the 28 row alone, kept as the statement OH-165 wrote of it.
    """
    result = run(tmp_path, """
        const rows = [];
        for (const span of [3, 5, 8, 12, 20, 28]) {
          const rope = settle(span, [HEADER]);
          const c = rope.contact(rope.radius);
          rows.push({ span, inside: c.inside, proud: c.proud,
                      stretch: rope.worstStretch(),
                      through: segmentThroughSolid(rope) });
        }
        console.log(JSON.stringify(rows));
    """)
    for row in result:
        assert row["inside"] == 0, row
        assert row["proud"] == 0, row
        assert row["stretch"] < 0.025, row
        assert row["through"] < 1e-9, row


def test_a_lead_over_the_narrowest_real_solid_does_not_pass_through_it(tmp_path):
    """OH-165 step 2, the statement of the defect, passing since OH-251.

    It was `xfail(strict=True)` until the fix: the solver kept nodes out of
    solids and nothing kept segments out, so a 28-unit lead threaded an Uno
    header through its centre, 0.7160 in.
    """
    result = run(tmp_path, """
        const rope = settle(28, [HEADER]);
        console.log(JSON.stringify({ through: segmentThroughSolid(rope) }));
    """)
    # Not `== 0`: a segment left lying on a face may be a rounding error
    # inside, and that is not a lead through a header.
    assert result["through"] < 1e-9, (
        f"a segment of the lead is {result['through']:.4f} units inside the "
        f"header")


def test_a_lead_dipping_into_a_part_is_not_torn_across_it(tmp_path):
    """The other half of OH-251: segments SHORTER than the solid.

    A box 3 across and 4.5 tall on the bench, and a lead pinned 2 up either
    side of it -- so laid straight, it runs 2.5 deep through the box, deeper
    than half its width. At a span of 20 its segments are 1.29 long. Before OH-251 the nodes were each pushed out
    of the NEAREST side face, the ones either side of the middle out of
    opposite faces, and the segment between them was left across the box:
    measured 2026-12-03 at span 20, worst stretch 158% over rest and a
    segment 1.43 inside, with `contact()` reading no node inside and none proud. A lead
    cannot pass through a part, so it has to go over it, and does: worst
    stretch 2.42% at span 12 and 1.50% at 20 since, `through` 0 in both.

    The stretch bound is 5% and not the 2.5% the header table holds to,
    because the first version of the fix read 1.96% at span 12 and the one
    that shipped 2.42%, and a bound a quarter of a per cent from the number
    it bounds is a test of the weighting rather than of the tear. The tear
    is 158%; the file's other drapes are held to 5% for the same reason.
    """
    result = run(tmp_path, """
        const box = { kind: "box", min: [-10, 0, -1.5], max: [10, 4.5, 1.5] };
        const rows = [];
        for (const span of [12, 20]) {
          const rope = new Rope([0, 2, -span / 2], [0, 2, span / 2]);
          rope.floor = 0;
          rope.radius = 0.16;
          rope.colliders = [box];
          for (let frame = 0; frame < 600; frame++) rope.advance(1 / 60);
          const c = rope.contact(rope.radius);
          let low = Infinity, top = -Infinity;
          for (let i = 0; i < rope.count; i++) {
            low = Math.min(low, rope.position[i * 3 + 1]);
            top = Math.max(top, rope.position[i * 3 + 1]);
          }
          rows.push({ span, inside: c.inside, proud: c.proud, low, top,
                      stretch: rope.worstStretch(),
                      through: segmentThroughSolid(rope) });
        }
        console.log(JSON.stringify(rows));
    """)
    for row in result:
        assert row["stretch"] < 0.05, row
        assert row["through"] < 1e-9, row
        assert row["inside"] == 0 and row["proud"] == 0, row
        # The bench is a solid too: a push down and out of the box's bottom
        # took the 12-span lead UNDER it, 0.48 through the bench, until a
        # downward push that would sink a node was ruled out.
        assert row["low"] >= 0.16 - 1e-9, ("a node is under the bench", row)
        assert row["top"] > 4.5, ("the lead should go over the box", row)


def test_a_segment_push_never_moves_a_pinned_end(tmp_path):
    """`collide` moves no pinned end, and a segment at an end is no exception.

    Three nodes, the first segment through a slab 0.2 thick across z = -2.5
    and neither node in it. The only way out that leaves the pinned end where
    it is turns the segment about that end, so the free node has to move by
    more than the slab is tall -- 1 / 0.48 of it, the slab's near face being
    0.48 of the way along -- and the pinned end must not move at all.
    """
    result = run(tmp_path, """
        const rope = new Rope([0, 0, -5], [0, 0, 5], 3);
        rope.position.set([0, 0, -5, 0, 0, 0, 0, 0, 5]);
        rope.colliders = [{ kind: "box", min: [-1, -1, -2.6], max: [1, 1, -2.4] }];
        const before = Array.from(rope.position);
        rope.collide();
        console.log(JSON.stringify({ before, after: Array.from(rope.position),
                                     through: segmentThroughSolid(rope) }));
    """)
    before, after = result["before"], result["after"]
    assert after[0:3] == before[0:3], "the head moved"
    assert after[6:9] == before[6:9], "the tail moved"
    assert after[3:6] != before[3:6], "nothing pushed the free node"
    assert result["through"] < 1e-9, result


def test_a_lead_over_a_ball_smaller_than_a_segment_does_not_pass_through_it(tmp_path):
    """OH-281: OH-251 kept a lead's segments out of boxes and not spheres.

    A ball of radius 0.5 held 2 up, on the line of a lead pinned 8 up either
    side of it -- 1 across, under the 1.29 and 1.80 a segment is at spans 20
    and 28. Nothing ships a sphere today,
    since `board3d.js` sends boxes only, so this was latent. Measured
    2026-12-14 on the solver before the fix, with `contact()` reading no node
    inside and none proud in either row:

        span  segment  through  top of the lead over the ball
          20   1.286    0.3805   2.437
          28   1.800    0.0000   0.160

    At 20 a segment was left 0.38 through the ball between two clear nodes;
    at 28 the lead fell straight through it and lay on the bench, which the
    probe cannot see once it is through -- so `top`, the highest free node
    within 2 of the ball, is asserted beside it: a lead that rests over the
    ball holds a node at least a ball's radius above its centre.

    `besideThePad` is the same ball 0.7 along from a head pinned 1 up, level
    with its centre, so the head's segment starts through it and the only
    way out the push has is to turn that segment about the head -- down, at
    first, under the bench. It is there for the bench rule in
    `segmentOutOfSphere`: without it the lead settles 23% over rest
    (measured 2026-12-14), with it 1.9%, and `through` is 0 either way.

    `centred` and `upright` are a segment through a ball's exact centre,
    which has no line from the centre to leave by: one `collideSegments` on a
    three-node rope pinned either side, the first segment level and then
    standing straight up. The level one leaves upward and the upright one
    along x, and neither is left through the ball or turned into NaN.
    """
    result = run(tmp_path, """
        const BALL = { kind: "sphere", at: [0, 2, 0], r: 0.5 };
        const rows = [];
        for (const span of [20, 28]) {
          const rope = settle(span, [BALL]);
          const c = rope.contact(rope.radius);
          let top = -Infinity;
          for (let i = 1; i < rope.count - 1; i++) {
            if (Math.abs(rope.position[i * 3 + 2]) > 2) continue;
            top = Math.max(top, rope.position[i * 3 + 1]);
          }
          rows.push({ span, segment: rope.segment, inside: c.inside,
                      stretch: rope.worstStretch(), top,
                      ball: BALL.r, reach: BALL.r + rope.radius,
                      centre: BALL.at[1],
                      through: segmentThroughSolid(rope) });
        }
        const pad = new Rope([0, 1, -10], [0, 1, 10]);
        pad.floor = 0;
        pad.radius = 0.16;
        pad.colliders = [{ kind: "sphere", at: [0, 1, -9.3], r: 0.5 }];
        for (let frame = 0; frame < 600; frame++) pad.advance(1 / 60);
        function centred(head, tail, at) {
          const rope = new Rope(head, tail, 3);
          rope.floor = -10;
          rope.radius = 0.16;
          rope.colliders = [{ kind: "sphere", at, r: 0.3 }];
          rope.collideSegments();
          return { middle: rope.point(1), through: segmentThroughSolid(rope) };
        }
        console.log(JSON.stringify({ rows, besideThePad: {
          stretch: pad.worstStretch(), through: segmentThroughSolid(pad),
          inside: pad.contact(pad.radius).inside },
          centred: centred([0, 2, -5], [0, 2, 5], [0, 2, -2.5]),
          upright: centred([0, 0, 0], [0, 10, 0], [0, 2.5, 0]) }));
    """)
    # The head is pinned, so the segment turns about it: the middle node
    # moves twice what the centre needs, 2 * (0.3 + 0.16).
    assert result["centred"]["middle"][0::2] == [0, 0], result["centred"]
    assert abs(result["centred"]["middle"][1] - 2.92) < 1e-12, result["centred"]
    assert result["centred"]["through"] < 1e-9, result["centred"]
    assert abs(result["upright"]["middle"][0] - 0.92) < 1e-12, result["upright"]
    assert result["upright"]["middle"][1:] == [5, 0], result["upright"]
    assert result["upright"]["through"] < 1e-9, result["upright"]
    beside = result["besideThePad"]
    assert beside["through"] < 1e-9, beside
    assert beside["inside"] == 0, beside
    assert beside["stretch"] < 0.05, beside
    for row in result["rows"]:
        # The fixture is the ticket's only if the ball is under a segment.
        assert 2 * row["ball"] < row["segment"], row
        assert row["through"] < 1e-9, row
        assert row["inside"] == 0, row
        assert row["top"] >= row["centre"] + row["reach"] - 1e-6, (
            "the lead is not resting over the ball", row)
        assert row["stretch"] < 0.05, row
