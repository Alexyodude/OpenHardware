---
id: OH-672
title: A test names any server the rules job downloads from that it does not already
  need
status: done
priority: P2
owner: worker/oh-672
created: '2026-12-26'
touches:
- tests/rules/test_rules_downloads.py
---

From MOI-2875, the class behind OH-671: a check that runs on every push depends on a server the job does not otherwise need, and that server refusing requests turns a good commit red.

WHY IT GOT THROUGH. No check on c4379ee could have stopped it. OH-668's review could have. It saw refusals 40 ms apart, wrote down "looks like the server refusing" as a guess, and answered with more tries at the same server. Its tests prove that the script fails when a server goes on refusing. The ticket does not record anyone asking how often that would happen, or whether the job has to ask that server at all, and nothing asks that of the next download either.

THE CHANGE. One test, tests/rules/test_rules_downloads.py. The rules job may use git from github.com, which its checkout needs anyway, and pip. The test reads the `run:` steps of rules.yml and the scripts under tools/ they name, and fails, naming file and line, on any other way of downloading: curl, wget, `urlopen`, `urlretrieve`, or `requests`. Comments are not read. Its message says what to do: get it with git, or keep a copy. It is not the rule OH-669 turned down: that one was about how curl is written. This one is about which servers the job depends on.

It lands after OH-671. On master today the only hit is the curl in tools/get_8088_tests.sh, which is the proof that the test works. With OH-671 in, there is none.

NOT COVERED. A `git clone` from an address outside github.com: the scripts keep their addresses in a variable (get_8088_tests.sh) or a table (import_pindefs.py), beside addresses they only print. All of them are on github.com today. A module a script imports, and the tests' own requests, which go to local servers. The Pages build has the same weakness with its pinned downloads; that is the sibling ticket OH-409, which waits on the owner's push. x86-board-probe.yml clones from github.com and installs with apt, and nogui-probe.yml is started by hand only; neither is read. If github.com itself refuses, the checkout fails first and this changes nothing.

**Note 2026-12-26:** OH-671 has landed (bc42b12e), so this can start. The proof that the test works is now the script before it: git show 79297cab:tools/get_8088_tests.sh.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] A sample job whose `run:` steps and named scripts download with curl, wget, `urlopen`, `urlretrieve` or `requests` is reported, each one with its file and line (`tests/rules/test_rules_downloads.py`).
- [x] The same words in a comment, a docstring or a step's name are not reported, nor are git and pip (same file).
- [x] The rules job as it is on master has no such download (same file), and with `git show 79297cab:tools/get_8088_tests.sh` in place of today's script the test fails and names the curl line.
- [x] The message says to get it with git or keep a copy.
- [x] The rules run on GitHub for the landed commit ran the test and it passed.

**Note 2026-12-26:** The test is written. It passes on master in 0.3 s; with 79297cab's get_8088_tests.sh in place it fails and names line 68, the curl. Each of these broken versions of the reader fails the sample test: docstrings read, comments read, a step's name read, blank lines taken for code, any one of the five words dropped, the line inside a long string counted wrong. In a Python script it reads names and strings, not docstrings or comments, so curl in a list given to subprocess is found and an error message that says 'requests' is not. It reads the 13 scripts under tools/ that the steps name.

**Note 2026-12-26:** Review found that a package named requests on a pip install line was reported; pip is allowed, so what pip installs is not read, and the sample has such a line. Left as it is: a message that says curl or wget is reported, and a script that a step names in some way other than tools/NAME.py or tools/NAME.sh is not read.

**Note 2026-12-26:** Landed as 3ee4c6bf; rules run 51924543482 succeeded. Its quiet log does not name the file: it ran `pytest -q -rs`, whose testpaths include tests/rules, and reported 3857 passed, 759 skipped, 10 xfailed, 1 subtests passed, with no skip line for this file.
