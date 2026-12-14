---
id: OH-281
title: A lead's segments are not kept out of spheres
status: done
priority: P3
created: '2026-12-03'
touches:
- webui/static/wires.js
- tests/webui/test_wire_probe.py
- tests/webui/test_wires.py
---

OH-251 made Rope.collide push each SEGMENT of a lead out of every box, so that a solid narrower than a segment can no longer fall between two nodes and a lead can no longer be held across a part. It does that for boxes only. segmentOutOfBoxes skips a collider of kind sphere, so a sphere narrower than a segment can still be threaded between two nodes, with contact() reading clean. segmentThroughSolid in wires.js would report it, through segmentInSphere. Nothing ships a sphere today: board3d.js sends boxes only, so this is latent. The fix is a segment-against-sphere push in collide, beside segmentOutOfBox: find the closest point on the segment to the centre, and push along the line from the centre, turning about a pinned end as segmentOutOfBox does. Test it with a lead over a ball smaller than one segment, asserting segmentThroughSolid is below 1e-9.

It needs webui/static/wires.js and tests/webui/test_wire_probe.py. It claims nothing yet, because no two open tickets may claim one file (rules/ticket-claims.md section 2), and the other ticket filed alongside it from OH-251 needs wires.js too. Claim the files with `tickets.py set --touch` when starting it.

**Note 2026-12-14:** Done. Rope.segmentOutOfSphere in webui/static/wires.js pushes a segment's nearest point to the centre out along the line from the centre, the two nodes sharing the move by leastPush as segmentOutOfBox does (a pinned end turns the segment about it); collideSegments calls it through segmentOutOfSolids, renamed from segmentOutOfBoxes. A segment through the exact centre leaves upward, less its own direction, or along x when upright; down is refused where it would put a free end under the bench. New test test_a_lead_over_a_ball_smaller_than_a_segment_does_not_pass_through_it in tests/webui/test_wire_probe.py: red on the old code (span 20 through 0.3805; span 28 fell through the ball to the bench; a lead pinned beside the ball 0.2899), green after (through 0, lead resting over the ball, stretch under 1%). Mutations run and restored: no bench guard (23% over rest beside the pad), unguarded centre branch (NaN), segment push at solid.r (fails here and in the thickness test). tests/webui/test_wires.py claimed too: the thickness test now measures the sphere at the lead's segments (3.000 / 3.160 again; nodes are polygon corners at 3.045 / 3.208) with the bare proud asserted as 0 < proud <= radius (0.115), and the sphere-centre test drives collideNodes since the segment pass moved its node first. tests/webui 1023 passed; checkall all 12 checks pass.
