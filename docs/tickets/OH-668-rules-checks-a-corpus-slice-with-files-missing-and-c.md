---
id: OH-668
title: 'rules checks a corpus slice with files missing and can pass: the fetch tries
  each file once, hides why it failed, and only fails when it got none'
status: done
priority: P2
owner: worker/oh-668
created: '2026-12-25'
touches:
- tools/get_8088_tests.sh
- tests/rules/test_get_8088_tests.py
---

From MOI-2730. The rules run on master at ed6db7a (51620488075, 2026-12-24) failed one test, `test_timing.py`'s check that at least a tenth of the slice's cases are tight: 35,574 of 360,000 were. The commit only files a ticket. Nothing in the timing model was wrong.

## Milestones

- [x] A corpus file refused once is asked for again, and arrives (`tests/rules/test_get_8088_tests.py`, red on the old script).
- [x] A file that never arrives, a 404 included, fails the fetch, is named with curl's own reason, and the files that did arrive are kept (same file, red on the old script).
- [x] A group opcode asks for the file of each reg field, so the list in `rules.yml` as it stands fetches whole: 50 files, exit 0, against the real corpus.
- [x] `test_timing.py` and `test_conformance.py` pass on those 50 files.
- [x] A rules run on GitHub with the new script fetches all 50 files and passes its fetch step.

THE CAUSE. The step "Fetch a corpus slice" lost four of its 43 files and passed. Its log says "no corpus file for opcode" for D0.4, 83, B8 and D6. Three of those exist in the corpus. The local corpus without D0.4, B8 and D6 gives exactly CI's numbers, 35,574 of 360,000; with them the slice is above the tenth. `tools/get_8088_tests.sh --opcodes` asks for each file once, hides curl's reason (`-s`), and fails only when it fetched nothing at all.

- Why the three downloads failed is not known, because the reason was hidden. In run 51747774837 failures came 40 ms apart, which looks like the server refusing rather than a slow network. That is a guess.
- `83` never arrives. 83 is a group opcode, whose files are 83.0 to 83.7, so every run has asked for a file the corpus does not have.

IT ALSO PASSES GREEN. Of 13 green rules runs of 2026-12-25, 8 logs could be read: 7 lacked only 83, and run 51747774837 lacked ten more (21 29 74 D4 A4 F6.4 C7 E2 C4 C0) and still passed. The conformance tests loop over whatever files they find, so those opcodes were simply not checked.

THE CHANGE needs no workflow edit. This ticket first carried a patch that also made `rules.yml` ask for 83.5 in place of 83, for a login with the `workflow` scope. An Opus critic found the simpler way:
- `tools/get_8088_tests.sh --opcodes` takes a group opcode for its files: 83 is 83.0 to 83.7. The groups are 80 to 83, D0 to D3, F6, F7, FE (.0 and .1 only) and FF, read from the corpus's own file list.
- It asks up to six times, shows curl's own reason, keeps what arrived, and exits 1 naming every file it did not get.
- It starts no new try on a file after two minutes, so a long `Retry-After` fails the file at once. curl otherwise waits as long as it is told, and `rules.yml` sets no time limit on the job.
- `tests/rules/test_get_8088_tests.py` is new. It runs the real script and a real curl against a local server.

CHECKED:
- The new tests: 6 pass. On the old script 5 fail. Taking out `--retry-all-errors`, `--retry-max-time`, curl's `-S` or the 83 expansion each fails at least one.
- The command in `rules.yml`, run as it stands against the real corpus: 50 files, exit 0.
- `tests/i8086/test_timing.py` and `test_conformance.py` on those 50 files: 42 pass and 2 skip, for 0C and 9F. Those two skip in CI today as well.
- The tight ratio on those files is 12.06% (the critic's count: 56,691 of 470,000).

THE COST: seven more files, about 23 MB, and about ten more seconds of tests. A file that never arrives costs about 31 seconds of waiting between tries.

TURNED DOWN: lowering or skipping the ratio test, and rerunning the job. The failure was right: the slice was not the one asked for.

LEFT ALONE: `corpus_file` in tests/i8086/test_timing.py says `--opcodes 83` in its skip message where the file is 83.5. OH-8 claims that file. The command now works, and fetches the seven beside it.

AFTER THIS: OH-669 makes a test that skips in CI for want of something CI has fail. It edits the same slice in `rules.yml`, which this ticket no longer claims.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** The first landing (4a84261d) turned master red. In rules run 51820284015 the fetch step got all 50 files, then `test_a_server_asking_for_a_long_wait_does_not_hold_the_run` failed. The runner's Ubuntu 26.04 has curl 8.18.0. When a server asks for a wait longer than `--retry-max-time`, that curl prints the 429, writes no file and exits 0, where 8.5.0 exits 22. The script believed the exit code and counted the file as fetched. It now also looks for the file. Reproduced in an `ubuntu:26.04` container.

**Note 2026-12-26:** Fixed in ffeee3b9. Rules run 51822095115 on that commit is green: 50 files fetched, 3,808 tests passed. OH-670 is filed for a file that an interrupted run leaves half downloaded, which this change does not touch.

**Note 2026-12-26:** Landing came back at claim check: the commit closing this ticket and the one filing OH-670 were checked together as OH-668, and OH-670 claims its own file. Each now lands under its own id.
