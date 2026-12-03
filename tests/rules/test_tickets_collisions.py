# OpenHardware - the claim check's collision search stays fast as the board grows.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`collisions()` must not grow with the square of the board (OH-335).

It used to match every file against both tickets of every pair of open
tickets, rebuilding each glob's regex on every call. At 306 tickets the claim
check took minutes, and a lander that has to run it before a push times out
on it. So these tests count the work rather than only time it: a bound on
work fails at once on the old shape, where a bound on time would wait it out.
"""

import dataclasses
import pathlib
import random
import time

from tools import tickets as T

TICKETS = 300
DIRS = 20
FILES_PER_DIR = 20


def _ticket(number, touches):
    return T.Ticket(
        id=f"OH-{number}",
        title=f"ticket {number}",
        status="open",
        priority="P2",
        owner="",
        created="2026-12-03",
        path=pathlib.Path(f"OH-{number}.md"),
        touches=tuple(touches),
    )


def _tree(root):
    for d in range(DIRS):
        folder = root / "src" / f"d{d}"
        folder.mkdir(parents=True)
        for f in range(FILES_PER_DIR):
            (folder / f"f{f}.py").write_text("#\n", encoding="utf-8")


def _board(seed):
    """Tickets with a realistic mix of claims, a few of them overlapping."""
    rng = random.Random(seed)
    board = []
    for n in range(1, TICKETS + 1):
        d = rng.randrange(DIRS)
        touches = [f"src/d{d}/f{rng.randrange(FILES_PER_DIR)}.py", f"tests/unwritten_{n}.py"]
        if rng.random() < 0.05:
            touches.append(f"src/d{rng.randrange(DIRS)}/*.py")
        if rng.random() < 0.02:
            touches.append("**/f3.py")
        board.append(_ticket(n, touches))
    return board


def _brute_force(tickets, files):
    """The old algorithm, kept as the oracle for what a verdict is."""
    openers = [t for t in tickets if t.is_open]
    out = []
    for i, a in enumerate(openers):
        for b in openers[i + 1 :]:
            for path in files:
                if any(T.matches_claim(p, path) for p in a.touches) and any(
                    T.matches_claim(p, path) for p in b.touches
                ):
                    out.append((a.id, b.id, path))
                    break
    return out


def test_a_pattern_is_translated_once(monkeypatch):
    """`re.compile` caches too, so comparing the results would pass either way.

    What costs is the translation, a Python loop over the pattern, so count it.
    """
    built = []
    real = T.re.compile

    def counting(*args, **kwargs):
        built.append(args[0])
        return real(*args, **kwargs)

    monkeypatch.setattr(T.re, "compile", counting)
    for _ in range(3):
        T.glob_to_regex("src/oh335_translated_once/**")
    assert len(built) == 1, f"translated {len(built)} times"


def test_each_ticket_matches_each_file_once_on_a_board_of_hundreds(tmp_path, monkeypatch):
    """Work is bounded by tickets x claims x files, not by pairs of tickets."""
    _tree(tmp_path)
    monkeypatch.setattr(T, "REPO", tmp_path)
    board = _board(seed=335)
    files = DIRS * FILES_PER_DIR
    claims = sum(len(t.touches) for t in board)
    budget = {"lookups": claims, "matches": claims * files}
    spent = {"lookups": 0, "matches": 0}

    def charge(kind):
        spent[kind] += 1
        assert spent[kind] <= budget[kind], (
            f"collisions() exceeded {budget[kind]} {kind}: it is matching per pair again"
        )

    class Counted:
        def __init__(self, regex):
            self.regex = regex

        def match(self, path):
            charge("matches")
            return self.regex.match(path)

    real = T.glob_to_regex

    def counted(pattern):
        charge("lookups")
        return Counted(real(pattern))

    monkeypatch.setattr(T, "glob_to_regex", counted)
    start = time.perf_counter()
    found = T.collisions(board)
    elapsed = time.perf_counter() - start

    assert found, "the synthetic board is built to contain collisions"
    assert elapsed < 10, f"collisions() took {elapsed:.1f}s on {TICKETS} tickets"


def test_verdicts_match_the_pairwise_search(tmp_path, monkeypatch):
    """Same pairs, same order, same path named for each: the first in walk order."""
    _tree(tmp_path)
    monkeypatch.setattr(T, "REPO", tmp_path)
    files = [T.normalise(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file()]
    for seed in range(3):
        board = _board(seed)[:40]
        board[7] = dataclasses.replace(board[7], status="done", touches=("src/**",))
        found = [(a.id, b.id, path) for a, b, path in T.collisions(board)]
        assert found, f"seed {seed}: the board should contain collisions"
        assert found == _brute_force(board, files), f"seed {seed}"
