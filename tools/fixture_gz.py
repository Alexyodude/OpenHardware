# OpenHardware — write a gzipped JSON fixture so that a no-change regeneration
# leaves it byte for byte as it was.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""A gzipped JSON fixture that a regeneration leaves alone when nothing changed.

`gzip.compress(text, mtime=0)` keeps the timestamp out of the header, and that
makes the bytes reproducible on one zlib build only. Deflate's output is not
specified across zlib versions, and pinning a level and a strategy does not
specify it either. Regenerating under zlib 1.4 a fixture that was written under
1.3 gives the same JSON in different bytes, so git shows a binary diff for a
change that changed nothing (OH-286).

So `dump` compares what the file says instead of its bytes. When the file on
disk decompresses to exactly the text it would write, it is not rewritten, and
whichever zlib wrote it last keeps its bytes. A file that is missing, is not
gzip, or says something else is written fresh.
"""

from __future__ import annotations

import gzip
import json
import pathlib
import zlib


def encode(payload: object) -> bytes:
    """The canonical text: sorted keys, no whitespace, so equal payloads are equal bytes."""
    return json.dumps(payload, separators=(",", ":"), sort_keys=True).encode()


def dump(path: pathlib.Path, payload: object) -> bool:
    """Write `payload` to `path` gzipped, unless the file already says it.

    Returns whether the file was written.
    """
    text = encode(payload)
    try:
        if gzip.decompress(path.read_bytes()) == text:
            return False
    except (OSError, EOFError, zlib.error):
        # Missing, unreadable, not gzip, or truncated: there is nothing to keep.
        pass
    path.write_bytes(gzip.compress(text, mtime=0))
    return True
