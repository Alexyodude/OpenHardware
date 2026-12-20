---
id: OH-287
title: m4_oracle.REFUSED says a test reads it, and none does
status: open
priority: P2
created: '2026-12-03'
---

Found 2026-12-03 under OH-272 (it needs tools/m4_oracle.py and tests/cortexm0/test_thumb2_exec.py, which OH-272 holds until it lands, so neither is in touches; claim them when taking this). The comment above m4_oracle.REFUSED says 'The test reads this table too: an encoding here must come back Unimplemented, so not covered by vectors and refused are one list and cannot drift apart.' No test reads REFUSED: git grep REFUSED -- tests finds only test_compose_board_3d's unrelated FILL_REFUSED. The table is keyed by mnemonic with no encoding, so no test could read it as it stands; the refusals are held instead by the hand-written list in test_thumb2_exec.py's test_what_the_interpreter_refuses_it_refuses_untouched, which can drift from REFUSED. Done when a test reads REFUSED (giving each entry an encoding) and asserts each comes back Unimplemented untouched, or the comment stops claiming one does.

**Note 2026-12-20:** Skipped in a batch run: needs tools/m4_oracle.py, which OH-297 (open) claims; a second claim on it fails check_ticket_claims. Take it once OH-297 lands.
