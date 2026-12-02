---
id: OH-298
title: Fetched XIAO meshes centre on the pads both sides name, and a refused placement
  is said on the page (OH-218's items 2 and 4)
status: open
priority: P2
created: '2026-12-03'
---

Split from OH-218, which could not do these because OH-161 holds webui/static/board3d.js and emulator.js.

1. Fetched SMD meshes are still centred on every pad, underside ones included, so their castellation metal sits about 0.3 mm off its pads (ESP32-S3 +0.315 mm, nRF52840 -0.306 mm). Centring on topside pads alone would fix the SAMD21, RP2040 and S3 SMDs but push the nRF52840 further off, because its NFC1/NFC2 pads' side is not stated (Seeed publishes no board file for that chip). State `header_pads` for fetched meshes in tools/import_3d_model.py, or the nRF52840's NFC pads' side, and centre on pads both sides name. Since OH-218 the XIAO-nRF54LM20A-DIP board file has its castellations 1-14 and 23-31 (it had only its underside test points), so its fetched mesh now centres on all 37 pads; look at it on the page.
2. A refusal in `placeModel` (no turn lands the pads; names disagree; no PCB thickness) is thrown inside `loadModel`, which is not awaited, so it reaches only the browser console: the slab stays and nothing on the page says why. Show it.
3. LOW, from OH-216's confirm review: `>=` for `>` in the names-disagree check (`crossed.length > chosen.named`) would refuse a model whose names share nothing with its board, which the docstring says the outline places; and board3d.js's "One such pad is not that" reads as if a single crossed pad were always tolerated.

Done when every fetched mesh is centred on pads both sides name (or says which it cannot be and why), a placement refusal is shown on the page, and both lows are fixed or each says why not.

**Claims nothing yet.** Its fix needs `webui/static/board3d.js` (held by OH-161), `webui/static/emulator.js`, `tools/import_3d_model.py` (held by OH-260); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds them with `tickets set --touch` once their holders are done.
