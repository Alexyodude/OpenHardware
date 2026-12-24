---
id: OH-459
title: Two labels of one Uno pad, A4 and SDA, are solved as two nets, and the page's
  post is refused
status: in-progress
priority: P2
owner: worker/oh-459
created: '2026-12-24'
---

Found in OH-444, by its architect review. On an Uno, A4 and SDA are two labels of one pad (PC4), and so are A5 and SCL (PC5), but webui/static/circuit.js makes a net per label. Measured on OH-444's change: `analyse` given 220 ohm from 5V to A4 and another 220 ohm from SDA to GND answers `ok: true` with `{"A4":"high","SDA":"low"}`. On the board that is one divider at 2.5 V. `BoardSession.drive` in webui/api.py then refuses the whole post, because one pad is driven two ways, so every other button on the bench stops reaching the sketch as well. It only shows once OH-444 has landed, since until then the Uno has no page bench. Needs: circuit.js joins labels that name one pad before it solves, from what the server sends about pads and not from a table of names, and a wire to either label is a wire to both. Done when a test in tests/webui/test_circuit.py gives that circuit and gets one level, or the same between-levels refusal, for both labels, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims, so this waits for OH-161 and for OH-444.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. webui/static/circuit.js and tests/webui/test_circuit.py are claimed by OH-161 (in-progress). It also waits for OH-444 (blocked, none of it on origin/master), without which the Uno has no page bench.

## Milestones

- [ ] On OH-444's change, `analyse` given 220 ohm from 5V to A4 and 220 ohm from SDA to GND gives A4 and SDA one answer, in a test in tests/webui/test_circuit.py that fails on the code before
- [ ] Which labels are one pad comes from the server: a test reads it off what webui/api.py sends for the Uno, and circuit.js holds no table of names
- [ ] Through webui/api.py, the page's post for that circuit is accepted and another input on the same bench still reaches the sketch
- [ ] Every suite and every other row of `python tools/checkall.py` passes with the change, or fails only where the base does
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-444's and its tests pass from it
