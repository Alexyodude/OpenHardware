---
id: OH-281
title: A lead's segments are not kept out of spheres
status: open
priority: P3
created: '2026-12-03'
---

OH-251 made Rope.collide push each SEGMENT of a lead out of every box, so that a solid narrower than a segment can no longer fall between two nodes and a lead can no longer be held across a part. It does that for boxes only. segmentOutOfBoxes skips a collider of kind sphere, so a sphere narrower than a segment can still be threaded between two nodes, with contact() reading clean. segmentThroughSolid in wires.js would report it, through segmentInSphere. Nothing ships a sphere today: board3d.js sends boxes only, so this is latent. The fix is a segment-against-sphere push in collide, beside segmentOutOfBox: find the closest point on the segment to the centre, and push along the line from the centre, turning about a pinned end as segmentOutOfBox does. Test it with a lead over a ball smaller than one segment, asserting segmentThroughSolid is below 1e-9.

It needs webui/static/wires.js and tests/webui/test_wire_probe.py. It claims nothing yet, because no two open tickets may claim one file (rules/ticket-claims.md section 2), and the other ticket filed alongside it from OH-251 needs wires.js too. Claim the files with `tickets.py set --touch` when starting it.
