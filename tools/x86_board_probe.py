#!/usr/bin/env python3
# OpenHardware - drive PICSimLab's x86 board over rcontrol and assert it runs.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""The CI oracle for patches/0002 (bsim_i8086 + board_x86).

Design: `.omc/plans/oh-9-design.md` section 5. Three jobs:

    python tools/x86_board_probe.py --write-hex demo.hex
    python tools/x86_board_probe.py --port 5000          # the assertions
    python tools/x86_board_probe.py --exit --port 5000   # send `exit` only

Both keep retrying a refused connect for `--timeout` seconds (default 60)
while PICSimLab starts, and open exactly one connection; `Probe.connect`
says why there is no separate wait for the port.

**The demo image.** At physical FFFF0, where an 8086 fetches after reset, a
far jump to 0000:0100. At 00100 a program that stores A5 5A C3 3C at
0000:0500..0503, increments a boot counter at 0000:0504 and halts. RAM
survives a reset, so the counter counts boots: 01 after the first run, 02
after a `reset`, and so on. That makes run, reset, stop and start each
observable through `dumpr` alone, which is the only window rcontrol gives.

**The assertions** are design section 5 step 8, in order. Every exchange is
printed, every poll is capped at `POLL_CAP` seconds and fails naming the last
value it saw, and a connection failure exits non-zero. Nothing here skips:
an oracle that cannot be reached is a failed oracle
(`rules/conformance-fixtures.md` section 4).

**The parsers** (`parse_dump`, `parse_info`, `parse_blist`) are written
against the reply formats in upstream's `src/lib/rcontrol.cc`, so a test can
feed them canned text:

* `blist`  -> ``Supported Boards:\\r\\n`` then `` name,`` per board, then
  ``\\r\\nOk\\r\\n>`` (`CPICSimLab::GetSupportedBoards`).
* `info`   -> ``Board:     %s``, ``Processor: %s``, ``Frequency: %10.0f Hz``,
  ``Use Spare: %i``, then indented input/output lines, then ``Ok``.
* `dumpr A N` / `dumpf A N` -> ``%04X: `` then ``%02X `` per byte, at most
  16 to a line, then ``\\r\\n``; after the last line ``\\r\\nOk\\r\\n>``. The
  address is parsed as hex and the count as DECIMAL (``sscanf("%x %u")``).
  `dumpr A` alone -> ``%04X: %02X \\r\\nOk\\r\\n>``.
"""

from __future__ import annotations

import argparse
import os
import pathlib
import re
import sys
import time

try:
    from webui.rcontrol import (
        RControlClient,
        RControlCommandError,
        RControlConnectionError,
        RControlError,
    )
except ModuleNotFoundError:  # pragma: no cover - exercised only as a script
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
    from webui.rcontrol import (
        RControlClient,
        RControlCommandError,
        RControlConnectionError,
        RControlError,
    )

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 5000

#: Seconds any one poll may take before it fails with the last value seen.
POLL_CAP = 20.0
#: Seconds between polls.
POLL_INTERVAL = 0.25
#: Seconds the stopped simulation is watched to prove it stays stopped.
STOP_HOLD = 2.0
#: Seconds between connect attempts while the port still refuses.
CONNECT_RETRY = 0.5

BOARD = "x86"
PROCESSOR = "8086"

# -- the demo image ---------------------------------------------------------

#: Physical address the 8086 fetches from after reset (FFFF:0000).
RESET_VECTOR = 0xFFFF0
#: Where the demo program is loaded and where the reset vector jumps.
PROGRAM_BASE = 0x00100
#: Where the program stores its signature, and the boot counter after it.
SIGNATURE_AT = 0x00500
SIGNATURE = bytes((0xA5, 0x5A, 0xC3, 0x3C))
COUNTER_AT = SIGNATURE_AT + len(SIGNATURE)  # 0x00504

#: JMP FAR 0000:0100 -- EA, offset low/high, segment low/high.
RESET_JUMP = bytes((0xEA, 0x00, 0x01, 0x00, 0x00))

#: Hand-encoded 8086, one instruction per entry. The ModRM byte 06 is
#: mod=00 rm=110: a bare disp16 address, in DS.
PROGRAM = b"".join((
    bytes((0x31, 0xC0)),                    # xor ax, ax
    bytes((0x8E, 0xD8)),                    # mov ds, ax
    bytes((0xC6, 0x06, 0x00, 0x05, 0xA5)),  # mov byte [0x0500], 0xA5
    bytes((0xC6, 0x06, 0x01, 0x05, 0x5A)),  # mov byte [0x0501], 0x5A
    bytes((0xC6, 0x06, 0x02, 0x05, 0xC3)),  # mov byte [0x0502], 0xC3
    bytes((0xC6, 0x06, 0x03, 0x05, 0x3C)),  # mov byte [0x0503], 0x3C
    bytes((0xFE, 0x06, 0x04, 0x05)),        # inc byte [0x0504]
    bytes((0xF4,)),                         # hlt
))


def _record(kind: int, address: int, data: bytes) -> str:
    """One Intel HEX record, checksum included."""
    body = bytes((len(data), (address >> 8) & 0xFF, address & 0xFF, kind)) + data
    checksum = (-sum(body)) & 0xFF
    return ":" + (body + bytes((checksum,))).hex().upper()


def demo_hex() -> str:
    """The demo image as Intel HEX text, deterministic byte for byte.

    The boot window is reached with a type-04 (extended linear address)
    record, which design section 2's loader reads as ``base = value << 16``.
    """
    lines = [_record(0x04, 0, bytes((0x00, 0x00)))]
    for offset in range(0, len(PROGRAM), 16):
        lines.append(_record(0x00, PROGRAM_BASE + offset, PROGRAM[offset:offset + 16]))
    upper = RESET_VECTOR >> 16
    lines.append(_record(0x04, 0, bytes(((upper >> 8) & 0xFF, upper & 0xFF))))
    lines.append(_record(0x00, RESET_VECTOR & 0xFFFF, RESET_JUMP))
    lines.append(_record(0x01, 0, b""))
    return "\n".join(lines) + "\n"


def parse_intel_hex(text: str) -> dict[int, int]:
    """Physical address -> byte, from Intel HEX records 00, 01, 02 and 04.

    Raises ValueError on a malformed record or a bad checksum. Exists so the
    demo image can be checked against the real core without PICSimLab.
    """
    memory: dict[int, int] = {}
    base = 0
    for number, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if not line.startswith(":"):
            raise ValueError(f"line {number}: no ':' start code: {line!r}")
        raw = bytes.fromhex(line[1:])
        if len(raw) < 5 or len(raw) != raw[0] + 5:
            raise ValueError(f"line {number}: length does not match: {line!r}")
        if sum(raw) & 0xFF:
            raise ValueError(f"line {number}: bad checksum: {line!r}")
        address, kind, data = (raw[1] << 8) | raw[2], raw[3], raw[4:4 + raw[0]]
        if kind == 0x00:
            for i, value in enumerate(data):
                memory[(base + address + i) & 0xFFFFF] = value
        elif kind == 0x01:
            break
        elif kind == 0x02:
            base = ((data[0] << 8) | data[1]) << 4
        elif kind == 0x04:
            base = ((data[0] << 8) | data[1]) << 16
    return memory


# -- reply parsers -----------------------------------------------------------

_DUMP_LINE = re.compile(r"^([0-9A-Fa-f]{4,}):((?:\s+[0-9A-Fa-f]{2})*)\s*$")
_FRAMING = {"", "Ok", ">", "Ok\r\n>"}


def _payload_lines(reply_text: str) -> list[str]:
    """The reply's lines without the status line and the prompt."""
    lines = []
    for line in reply_text.replace("\r\n", "\n").split("\n"):
        stripped = line.strip()
        if stripped in _FRAMING:
            continue
        if stripped == "ERROR":
            raise ValueError("reply reports ERROR")
        lines.append(stripped)
    return lines


def parse_dump(reply_text: str) -> bytes:
    """The bytes of a `dumpr` / `dumpf` reply, in address order.

    Accepts the raw reply (with ``Ok`` and ``>``) or a body without them.
    Every line must be ``ADDR: XX XX ...``, and each line must start where
    the previous one ended; anything else raises ValueError rather than
    returning a short or shuffled result.
    """
    out = bytearray()
    expected: int | None = None
    for line in _payload_lines(reply_text):
        match = _DUMP_LINE.match(line)
        if not match:
            raise ValueError(f"not a dump line: {line!r}")
        address = int(match.group(1), 16)
        values = bytes(int(v, 16) for v in match.group(2).split())
        if expected is not None and address != expected:
            raise ValueError(f"dump line at {address:04X}, expected {expected:04X}")
        expected = address + len(values)
        out += values
    if expected is None:
        raise ValueError(f"no dump lines in {reply_text!r}")
    return bytes(out)


def parse_info(reply_text: str) -> dict[str, str]:
    """The ``Key: value`` header of an `info` reply.

    Returns ``Board``, ``Processor``, ``Frequency`` and ``Use Spare`` as
    strings. The indented ``board.in[..]`` / ``board.out[..]`` / ``part[..]``
    lines that follow are not part of the header and are not returned.
    """
    fields: dict[str, str] = {}
    for line in reply_text.replace("\r\n", "\n").split("\n"):
        if not line or line[0].isspace():
            continue
        key, sep, value = line.partition(":")
        if sep and key in ("Board", "Processor", "Frequency", "Use Spare"):
            fields[key] = value.strip()
    if "Board" not in fields or "Processor" not in fields:
        raise ValueError(f"no Board/Processor lines in {reply_text!r}")
    return fields


def parse_blist(reply_text: str) -> list[str]:
    """Board names from a `blist` reply: `` name,`` repeated on one line."""
    lines = _payload_lines(reply_text)
    if not lines or lines[0] != "Supported Boards:":
        raise ValueError(f"no 'Supported Boards:' header in {reply_text!r}")
    names: list[str] = []
    for line in lines[1:]:
        names.extend(name.strip() for name in line.split(",") if name.strip())
    return names


# -- the session -------------------------------------------------------------

class ProbeFailure(Exception):
    """An assertion of design section 5 step 8 did not hold."""


class Probe:
    """One rcontrol session that records every exchange."""

    def __init__(self, host: str, port: int) -> None:
        self.client = RControlClient(host=host, port=port)
        self.transcript: list[str] = []

    def log(self, text: str) -> None:
        print(text, flush=True)
        self.transcript.append(text)

    def connect(self, timeout: float = 0.0) -> None:
        """Connect, retrying only a refused connect, for up to `timeout` s.

        A refused connect never reached rcontrol. Anything else -- an accepted
        connection that drops, a timeout -- fails at once, because a second
        connection is exactly what must not happen: upstream's `rcontrol_loop`
        keeps one `ret` for all its client slots in a pass, so one client
        disconnecting closes the next slot's client right after its reply.
        A separate "is the port open" connection did that to this probe
        (run 46999487139), so there is no such connection any more.
        """
        self.log(f"connect {self.client.host}:{self.client.port}")
        deadline = time.monotonic() + timeout
        attempts = 1
        while True:
            try:
                banner = self.client.connect()
                break
            except RControlConnectionError as exc:
                refused = isinstance(exc.__cause__, ConnectionRefusedError)
                if not refused or time.monotonic() >= deadline:
                    self.log(f"  {attempts} attempt(s)")
                    raise
            attempts += 1
            time.sleep(CONNECT_RETRY)
        if attempts > 1:
            self.log(f"  accepted on attempt {attempts}")
        self.log("  banner: " + " / ".join(line.strip() for line in banner.splitlines() if line.strip()))

    def send(self, command: str, quiet: bool = False) -> str:
        """Send one command; return its raw reply. ERROR raises ProbeFailure."""
        if not quiet:
            self.log(f"> {command}")
        try:
            reply = self.client.command(command).raw
        except RControlCommandError as exc:
            self.log(f"< {exc.args[1].raw!r}")
            raise ProbeFailure(f"{command!r} returned ERROR") from exc
        if not quiet:
            self.log("< " + repr(reply))
        return reply

    def dump(self, command: str, quiet: bool = False) -> bytes:
        return parse_dump(self.send(command, quiet=quiet))

    def poll(self, command: str, want: bytes, cap: float = POLL_CAP) -> None:
        """Repeat a dump until it equals `want`, or fail after `cap` seconds."""
        self.log(f"poll {command!r} until {want.hex(' ').upper()} (cap {cap:g}s)")
        deadline = time.monotonic() + cap
        polls = 0
        last = b""
        while True:
            last = self.dump(command)
            polls += 1
            if last == want:
                self.log(f"  {last.hex(' ').upper()} after {polls} poll(s)")
                return
            if time.monotonic() >= deadline:
                self.log(f"  last value {last.hex(' ').upper()} after {polls} poll(s)")
                raise ProbeFailure(
                    f"{command!r} never read {want.hex(' ').upper()} within {cap:g}s; "
                    f"last value seen {last.hex(' ').upper()}"
                )
            time.sleep(POLL_INTERVAL)

    def expect(self, what: str, got: object, want: object) -> None:
        if got != want:
            self.log(f"  FAIL {what}: got {got!r}, want {want!r}")
            raise ProbeFailure(f"{what}: got {got!r}, want {want!r}")
        self.log(f"  ok {what}: {got!r}")

    def send_exit(self) -> None:
        """`exit` replies ``Ok`` only as the server shuts down, or not at all.

        Either is accepted; the caller proves the exit by the process ending.
        An ERROR reply still fails.
        """
        self.log("> exit")
        try:
            reply = self.client.command("exit").raw
            self.log("< " + repr(reply))
        except RControlCommandError as exc:
            self.log(f"< {exc.args[1].raw!r}")
            raise ProbeFailure("'exit' returned ERROR") from exc
        except RControlConnectionError as exc:
            self.log(f"  connection ended on exit: {exc}")


def run_assertions(probe: Probe) -> None:
    """Design section 5 step 8, in order."""
    counter = f"dumpr {COUNTER_AT:X} 1"

    probe.log("[1] the board is registered and selected")
    boards = parse_blist(probe.send("blist"))
    probe.expect(f"{BOARD!r} in blist", BOARD in boards, True)
    info = parse_info(probe.send("info"))
    probe.expect("info Board", info["Board"], BOARD)
    probe.expect("info Processor", info["Processor"], PROCESSOR)

    probe.log("[2] the image is in the boot window")
    rom_offset = RESET_VECTOR - 0xF0000
    probe.expect(
        f"dumpf {rom_offset:X} {len(RESET_JUMP)}",
        probe.dump(f"dumpf {rom_offset:X} {len(RESET_JUMP)}").hex(" ").upper(),
        RESET_JUMP.hex(" ").upper(),
    )

    probe.log("[3] the program ran from startup")
    probe.poll(f"dumpr {SIGNATURE_AT:X} {len(SIGNATURE) + 1}", SIGNATURE + b"\x01")

    probe.log("[4] reset re-executes from FFFF:0 and RAM survives it")
    probe.send("reset")
    probe.poll(counter, b"\x02")

    probe.log("[5] a stopped simulation stays stopped across a reset")
    probe.send("sim stop")
    probe.send("reset")
    probe.log(f"  wait {STOP_HOLD:.0f}s")
    time.sleep(STOP_HOLD)
    probe.expect(counter, probe.dump(counter).hex(" ").upper(), "02")

    probe.log("[6] start resumes")
    probe.send("sim start")
    probe.poll(counter, b"\x03")

    probe.log("[7] exit")
    probe.send_exit()


def _summary(transcript: list[str], verdict: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as fh:
        fh.write("## x86 board probe\n\n")
        fh.write(f"**{verdict}**\n\n```\n")
        fh.write("\n".join(transcript))
        fh.write("\n```\n")


def probe_main(host: str, port: int, exit_only: bool = False, timeout: float = 0.0) -> int:
    probe = Probe(host, port)
    verdict = "FAILED"
    code = 1
    try:
        probe.connect(timeout)
        if exit_only:
            probe.send_exit()
        else:
            run_assertions(probe)
        verdict, code = "PASSED", 0
    except RControlConnectionError as exc:
        probe.log(f"CONNECTION FAILED: {exc}")
        verdict = "FAILED: connection"
    except (ProbeFailure, ValueError, RControlError) as exc:
        probe.log(f"ASSERTION FAILED: {exc}")
        verdict = f"FAILED: {exc}"
    finally:
        probe.client.close()
        probe.log(verdict)
        _summary(probe.transcript, verdict)
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT,
                        help="rcontrol port to probe (default %(default)s)")
    parser.add_argument("--write-hex", metavar="PATH", type=pathlib.Path,
                        help="write the demo Intel HEX image and exit")
    parser.add_argument("--timeout", type=float, default=60.0,
                        help="seconds to keep retrying a refused connect "
                             "while PICSimLab starts (default %(default)s)")
    parser.add_argument("--exit", action="store_true",
                        help="connect and send `exit` only, asserting nothing else")
    args = parser.parse_args(argv)

    if args.write_hex is not None:
        args.write_hex.write_text(demo_hex(), encoding="ascii", newline="\n")
        print(f"wrote {args.write_hex}")
        return 0
    return probe_main(args.host, args.port, exit_only=args.exit, timeout=args.timeout)


if __name__ == "__main__":
    sys.exit(main())
