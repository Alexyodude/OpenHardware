# SPDX-License-Identifier: MIT
"""The comment at the top of reload() gives no count of its callers (OH-621)."""
import pathlib
import re

PANEL = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static" / "board3d-panel.js"


def test_the_comment_in_reload_gives_no_count_of_its_callers():
    source = PANEL.read_text(encoding="utf-8")
    comment = re.search(r"^async function reload\(\) \{\n((?:[ \t]*//[^\n]*\n)+)",
                        source, re.MULTILINE).group(1)
    words = " ".join(line.strip().lstrip("/").strip() for line in comment.splitlines())

    assert "caller" in words
    count = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten"
    assert not re.search(rf"\b({count}) (direct )?callers?\b", words), words
