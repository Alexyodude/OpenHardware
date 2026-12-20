# OpenHardware — tests for the byte-stable gzipped JSON fixture writer.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.

"""`tools/fixture_gz.py` against OH-286: a no-change regeneration shows no diff on any zlib.

The tests stand in for "another zlib build" with a different compression level.
That gives the same JSON in different deflate bytes, which is exactly what
zlib 1.3 and 1.4 do with the same level.
"""

import gzip

import pytest

from tools import fixture_gz

PAYLOAD = {"cases": [{"n": n, "word": f"{n * 2654435761 % 2**32:08x}"} for n in range(2000)],
           "layout": {"code": 0x20001000}}


def other_build(payload: object) -> bytes:
    """The same text compressed differently, as a different zlib would."""
    data = gzip.compress(fixture_gz.encode(payload), compresslevel=1, mtime=0)
    assert data != gzip.compress(fixture_gz.encode(payload), mtime=0), \
        "the stand-in for another zlib build must give different bytes"
    return data


def test_a_fixture_whose_json_is_unchanged_keeps_its_bytes(tmp_path):
    path = tmp_path / "vectors.json.gz"
    before = other_build(PAYLOAD)
    path.write_bytes(before)

    assert fixture_gz.dump(path, PAYLOAD) is False
    assert path.read_bytes() == before


def test_a_fixture_whose_json_changed_is_rewritten(tmp_path):
    path = tmp_path / "vectors.json.gz"
    path.write_bytes(other_build(PAYLOAD))
    changed = {**PAYLOAD, "layout": {"code": 0x20002000}}

    assert fixture_gz.dump(path, changed) is True
    assert gzip.decompress(path.read_bytes()) == fixture_gz.encode(changed)


def test_a_missing_or_unreadable_fixture_is_written(tmp_path):
    whole = gzip.compress(fixture_gz.encode(PAYLOAD), mtime=0)
    for name, before in [("missing", None), ("not-gzip", b"not gzip at all"),
                         ("truncated", whole[: len(whole) // 2]),
                         ("corrupt", whole[:10] + bytes(len(whole) - 10))]:
        path = tmp_path / f"{name}.json.gz"
        if before is not None:
            path.write_bytes(before)
        assert fixture_gz.dump(path, PAYLOAD) is True, name
        assert gzip.decompress(path.read_bytes()) == fixture_gz.encode(PAYLOAD), name


def test_a_written_fixture_carries_no_timestamp(tmp_path):
    path = tmp_path / "vectors.json.gz"
    fixture_gz.dump(path, PAYLOAD)
    # RFC 1952: bytes 4..7 of the member header are MTIME.
    assert path.read_bytes()[4:8] == bytes(4)


def test_the_text_is_canonical():
    assert fixture_gz.encode({"b": 1, "a": [1, 2]}) == b'{"a":[1,2],"b":1}'


# raises=AssertionError: a renamed or re-signed `_dump` must fail here, not
# keep xfailing on an AttributeError and leave the tripwire silent.
@pytest.mark.xfail(strict=True, raises=AssertionError, reason=(
    "OH-286: m4_oracle._dump still calls gzip.compress directly. It switches to "
    "fixture_gz.dump once tools/m4_oracle.py is free of OH-297's claim, and this "
    "marker goes then: under strict it fails as soon as the switch lands."))
def test_m4_oracle_leaves_an_unchanged_fixture_alone(tmp_path):
    from tools import m4_oracle

    path = tmp_path / "vectors.json.gz"
    before = other_build(PAYLOAD)
    path.write_bytes(before)

    m4_oracle._dump(path, PAYLOAD)
    assert path.read_bytes() == before
