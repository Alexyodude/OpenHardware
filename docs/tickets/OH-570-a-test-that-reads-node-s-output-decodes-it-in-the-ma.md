---
id: OH-570
title: A test that reads node's output decodes it in the machine's encoding, so it
  fails where that is not UTF-8
status: in-progress
priority: P2
owner: worker/oh-570
created: '2026-12-25'
---

Measured 2026-12-25 while checking OH-551. Under LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0, pytest tests/webui/test_board3d.py tests/webui/test_circuit.py tests/webui/test_bench_drive.py gives 20 failed, 221 passed, 8 skipped, each failure a UnicodeDecodeError from the ascii codec (8 in test_circuit.py, 12 in test_bench_drive.py). Under en_US.UTF-8 the same files give 241 passed, 8 skipped. The cause is subprocess.run(..., text=True) with no encoding, at test_circuit.py and test_bench_drive.py where node is run. Linux CI runs under UTF-8 and is not affected; Windows was not tried. Fix: pass encoding='utf-8' there, as test_every_number_a_part_publishes_crosses_into_the_renderer now does. Many other test files also pass text=True without an encoding. Of those, only test_board3d.py was run this way, and none of its tests failed; which of the rest fail is unknown.

This ticket claims neither file yet: the claim check refuses a second claim, and on 2026-12-25 OH-536 held tests/webui/test_circuit.py and OH-161 held tests/webui/test_bench_drive.py. Take it once both are done, and claim the two files then.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. Both files still have holders, read with tickets owner today: tests/webui/test_circuit.py is OH-536's (in progress) and tests/webui/test_bench_drive.py is OH-161's (in progress). In those two files the only places that run node are still test_circuit.py:222 and test_bench_drive.py:218, each with text=True and no encoding.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] Every test file that runs node has been run under LC_ALL=C PYTHONCOERCECLOCALE=0 PYTHONUTF8=0, and the ones that fail there and pass under UTF-8 are named here
- [ ] tests/webui/test_circuit.py passes under the C locale with the fix, and fails there without it
- [ ] tests/webui/test_bench_drive.py passes under the C locale with the fix, and fails there without it
- [ ] The fix is on origin/master, or is in this ticket as a patch that applies to it, with the ticket it waits for named
