---
id: OH-552
title: The M4 vector fixture no longer comes out of its own tool, since the decoder
  learned the DSP names
status: in-progress
priority: P2
owner: worker/oh-552
created: '2026-12-25'
touches:
- tools/m4_oracle.py
- tests/cortexm0/m4/vectors.json.gz
- tests/cortexm0/test_thumb2_exec.py
---

Found 2026-12-25 under OH-286. `python -m tools.m4_oracle --only vectors` no longer gives the committed tests/cortexm0/m4/vectors.json.gz: the committed file has 5293 cases, a run on master gives 9064. This is not zlib: the decompressed JSON differs from case 87 on. The tool at 000f869c (before OH-285) gives the committed JSON exactly, and at a3f0b2bd (OH-285) it gives today's 9064. OH-285 taught core/cortexm0/disasm.py 63 more mnemonics (the DSP extension, plus clz, rbit and sel), and `generate` draws from what the decoder names. So SEED's comment, 'Fixed, so the committed fixture is reproducible from the tool', is false for this fixture, and so is UNVECTORED's 'The decoder names only these four of the DSP extension'.

It is not enough to commit the new file: with it, test_every_vector_matches_both_oracles fails. The core answers 'no implementation for the encoding' to DSP cases that name SP as an operand, such as `smlabb r4, r9, sp, sp` [19fb0dd4] and `uqadd8 r7, sp, r6` [8dfa56f7]. The ARM leaves SP there UNPREDICTABLE as far as I know (not checked against the manual), so the draw is probably what is wrong. fp_vectors, traces and groups do reproduce.

Done when a run of `--only vectors` prints `unchanged` on a clean checkout, the vector test passes, and both comments are true. Either keep the newly named DSP mnemonics out of `generate` (the `dsp` group already draws them), or draw them without SP and commit the regenerated file.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] `python -m tools.m4_oracle --only vectors` prints `unchanged` against the committed vectors.json.gz.
- [x] A test that needs neither oracle fails when the decoder names a mnemonic that `generate` could draw and the committed fixture was not made with.
- [x] Every committed vector passes on the core (test_every_vector_matches_both_oracles).
- [x] The comments on SEED and UNVECTORED say what a run and a test show to be true.
- [x] tests/cortexm0 passes with the change, and each new test fails without the part of the fix it holds.

**Note 2026-12-25:** The fix keeps the names out of generate, and the fixture is unchanged. UNVECTORED now takes every name in DSP_FORMS, the table the dsp group draws by, in place of a hand list of four. That alone still printed wrote (5413 cases): the decoder also learnt ldr.w pc, [pc, #n], which shifts the stream from case 2184, so _named now leaves every wide PC literal to the literal group. With both, --only vectors prints unchanged (5293 cases). test_the_generator_still_draws_the_committed_vectors replays the draws against the fixture with no oracle installed, in about 9 s; the test beside it holds the DSP and literal forms this seed does not reach. Each fails with either half of the fix taken out. The groups header said the decoder names none of their forms, false since OH-285, and is corrected. simplify and shots were not run: neither tool is on this host.

**Note 2026-12-25:** An independent review found two comments still false and a gap: the replay could not see draws after the last committed case. The comments are corrected (the reasons for the hints too: narrow sev runs in both oracles), and the test now pins a digest of every draw; with ATTEMPTS doubled it fails, where before it passed. The digest is the same on Python 3.11, 3.12 and 3.14. The test does not see a change in writes() or in the sandbox. Found on the way and filed: OH-566 (the decoder prints .word for sadd16 and five siblings) and OH-567 (no test holds RBIT, or CLZ of zero).
