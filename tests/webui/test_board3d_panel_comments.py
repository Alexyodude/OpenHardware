# SPDX-License-Identifier: MIT
"""What the comments of board3d-panel.js say about its functions.

The comment at the top of reload() gives no count of its callers (OH-621). The
header names every function on window.boardPins, and the comment over `shown`
does not put reload() on a timer (OH-622).
"""
import pathlib
import re

PANEL = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static" / "board3d-panel.js"


def joined(comment):
    """The lines of a comment as one string, without their markers."""
    return " ".join(line.strip().lstrip("/").lstrip(":").strip() for line in comment.splitlines())


def test_the_comment_in_reload_gives_no_count_of_its_callers():
    source = PANEL.read_text(encoding="utf-8")
    comment = re.search(r"^async function reload\(\) \{\n((?:[ \t]*//[^\n]*\n)+)",
                        source, re.MULTILINE).group(1)
    words = joined(comment)

    assert "caller" in words
    count = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten"
    assert not re.search(rf"\b({count}) (direct )?callers?\b", words), words


def test_the_header_names_every_function_on_window_board_pins():
    source = PANEL.read_text(encoding="utf-8")
    published = re.search(r"^window\.boardPins = \{(.*)\};$", source, re.MULTILINE).group(1)
    names = [entry.split(":")[0].strip() for entry in published.split(",") if entry.strip()]
    header = joined(source.split("\nconst ")[0])

    word = {2: "two", 3: "three", 4: "four"}[len(names)]
    assert f"publishes {word} functions on `window.boardPins`" in header, header
    for name in names:
        assert f"`{name}`" in header, name


def test_the_comment_over_shown_does_not_put_reload_on_a_timer():
    source = PANEL.read_text(encoding="utf-8")
    comment = re.search(r"((?:^//:[^\n]*\n)+)let shown = null;", source, re.MULTILINE).group(1)
    words = joined(comment)

    assert "timer" not in words, words
    assert "`reload`" in words and "`levels`" in words, words
