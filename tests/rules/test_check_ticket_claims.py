# OpenHardware - what check_ticket_claims diffs a branch against.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Tests for the base `tools/check_ticket_claims.py` diffs against (OH-300).

A linked worktree never fast-forwards its local `master`. Once origin moves,
`merge-base master HEAD` falls back to wherever that branch was left, and every
file another ticket changed on origin since then reads as changed by the ticket
this session holds. Under OH-248 that was 95 commits, and the row failed naming
nine tickets' files that the held ticket had never opened.

Each test builds a throwaway repository rather than reading this one's refs,
because what a clone's `origin/master` points at is the thing that varies.
"""

from __future__ import annotations

import subprocess

import pytest

from tools import check_ticket_claims as C
from tools import tickets as T

TICKET = """---
id: {id}
title: {title}
status: open
priority: P3
touches:
  - {touch}
---

body
"""


def _git(repo, *args):
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _commit(repo, path, text, message):
    (repo / path).write_text(text, encoding="utf-8")
    _git(repo, "add", path)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """Two open tickets, each owning one file, with OH-1 named as held."""
    tickets = tmp_path / "docs" / "tickets"
    tickets.mkdir(parents=True)
    for ident, title, touch in (("OH-1", "Mine", "mine.txt"), ("OH-2", "Theirs", "theirs.txt")):
        (tickets / f"{ident}-{title.lower()}.md").write_text(
            TICKET.format(id=ident, title=title, touch=touch), encoding="utf-8"
        )
    _git(tmp_path, "init", "-q", "-b", "master")
    (tmp_path / "mine.txt").write_text("0\n", encoding="utf-8")
    (tmp_path / "theirs.txt").write_text("0\n", encoding="utf-8")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-q", "-m", "start")
    monkeypatch.setattr(T, "REPO", tmp_path)
    monkeypatch.setattr(T, "TICKET_DIR", tickets)
    monkeypatch.setenv("OH_TICKET", "OH-1")
    return tmp_path


def test_a_stale_local_master_does_not_blame_the_held_ticket_for_origins_work(repo, capsys):
    """OH-2's commit landed on origin after the local `master` was last moved.

    The branch is cut from origin and changes only OH-1's file, so the diff it
    owns is that one file. Diffed against the stale local `master`, OH-2's
    `theirs.txt` comes along with it and the row fails naming OH-2.
    """
    _git(repo, "checkout", "-q", "-b", "upstream")
    origin = _commit(repo, "theirs.txt", "1\n", "OH-2's work, on origin")
    _git(repo, "update-ref", "refs/remotes/origin/master", origin)
    _git(repo, "checkout", "-q", "-b", "work")
    _commit(repo, "mine.txt", "1\n", "OH-1's work")
    assert _git(repo, "rev-parse", "master") != origin, "the fixture's master must be stale"

    assert C.main([]) == 0, capsys.readouterr().err
    assert "claimed by OH-2" not in capsys.readouterr().err


def test_without_an_origin_the_default_is_still_master(repo, capsys):
    """A clone with no remote keeps the old base, and the diff is still checked.

    A base that does not resolve makes `changed_files` return nothing, which
    passes -- so this asserts a violation is *found*, not merely that the row
    passes, or a missing fallback would read as green.
    """
    _git(repo, "checkout", "-q", "-b", "work")
    _commit(repo, "theirs.txt", "1\n", "OH-2's file, edited while holding OH-1")

    assert C.main([]) == 1
    assert "theirs.txt: changed while holding OH-1, but claimed by OH-2" in capsys.readouterr().err
