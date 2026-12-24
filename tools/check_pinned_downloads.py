# OpenHardware - ask whether every pinned download still answers (OH-379)
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""Fetch every pinned download of the site build into an empty cache.

    python tools/check_pinned_downloads.py

The build asks the network for a pin only when its cache lacks the file, so on
a machine that has built once a withdrawn download is never noticed. This gets
each pin through the build's own fetch, which holds it to its size and sha256,
and compiles nothing. It goes on past a failure, asks once more at the end for
each pin that failed, and exits 1 if any failed twice, naming each. It
downloads about 1 GB, so it has a daily workflow of its own,
`.github/workflows/pinned-downloads.yml`, and `checkall.py` does not run it.
"""

from __future__ import annotations

import concurrent.futures
import pathlib
import socket
import sys
import tempfile
import typing

REPO = pathlib.Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from tools import (  # noqa: E402
    board_sources, build_compiler, build_site, compiler_pins, get_blender, site_licences,
    site_models)

MODULES = (build_compiler, build_site, get_blender, site_licences)
Pin = build_compiler.Pinned | build_site.Pinned | site_licences.Pinned

#: How long a server may say nothing, where the fetch sets no limit of its own:
#: `build_compiler`'s does not, and one silent server must not hide the others.
SILENCE_S = 60.0


def pins_in(value: object) -> typing.Iterator[Pin]:
    """Every pin in `value`, however deep in its containers."""
    if isinstance(value, Pin):
        yield value
    elif isinstance(value, dict):
        yield from pins_in(tuple(value.values()))
    elif isinstance(value, (tuple, list, set, frozenset)):
        for item in value:
            yield from pins_in(item)


def pins() -> list[Pin]:
    """Every pin the build's modules hold, once each."""
    archives = [build_site.Pinned(board_sources.source(name).fetch.url, pin.sha256, pin.size)
                for name, pin in site_models.ARCHIVES.items()]
    return list(dict.fromkeys(
        [*(pin for module in MODULES for pin in pins_in(vars(module))), *archives]))


def fetch(pin: Pin) -> pathlib.Path:
    """`pin`, by the fetch the build itself uses for it."""
    if isinstance(pin, build_compiler.Pinned):
        return compiler_pins.fetch(pin)
    return build_site.fetch_pinned(build_site.Pinned(*pin))


def ask(wanted: typing.Iterable[Pin]) -> dict[Pin, BaseException]:
    """Fetch each pin into an empty cache, printing how it went, and return the
    errors by pin."""
    failed = {}
    with (tempfile.TemporaryDirectory(prefix="pinned-downloads-") as empty,
          concurrent.futures.ThreadPoolExecutor(8) as pool):
        build_compiler.CACHE = build_site.CACHE = pathlib.Path(empty)
        running = {pool.submit(fetch, pin): pin for pin in wanted}
        for done in concurrent.futures.as_completed(running):
            pin, exc = running[done], done.exception()
            # The error now as well: a job stopped at its limit has no summary.
            print(f"FAILED {pin.url}: {exc}" if exc else f"ok     {pin.url}", flush=True)
            if exc:
                failed[pin] = exc
    return failed


def main() -> int:
    wanted = pins()
    socket.setdefaulttimeout(SILENCE_S)
    failed = ask(wanted)
    if failed:
        # A lookup that failed for a moment is not a withdrawn download, and by
        # now the rest of the pins have taken minutes. The cache is a new one:
        # the build's fetch leaves a bad file in it, and would find that again.
        print(f"\nasking again for the {len(failed)} that failed")
        failed = ask(failed)
    if failed:
        print(f"\n{len(failed)} of {len(wanted)} pinned downloads failed twice:")
        for pin, exc in failed.items():
            print(f"{pin.url}\n    {type(exc).__name__}: {exc}")
        return 1
    print(f"\nall {len(wanted)} pinned downloads answered with the pinned bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
