# OpenHardware - where a request's time went, when the page asks.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Say which part of answering a request took how long, per OH-680.

    with timing.recording():
        with timing.span("step the core"):
            ...
        header = timing.reply_header()

**Off unless a request asks.** `span` outside a `recording` hands back one
shared object that does nothing, so the cost of a span nobody asked for is one
lookup. The rule for new ones is `rules/latency-spans.md`: a span goes round a
batch, never inside a loop over instructions, and its name is a string literal,
so nothing a person typed, loaded or stored can reach a trace.

**Spans travel in a reply header, never in the JSON.** The two transports are
held to identical replies (`tests/webui/test_inpage.py`), and a recording that
changed what it recorded would be no use.

The clock is this process's own. The page places these spans inside its own
span for the request, and says how far off that can be.
"""

from __future__ import annotations

import contextlib
import contextvars
import json
import time
import types
import typing

#: A request carrying this header, with any value, is recorded.
HEADER_ASK = "X-OpenHardware-Trace"

#: The reply's spans: `[[name, start, end, parent], ...]`, in microseconds from
#: when the recording began. `parent` is an index into the list, or -1.
HEADER_SPANS = "X-OpenHardware-Spans"


class _Recording:
    def __init__(self) -> None:
        self.began = time.perf_counter_ns()
        # `[name, start, end | None, parent]`; None while the span is open.
        self.spans: list[list] = []
        self.innermost = -1

    def now(self) -> float:
        return (time.perf_counter_ns() - self.began) / 1000


class _Span:
    def __init__(self, into: _Recording, name: str) -> None:
        self.into = into
        self.name = name

    def __enter__(self) -> None:
        into = self.into
        self.index = len(into.spans)
        into.spans.append([self.name, into.now(), None, into.innermost])
        into.innermost = self.index

    def __exit__(self, kind: type[BaseException] | None,
                 error: BaseException | None,
                 trace: types.TracebackType | None) -> None:
        mine = self.into.spans[self.index]
        mine[2] = self.into.now()
        self.into.innermost = mine[3]


_NOT_RECORDING = contextlib.nullcontext()

# A context variable, because the server answers each connection on a thread.
_recording: contextvars.ContextVar[_Recording | None] = contextvars.ContextVar(
    "openhardware_recording", default=None)


@contextlib.contextmanager
def recording() -> typing.Iterator[None]:
    """Keep every `span` opened inside this, on this thread."""
    before = _recording.set(_Recording())
    try:
        yield
    finally:
        _recording.reset(before)


def span(name: str) -> typing.ContextManager[None]:
    """Time what is inside, if anyone asked. `name` is a string literal."""
    into = _recording.get()
    return _NOT_RECORDING if into is None else _Span(into, name)


def reply_header() -> str | None:
    """The spans so far for `HEADER_SPANS`, or None when nothing is recorded.

    A span still open is written as ending now. The one round the whole answer
    always is: a header goes out before the body, so sending the reply is not
    in any span, and the page says that it is not.
    """
    into = _recording.get()
    if into is None:
        return None
    now = into.now()
    return json.dumps([[name, round(start, 1), round(now if end is None else end, 1), parent]
                       for name, start, end, parent in into.spans],
                      separators=(",", ":"))
