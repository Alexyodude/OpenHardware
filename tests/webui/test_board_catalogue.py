# OpenHardware — per-board status, and the rule that it is never asserted.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# The catalogue's whole job is to keep three questions apart -- what chip, what
# instruction set, and can it actually run something -- because blurring them
# is how a board comes to be described as working on the strength of its chip
# being famous. These tests are mostly about that separation.

import pathlib
import re

import pytest

from tools import build_core
from webui.boards import catalogue

# --- the chip comes from the name ------------------------------------------


def test_a_plain_name_gives_its_chip():
    assert catalogue.chip_for("XIAO-RP2040-DIP") == "RP2040"


def test_a_hyphenated_chip_survives():
    assert catalogue.chip_for("XIAO-ESP32-C3-SMD") == "ESP32-C3"


def test_a_hyphenated_package_does_not_eat_the_chip():
    """The bug this rule was rewritten to fix. `DIP-SMD` is a two-word package,
    so 'everything between the prefix and the last field' yielded a chip called
    `ESP32-C3-DIP`, which then fell through to 'not in the survey' -- one board
    quietly unknown while its two siblings resolved."""
    assert catalogue.chip_for("XIAO-ESP32-C3-DIP-SMD") == "ESP32-C3"


def test_an_underscored_package_survives_too():
    assert catalogue.chip_for("XIAO-ESP32-S3-SMD_PAD") == "ESP32-S3"


def test_the_two_spellings_of_nordic_parts_both_resolve():
    """Seeed spells these inconsistently. Matching is case-insensitive so that
    `nRF54l15` and `nRF54LM20A` do not need two entries each."""
    assert catalogue.chip_for("XIAO-nRF54l15-DIP") == "nRF54l15"
    assert catalogue.chip_for("XIAO-nRF54LM20A-SMD") == "nRF54LM20A"


def test_no_xiao_board_is_named_rather_than_parsed():
    """OH-171. The XIAO STM32C5 was in IRREGULAR only because its key carried
    Seeed's doubled footprint declaration; filed under the footprint file's own
    name it parses by rule, as its siblings do."""
    assert [name for name in catalogue.IRREGULAR if name.startswith("XIAO-")] == []
    assert catalogue.chip_for("XIAO-STM32C5-SMD") == "STM32C5"


def test_no_board_file_repeats_its_own_prefix():
    """OH-171. A board was filed as `XIAO-` plus Seeed's own doubled footprint
    declaration, so its chip parsed as `XIAO STM32C5` and it needed an
    IRREGULAR row to resolve at all. tools/import_board.py names a board after
    the vendor's file, not its declaration; this holds every committed board
    file to that, whichever tool or hand wrote it."""
    stems = sorted(path.stem for path in catalogue.BOARDS_DIR.glob("*.json"))
    doubled = [stem for stem in stems
               if re.match(r"([^-\s]+)[-\s]+\1(?:[-\s]|$)", stem, re.IGNORECASE)]
    assert len(stems) > 1, f"no board files under {catalogue.BOARDS_DIR}"
    assert doubled == [], f"a board file repeats its own prefix: {doubled}"


def test_a_board_that_is_not_a_xiao_is_named_rather_than_parsed():
    assert catalogue.chip_for("Arduino Uno") == "ATmega328P"


def test_a_chip_that_merely_extends_a_known_one_is_not_that_chip():
    """The ESP32-C61 is a real Espressif part and is not an ESP32-C6.

    Without a delimiter check, `startswith` matched any name beginning with a
    known chip, so this resolved to ESP32-C6 and would have been silently
    given the wrong instruction set -- the same failure class as the
    ESP32-C3-DIP bug the table-matching rewrite was meant to fix.
    """
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-ESP32-C61-DIP")


def test_a_suffixed_chip_name_is_not_the_chip_it_starts_with():
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-RP2040X-SMD")


def test_a_longer_number_is_not_the_shorter_one():
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-MG240-DIP")


def test_a_part_code_after_a_shorter_chip_is_not_a_package():
    """With the bare `ESP32` in CHIPS (OH-248), `XIAO-ESP32-C61-DIP` ends
    `ESP32` at a `-` as well as failing `ESP32-C6`. The segment after it,
    `C61`, carries a digit and names a part; a package never does."""
    assert "ESP32" in catalogue.CHIPS
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-ESP32-C61-DIP")
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-ESP32-H21-SMD")
    assert catalogue.chip_for("XIAO-ESP32-H2-SMD") == "ESP32-H2"
    assert catalogue.chip_for("XIAO-ESP32-DIP") == "ESP32"
    assert catalogue.chip_for("XIAO-ESP32-S3-SMD_PAD") == "ESP32-S3"


def test_the_first_esp32_boards_are_its_rows_and_claim_no_firmware():
    """The HUZZAH32 and the ESP32-POE are rows of tools/board_manifest.py on
    the original ESP32, an Xtensa LX6 that no core here runs (OH-248)."""
    assert catalogue.CHIPS["ESP32"] == ("Xtensa LX6", "xtensa")
    assert "ESP32" not in catalogue.FIRMWARE_VERIFIED
    for name in ("Adafruit HUZZAH32 ESP32 Feather", "Olimex ESP32-POE"):
        assert catalogue.chip_for(name) == "ESP32"
        assert name not in catalogue.BOARD_FIRMWARE_VERIFIED
    boards = {b.name: b for b in catalogue.catalogue()}
    for name in ("Adafruit HUZZAH32 ESP32 Feather", "Olimex ESP32-POE"):
        assert (boards[name].isa, boards[name].firmware_verified) == ("Xtensa LX6", False)


def test_the_delimiter_check_does_not_break_the_names_that_do_resolve():
    """The check must not be so strict it rejects real boards. All four
    awkward shapes still work: two-word package, underscored package,
    inconsistent case, and a plain name."""
    assert catalogue.chip_for("XIAO-ESP32-C3-DIP-SMD") == "ESP32-C3"
    assert catalogue.chip_for("XIAO-ESP32-S3-SMD_PAD") == "ESP32-S3"
    assert catalogue.chip_for("XIAO-nRF54LM20A-SMD") == "nRF54LM20A"
    assert catalogue.chip_for("XIAO-RP2040-DIP") == "RP2040"


def test_an_unrecognised_name_raises_rather_than_guessing():
    """Silently filing a board under an invented chip is how a catalogue
    starts lying."""
    with pytest.raises(catalogue.CatalogueError):
        catalogue.chip_for("XIAO-NotAChip-DIP")


def test_a_name_without_the_prefix_says_what_to_do_about_it():
    with pytest.raises(catalogue.CatalogueError) as caught:
        catalogue.chip_for("Raspberry Pi Pico")
    assert "IRREGULAR" in str(caught.value)


# --- every real board resolves ---------------------------------------------


def test_every_board_in_the_repository_resolves_to_a_known_chip():
    """A guard on the whole catalogue: no board may fall through to unknown."""
    unknown = [b.name for b in catalogue.catalogue() if b.core == "unknown"
               and b.chip != "STM32C5"]
    assert not unknown, f"{unknown} resolved to no known instruction set"


def test_the_catalogue_covers_every_board_file():
    from tools.inventory import collect_boards

    assert len(catalogue.catalogue()) == len(collect_boards())


# --- runnable is three facts, not one --------------------------------------


def _require_cores() -> None:
    """Build whatever core is absent, or skip naming the command that does."""
    try:
        for core in build_core.cores():
            build_core.ensure_built(core)
    except build_core.BuildError as exc:
        pytest.skip(f"the cores are not built, run: python tools/build_core.py ({exc})")


@pytest.fixture(scope="module")
def built_cores():
    """For the tests that ask which boards run, which a checkout with no
    `build/` answers with "none" (OH-421)."""
    _require_cores()


@pytest.mark.usefixtures("built_cores")
def test_a_board_is_runnable_only_when_its_core_is_built_and_it_is_described():
    board = next(b for b in catalogue.catalogue() if b.chip == "RP2040")
    assert board.core_exists and board.core_built and board.described
    assert board.runnable


@pytest.mark.usefixtures("built_cores")
def test_a_built_core_without_a_board_description_is_not_runnable(tmp_path):
    """A built core is not a working board: with no memory map and no
    peripherals there is nothing for an image to run against.

    **Written against a synthetic directory, and that is the point.** This used
    to name the SAMD21, which shared `cortexm0` with the RP2040 and had no
    description -- a real example, and a perishable one. `webui/boards/samd21.py`
    landed on 2026-08-25 and the example evaporated, taking the coverage with
    it: there is now no chip in the tree whose core is built and whose
    description is missing.

    A test that depends on which board happens to be undescribed stops testing
    the rule the moment somebody does the work. So this builds the case instead
    of finding it, and keeps holding as the remaining boards are described.
    """
    (tmp_path / "XIAO-SAMD21-DIP.json").write_text("{}", encoding="utf-8")
    board, = catalogue.catalogue(tmp_path)
    assert board.chip == "SAMD21"
    assert board.core_exists and board.core_built
    assert not board.described
    assert not board.runnable


def test_a_board_whose_core_does_not_exist_is_not_runnable():
    board = next(b for b in catalogue.catalogue() if b.chip == "ESP32-S3")
    assert not board.core_exists
    assert not board.runnable


def test_no_board_is_runnable_when_nothing_is_built(tmp_path, monkeypatch):
    """Deleting `build/` must take every board with it, rather than leaving a
    catalogue that still claims two boards work."""
    monkeypatch.setattr(build_core, "LIB_DIR", tmp_path / "empty")
    assert not any(b.runnable for b in catalogue.catalogue())


def test_a_core_that_cannot_be_built_skips_by_naming_the_command(tmp_path, monkeypatch):
    """OH-421. With no `build/`, five tests here failed on `core_built=False`
    and named no cause; the sixth below starts the server, which loads a core,
    and failed where nothing could build one. The second half holds them to the
    fixture: with the cores built, dropping it from one changes nothing anybody
    sees."""
    def refuse():
        raise build_core.BuildError("cmake is not on PATH")

    monkeypatch.setattr(build_core, "LIB_DIR", tmp_path / "empty")
    monkeypatch.setattr(build_core, "build", refuse)
    with pytest.raises(pytest.skip.Exception, match=r"python tools/build_core\.py"):
        _require_cores()

    for test in (
        test_a_board_is_runnable_only_when_its_core_is_built_and_it_is_described,
        test_a_built_core_without_a_board_description_is_not_runnable,
        test_the_cortexm0_row_left_the_backlog_when_the_samd21_was_described,
        test_running_firmware_is_a_separate_claim_from_being_runnable,
        test_the_rp2350_runs_on_its_hazard3_half_and_says_its_m33_half_does_not,
        test_the_board_listing_is_answered_while_the_session_lock_is_held,
    ):
        assert any(mark.args == ("built_cores",)
                   for mark in getattr(test, "pytestmark", [])), test.__name__


# --- the backlog is ordered by evidence ------------------------------------


def test_the_backlog_names_a_core_and_what_it_would_cost():
    waiting = catalogue.missing_cores()
    assert waiting, "everything cannot already be runnable"
    for row in waiting:
        assert row["boards"], f"{row['core']} blocks nothing"
        assert row["oracle"], f"{row['core']} has no oracle recorded"


def test_the_backlog_groups_by_core_rather_than_by_instruction_set_name(tmp_path):
    """Grouping by the ISA string split `cortexm33` into two rows and
    `riscv32` into three, so ten rows described five pieces of work.

    **The two spellings are built, not found.** This read them off the real
    backlog, where the RP2350 and the MG24 spelled one core's ISA two ways,
    until OH-157 moved the RP2350 to `riscv32` and left `cortexm33` with one
    spelling -- the same perishable-example trap
    `test_a_built_core_without_a_board_description_is_not_runnable` records.
    An ESP32-C3 and an ESP32-C6 with no description beside them are two
    spellings of one core, and must be one row.
    """
    cores = [row["core"] for row in catalogue.missing_cores()]
    assert len(cores) == len(set(cores)), f"a core appears twice: {cores}"
    (tmp_path / "XIAO-ESP32-C3-DIP.json").write_text("{}", encoding="utf-8")
    (tmp_path / "XIAO-ESP32-C6-DIP.json").write_text("{}", encoding="utf-8")
    row, = catalogue.missing_cores(tmp_path)
    assert row["core"] == "riscv32"
    assert row["isas"] == ["RV32IMAC", "RV32IMC"], row


def test_a_core_row_names_the_isa_its_core_runs_and_not_the_chips_other_half(tmp_path):
    """OH-210. The RP2350's ISA string keeps both halves of the silicon, and
    only the `riscv32` column says which one runs here. `missing_cores` took
    every board on a core and printed its whole string, so an RP2350 waiting on
    `riscv32` put "Armv8-M (Cortex-M33)" in that row -- work that is OH-36's.

    Built, not found: nothing is described in an empty directory, so the board
    waits whatever is built on this machine.
    """
    (tmp_path / "XIAO-RP2350-DIP.json").write_text("{}", encoding="utf-8")
    board, = catalogue.catalogue(tmp_path)
    assert board.core == "riscv32" and not board.runnable
    row, = catalogue.missing_cores(tmp_path)
    assert row["core"] == "riscv32"
    assert row["isas"] == ["RV32 (Hazard3)"], row
    assert all(isa in board.isa for isa in row["isas"]), (row, board.isa)


def test_every_core_isa_names_one_half_of_its_chips_own_string():
    """OH-210. `CORE_ISA` overrides `CHIPS` silently, so an entry for a chip
    that left `CHIPS`, or whose string no longer holds the half named, would
    put words in a backlog row that nothing else in the repository says.
    """
    for chip, half in catalogue.CORE_ISA.items():
        assert chip in catalogue.CHIPS, (chip, sorted(catalogue.CHIPS))
        isa, _core = catalogue.CHIPS[chip]
        assert half in isa.split(" + "), (chip, half, isa)


def test_the_page_sentence_the_rest_has_no_core_stays_true():
    """OH-210. The boards table says of a split chip "The rest has no core."
    That sentence is written in `emulator.js`, so a core added for the other
    half would leave it false with every other test green. The other half is
    named by the chips that carry it alone in `CHIPS`: the RP2350's
    "Armv8-M (Cortex-M33)" is the MG24's and the nRF54s', on `cortexm33`.
    """
    for chip, half in catalogue.CORE_ISA.items():
        isa, _core = catalogue.CHIPS[chip]
        others = [each for each in isa.split(" + ") if each != half]
        assert others, (chip, isa, half)
        for other in others:
            cores = {core for name, (string, core) in catalogue.CHIPS.items()
                     if name != chip and string == other}
            assert cores, (f"no other chip in CHIPS carries {other!r}, so "
                           f"nothing says which core would run {chip}'s other half")
            built = sorted(cores & set(build_core.cores()))
            assert not built, (
                f"core {built} now exists for {chip}'s other half {other!r}, "
                f"but the boards table still says 'The rest has no core.': "
                f"update that sentence in webui/static/emulator.js and "
                f"rules/board-claims.md section 14")


def test_a_core_row_names_only_the_isas_of_the_boards_waiting_on_it(tmp_path, monkeypatch):
    """OH-210. `isas` was taken from every board on the core, runnable ones
    included, so a running RP2350 put its string in the row of an ESP32-C3
    that waits. Here the RP2350 is described and the core built, so it runs;
    only the ESP32-C3 is waiting, and only its set may be named.
    """
    lib = tmp_path / "lib"
    lib.mkdir()
    monkeypatch.setattr(build_core, "LIB_DIR", lib)
    build_core.library_path("riscv32").write_bytes(b"")
    boards = tmp_path / "boards"
    boards.mkdir()
    (boards / "XIAO-RP2350-DIP.json").write_text("{}", encoding="utf-8")
    (boards / "XIAO-ESP32-C3-DIP.json").write_text("{}", encoding="utf-8")
    (boards / "rp2350.py").write_text("", encoding="utf-8")
    running, = [b for b in catalogue.catalogue(boards) if b.chip == "RP2350"]
    assert running.runnable
    row, = catalogue.missing_cores(boards)
    assert row["boards"] == ["XIAO-ESP32-C3-DIP"], row
    assert row["isas"] == ["RV32IMC"], row


@pytest.mark.usefixtures("built_cores")
def test_the_cortexm0_row_left_the_backlog_when_the_samd21_was_described():
    """`cortexm0` used to sit in this backlog, because SAMD21 had no board
    description -- a different job from writing an instruction set, and the
    reason `missing_cores` reports `exists` at all. Writing
    `webui/boards/samd21.py` on 2026-08-25 emptied that row, because both of
    the chips over this core are now described.

    **Only that is asserted here, and the narrowness was learned the hard
    way.** The first version of this test also claimed every *remaining* row
    needs a core written -- true when it was typed, and false within the hour,
    because another session added `core/riscv32/` and its row began reporting
    `exists: True`. That is the same mistake as the test this one replaced:
    pinning a fact about the tree that somebody else's work invalidates. The
    claim below is about this ticket's own change and nothing else.
    """
    assert "cortexm0" not in {row["core"] for row in catalogue.missing_cores()}


def test_the_backlog_still_distinguishes_a_missing_description_from_a_missing_core(tmp_path):
    """The `exists` field the test above now sees only as False.

    Both halves have to keep working, and the true half has no example left in
    the tree, so it gets a built one -- a SAMD21 board in a directory with no
    description module beside it. Without this, `exists` could be hardcoded to
    False and the suite would not notice.
    """
    (tmp_path / "XIAO-SAMD21-DIP.json").write_text("{}", encoding="utf-8")
    row, = catalogue.missing_cores(tmp_path)
    assert row["core"] == "cortexm0"
    assert row["exists"] is True
    assert row["boards"] == ["XIAO-SAMD21-DIP"]


def test_the_backlog_is_ordered_by_how_many_boards_each_would_unlock():
    """The only ordering this backlog has that is not a guess."""
    counts = [len(row["boards"]) for row in catalogue.missing_cores()]
    assert counts == sorted(counts, reverse=True)


def test_the_runnable_boards_are_absent_from_the_backlog():
    waiting = {n for row in catalogue.missing_cores() for n in row["boards"]}
    for board in catalogue.catalogue():
        if board.runnable:
            assert board.name not in waiting


def test_xtensa_records_that_it_has_no_independent_oracle():
    """The reason three boards are not worth a core: QEMU-xtensa and
    binutils-xtensa share the same Tensilica archive, so agreement between
    them proves nothing."""
    row = next(r for r in catalogue.missing_cores() if r["core"] == "xtensa")
    assert "NONE" in row["oracle"]


# --- runnable is not the same claim as "firmware has run" -------------------


@pytest.mark.usefixtures("built_cores")
def test_running_firmware_is_a_separate_claim_from_being_runnable():
    """The badge said RUNS FIRMWARE for anything with a built core and a
    description. An empty `samd21.py` would have earned it."""
    for board in catalogue.catalogue():
        if board.firmware_verified:
            assert board.runnable, "cannot have run without the parts existing"


def test_only_the_board_a_real_image_ran_on_claims_to_have_run_one():
    """Pinned, so that adding a chip is a decision rather than a diff.

    This is deliberately the *second* layer. `tools/check_board_claims.py`
    already checks an entry is well-formed -- a real test, naming a real image,
    reading and stepping it. A well-formed entry can still be a wrong one, and
    editing a test whose name says what it protects is what makes adding one
    deliberate.

    SAMD21 joined RP2040 on 2026-08-25. Not because its core was already built
    -- that is the argument this pin exists to refuse, and it would have let an
    empty `samd21.py` in -- but because `tests/cortexm0/test_samd21_blink.py`
    watches a real compiled image toggle PA17.

    ATmega328P joined them the same day, under OH-52, and the argument it had
    to survive was subtler. A blink test already existed --
    `tests/avr/test_blink.py`, watching PB5 through the ABI -- and citing it
    would have been the mistake, because this table makes a claim about a
    *board* and that file never mentions one. The evidence is
    `tests/avr/test_uno_board.py`, where `api.load_firmware("Arduino Uno", ...)`
    is what runs.

    ESP32-C3 joined on 2026-08-25 under OH-48 and unlocked three boards at once
    rather than one. The argument it had to survive is the same:
    `tests/riscv32/test_rvc.py` already ran the same image and would have been
    the wrong evidence, because it drives the ABI directly and so proves the
    compressed decoder rather than the board.

    ESP32-C6 joined on 2026-08-25 under OH-57, and it is the first entry whose
    tempting wrong argument is *the previous entry*. The core was built, the C3
    board worked, and the two parts share an instruction set -- so a C6 looked
    proven before anything had run on it. It is here because
    `tests/riscv32/test_esp32c6_board.py` loads its own image at its own GPIO
    base and watches GPIO8 move; the C3's image faults on this board at its
    first store.

    ESP32-C5 joined on 2026-08-31 under OH-147, and it waited the longest
    on purpose: it was described on 2026-08-25 and this paragraph spent six
    days saying it was deliberately NOT here, because its ISA is
    `RV32IMAC + Zcb/Zcmp/Zcmt` and the core implemented none of the three
    Zc groups. The argument it had to survive is that OH-146 giving the
    core those groups was still not the evidence -- bits are not a watched
    image. It is here because `tests/riscv32/test_esp32c5_board.py` loads
    `c5blink`, an image that frames its delay with cm.push/cm.popret,
    counts through c.not and calls through cm.jalt and JVT, and watches
    GPIO8 toggle with a steady period -- so what was watched is the part's
    own instruction set, not the subset every sibling already proves.

    RP2350 joined under OH-157, and the argument it had to survive is that
    its RISC-V core was built and three RISC-V chips already ran: none of
    that is an RP2350 image. It is here because
    `tests/webui/test_xiao_rp2350_board.py` loads its own `blink.bin` --
    SIO at offsets the RP2040 does not use, and a pad isolation latch the
    RP2040 does not have -- onto the XIAO by name and watches the pad the
    board file gives `D3`'s GPIO alternate. It is evidence for the Hazard3
    half only; the Cortex-M33 half is OH-36's.

    nRF52840 joined on 2026-11-05 under OH-64, and the argument it had to
    survive is that two Cortex-M0+ chips already ran here and the M4 runs
    every Thumb-16 encoding they do. That is the M0+'s instruction set, not
    the M4's: an Armv6-M image never reaches a wide encoding, an IT block or
    the M4's flag rules for them, which are what OH-64 built and what Unicorn
    and icicle were made to agree on first. It is here because
    `tests/webui/test_nrf52840_board.py` loads its own `blink.bin` -- built
    for Armv7E-M, walking a table so the compiler reaches for wide loads and
    a `bl` -- onto each XIAO by name and watches P0.26, P0.30 and P0.06 take
    turns, through `PIN_CNF` as Nordic's own HAL writes it. It is evidence
    for the integer core only: the FPU is refused, and no vendor SDK image
    has run.
    """
    proven = {b.chip for b in catalogue.catalogue() if b.firmware_verified}
    assert proven == {"RP2040", "SAMD21", "ATmega328P", "ESP32-C3",
                      "ESP32-C6", "ESP32-C5", "RP2350", "nRF52840"}


def test_only_the_manifest_board_its_own_image_ran_on_holds_its_own_evidence():
    """§3's pin, for the per-board register (rules/board-claims.md §7).

    The Adafruit Feather ESP32-C6 joined on 2026-09-29 under OH-179. Its chip
    was already in `FIRMWARE_VERIFIED`, and that was not the argument: the
    XIAO's image has the XIAO's pins. It is here because
    `tests/webui/test_feather_esp32c6_board.py` compiles a sketch for it
    against its own variant and watches the GPIO that variant calls `SDA`
    move on the pad its board file labels `SDA`. The SparkFun Thing Plus
    ESP32-C6 and the QT Py ESP32-C3 joined under OH-185, once their own
    tables compiled here, each with its own test of the same shape. The
    SparkFun Pro Micro ESP32-C3 and Qwiic Pocket ESP32-C6 joined under
    OH-188, each watching `MOSI` for the reasons board-claims §10 gives. The
    Adafruit KB2040 and the PCBCUPID Glyph Mini RP2040 joined under OH-196,
    with no recipe to compile a sketch: each runs the chip's bare-metal blink
    built against its own variant, as board-claims §11 decides. The
    PCBCUPID Glyph C3 and C6 and the Olimex ESP32-C3-DevKit-Lipo joined
    under OH-194, each watching `LED_BUILTIN`, and the SparkFun Thing Plus
    ESP32-C5, watching `MOSI` (§13). The Olimex ESP32-C6-EVB joined under
    OH-198, read from a KiCad 5 board file and watching `LED_BUILTIN` (§13).
    """
    from tools import board_manifest

    rows = {r.board for r in board_manifest.ROWS}
    proven = {b.name for b in catalogue.catalogue() if b.firmware_verified and b.name in rows}
    assert proven == {"Adafruit Feather ESP32-C6", "SparkFun Thing Plus ESP32-C6",
                      "Adafruit QT Py ESP32-C3", "SparkFun Pro Micro ESP32-C3",
                      "SparkFun Qwiic Pocket ESP32-C6", "Adafruit KB2040",
                      "PCBCUPID Glyph Mini RP2040", "PCBCUPID Glyph C3",
                      "PCBCUPID Glyph C6", "Olimex ESP32-C3-DevKit-Lipo",
                      "SparkFun Thing Plus ESP32-C5", "Olimex ESP32-C6-EVB"}
    assert set(catalogue.BOARD_FIRMWARE_VERIFIED) == proven


def test_every_firmware_claim_names_a_test_that_exists():
    """The claim is tied to a file so it cannot be asserted into being."""
    repo = pathlib.Path(__file__).resolve().parents[2]
    for chip, evidence in {**catalogue.FIRMWARE_VERIFIED,
                           **catalogue.BOARD_FIRMWARE_VERIFIED}.items():
        assert (repo / evidence).is_file(), f"{chip} cites a missing {evidence}"


def test_the_firmware_evidence_actually_runs_an_image():
    """Naming any file would satisfy the check above. Each named one has to be
    a test that loads a compiled image and steps it.

    Looped over every entry rather than spelling out RP2040, which is what it
    did while RP2040 was the only one. A check written around a single key
    stops checking the moment a second key arrives -- and it arrives at exactly
    the moment the check matters most, since a new claim is the one nobody has
    read yet.
    """
    repo = pathlib.Path(__file__).resolve().parents[2]
    for chip, evidence in {**catalogue.FIRMWARE_VERIFIED,
                           **catalogue.BOARD_FIRMWARE_VERIFIED}.items():
        text = (repo / evidence).read_text(encoding="utf-8")
        images = [
            line for line in text.splitlines()
            if any(suffix in line for suffix in (".bin", ".elf", ".hex", ".uf2"))
        ]
        assert images, f"{chip}: {evidence} names no compiled image"
        assert ".read_bytes()" in text, f"{chip}: {evidence} never reads one off disk"
        # `.step(` and not `cpu.step()`. The stricter spelling was a spelling
        # rather than a rule, and it disagreed with the checker this test
        # shadows: `tools/check_board_claims.py` collects call *names* with
        # `ast`, so `session.step()` satisfies it. It has to, because the
        # ATmega328P evidence drives a board through `webui/api.py` rather than
        # a core through its ABI -- which is the stronger claim of the two, and
        # would have been refused here for naming its variable differently.
        assert ".step(" in text, f"{chip}: {evidence} never executes it"


# --- the description convention --------------------------------------------


def test_a_chip_is_described_when_a_module_of_that_name_exists():
    """`rp2040.py` describing an RP2040 is a convention rather than a registry,
    so adding a chip is adding one file."""
    assert "RP2040" in catalogue.described_chips()


def test_the_catalogue_module_is_not_mistaken_for_a_board_description():
    assert "CATALOGUE" not in catalogue.described_chips()
    assert "__INIT__" not in catalogue.described_chips()


def test_board_names_come_from_the_files_rather_than_a_list(tmp_path):
    (tmp_path / "Some-Board.json").write_text("{}", encoding="utf-8")
    (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")
    assert catalogue.board_names(tmp_path) == ["Some-Board"]


def test_the_json_a_ui_receives_carries_all_three_facts_separately():
    payload = catalogue.catalogue()[0].as_json()
    for key in ("chip", "isa", "core_exists", "core_built", "described", "runnable"):
        assert key in payload, f"the UI cannot distinguish without {key}"


def test_the_boards_directory_is_where_this_looks(tmp_path):
    assert catalogue.BOARDS_DIR == pathlib.Path(catalogue.__file__).resolve().parent


# --- the copy the UI shows --------------------------------------------------


def test_the_targets_copy_does_not_still_claim_formats_one_to_four():
    """A guard on prose, because prose is what goes stale.

    The panel said "implements Thumb formats 1-4 only" and stayed saying it
    after formats 5-19 landed -- true when written, wrong within the day, and
    invisible to every test in the suite. Caught by looking at the rendered
    page, which is why this now has a test.
    """
    page = (pathlib.Path(__file__).resolve().parents[2]
            / "webui" / "static" / "emulator.html").read_text(encoding="utf-8")
    assert "formats 1–4 only" not in page
    assert "not</em> enough to run a board" not in page


def test_the_targets_copy_does_not_claim_every_chip_lacks_a_core():
    """Two chips have one now: RP2040 and SAMD21 share cortexm0."""
    page = (pathlib.Path(__file__).resolve().parents[2]
            / "webui" / "static" / "emulator.html").read_text(encoding="utf-8")
    assert "Every chip in the tables below has no core directory at all" not in page


# --- the route the UI actually calls ----------------------------------------
#
# There was none of this, and the gap cost exactly what it was always going to.
# `missing_cores` changed from a dict to a list, `emulator_server` kept calling
# `.items()`, 340 tests passed, and the Boards view rendered empty with an
# ERR_EMPTY_RESPONSE in the console. Nothing between the catalogue and the
# browser was under test.


def test_the_boards_route_answers_without_raising():
    from webui import emulator_server

    payload = emulator_server.handle_api(
        None, "/api/boards", {}, {}
    )
    assert payload["boards"] and payload["waiting"]


def test_the_boards_route_is_json_serialisable():
    """The handler's answer goes through `json.dumps` in the server. A value
    that is not serialisable is a 500 the tests never see."""
    import json

    from webui import emulator_server

    payload = emulator_server.handle_api(
        None, "/api/boards", {}, {}
    )
    json.dumps(payload)


def test_the_boards_route_carries_what_the_ui_reads():
    """Named field by field, because the UI reads them by name and a rename
    here renders an empty table rather than an error."""
    from webui import emulator_server

    payload = emulator_server.handle_api(
        None, "/api/boards", {}, {}
    )
    board = payload["boards"][0]
    for key in ("name", "chip", "isa", "core_isa", "core", "core_exists", "core_built",
                "described", "runnable", "firmware_verified"):
        assert key in board, f"emulator.js reads board.{key}"
    row = payload["waiting"][0]
    for key in ("core", "boards", "exists", "oracle"):
        assert key in row, f"emulator.js reads group.{key}"
    assert "firmware_evidence" in board, (
        "emulator.js names the test behind each claim in the evidence sentence"
    )


#: Runs the real `emulator.js` against a fake page whose `/api/boards` is the
#: server's own answer, and prints, per board, the text of the instruction-set
#: cell. Nothing is stubbed but the DOM: `replaceChildren` and `append` keep
#: what they are given, and every other method is a no-op.
BOARDS_TABLE_PROBE = """
const vm = require("node:vm");
const fs = require("node:fs");
const [source, answer] = process.argv.slice(2).map((f) => fs.readFileSync(f, "utf8"));
class Element {
  constructor() {
    this.textContent = ""; this.value = ""; this.title = ""; this.className = "";
    this.disabled = false; this.files = []; this.dataset = {}; this.style = {};
    this.children = [];
    this.classList = { add() {}, remove() {}, toggle() {} };
  }
  append(...nodes) { this.children.push(...nodes); }
  replaceChildren(...nodes) { this.children = nodes; }
  addEventListener() {} setAttribute() {} appendChild() {} focus() {}
  querySelector() { return null; }
}
const text = (node) => typeof node === "string" ? node
  : node.textContent + node.children.map(text).join("");
const elements = new Map();
const document = {
  body: new Element(), documentElement: new Element(),
  getElementById(id) {
    if (!elements.has(id)) elements.set(id, new Element());
    return elements.get(id);
  },
  createElement: () => new Element(),
  createDocumentFragment: () => new Element(),
  addEventListener() {},
};
document.body.dataset.view = "emulator";
const reply = (body) => ({ ok: true, status: 200, json: async () => body });
const fetch = async (path) => path === "/api/boards" ? reply(JSON.parse(answer))
  : { ok: false, status: 404, json: async () => ({ error: "unrouted " + path }) };
const window = { matchMedia: () => ({ matches: false }) };
vm.runInNewContext(source, { document, window, fetch, console, setTimeout,
  clearTimeout, performance, localStorage: { getItem: () => null, setItem() {} } });
// Polled, not slept: fillBoards awaits a fetch, and a fixed wait is a flake on
// a loaded machine. The deadline fails by name rather than printing nothing.
const table = document.getElementById("boards-rows");
const deadline = Date.now() + 5000;
const wait = setInterval(() => {
  if (table.children.length) {
    clearInterval(wait);
    console.log(JSON.stringify(table.children.map((row) => [
      row.children[0].textContent, text(row.children[2])])));
  } else if (Date.now() > deadline) {
    clearInterval(wait);
    console.error("emulator.js never filled #boards-rows within 5 s");
    process.exit(1);
  }
}, 10);
"""


def test_the_boards_table_says_which_half_of_the_isa_runs(tmp_path):
    """OH-210 item 1. The RP2350's ISA cell read "Armv8-M (Cortex-M33) + RV32
    (Hazard3)" beside RUNS FIRMWARE, and only the core column said which half
    runs. Runs the real `emulator.js` under node on the server's own answer;
    a grep for the sentence would pass with it written in the wrong cell.

    A board whose core runs the whole string gets the string and nothing more.
    """
    import json
    import shutil
    import subprocess

    from webui import emulator_server

    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not installed, so the boards table is unchecked")

    static = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static"
    payload = emulator_server.handle_api(None, "/api/boards", {}, {})
    (tmp_path / "answer.json").write_text(json.dumps(payload), encoding="utf-8")
    (tmp_path / "probe.js").write_text(BOARDS_TABLE_PROBE, encoding="utf-8")
    done = subprocess.run(
        [node, str(tmp_path / "probe.js"), str(static / "emulator.js"),
         str(tmp_path / "answer.json")],
        capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    cells = dict(json.loads(done.stdout.strip().splitlines()[-1]))

    boards = {b["name"]: b for b in payload["boards"]}
    assert set(cells) == set(boards), (sorted(cells), sorted(boards))
    split = [name for name, b in boards.items() if b["core_isa"] != b["isa"]]
    assert any(boards[name]["chip"] == "RP2350" for name in split), (
        f"no RP2350 board has a core_isa narrower than its isa: {split}")
    for name, board in boards.items():
        cell = cells[name]
        if name in split:
            assert cell.startswith(board["isa"]), (name, cell)
            assert (f"Only {board['core_isa']} runs here, on core "
                    f"{board['core']}. The rest has no core.") in cell, (name, cell)
        else:
            assert cell == board["isa"], (name, cell, board["isa"])


def test_every_element_the_script_fills_exists_in_the_page():
    """`$("some-id")` in the script, `id="some-id"` in the page.

    The seam between the two is where this repository has twice shipped a panel
    a green suite said was fine -- §3.8 of the 2026-08-25 handoff, where a
    dict-to-list change left the Boards view blank while 340 tests passed.
    Nothing between the script and the markup was checked, and nothing here
    checks it except this.

    Written as a sweep rather than a list of the ids that exist today, so it
    covers the next one somebody adds without being edited.
    """
    static = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static"
    script = (static / "emulator.js").read_text(encoding="utf-8")
    page = (static / "emulator.html").read_text(encoding="utf-8")

    wanted = set(re.findall(r"""\$\(["']([\w-]+)["']\)""", script))
    assert wanted, "found no $(\"id\") calls; the pattern above has gone stale"
    present = set(re.findall(r"""\bid=["']([\w-]+)["']""", page))
    missing = sorted(wanted - present)
    assert not missing, (
        f"emulator.js fills elements the page does not have: {missing}. "
        f"replaceChildren on null throws, and the panel renders empty."
    )


def test_the_two_lists_of_non_boards_agree():
    """`catalogue.NOT_A_BOARD` and `contract.NOT_A_BOARD` are the same fact
    written twice, because `contract` imports `catalogue` and the reverse
    import would not resolve.

    Two copies of one list is the arrangement that rots quietly, so this pins
    them -- and a helper added to `webui/boards/` fails here until both know
    about it, rather than surfacing as a phantom chip in `described_chips()`
    the way `contract` itself did.
    """
    from webui.boards import contract

    assert catalogue.NOT_A_BOARD == contract.NOT_A_BOARD


def test_the_stm32c5_is_a_cortex_m33_part_and_not_an_unknown_one():
    """**Pinned so the question is not re-opened from scratch.**

    This board was recorded as "unknown -- part not confirmed to exist" from
    2026-08-24, which was an honest report of a search and not a fact about
    silicon: nobody could place "STM32C5" among ST's families. OH-65 checked
    again and it is real — ST announced it in March 2026, a Cortex-M33 part
    positioned as a faster low-cost sibling to the Cortex-M0+ STM32C0.

    The corroboration that carries the weight is not a wiki. It is that
    Seeed's own KiCad library ships `XIAO-STM32C5-SMD.kicad_mod` in a commit
    dated 2026-07-15, four months after the announcement, from the vendor who
    would be building the board. A vendor does not draw a footprint for a part
    that does not exist.

    So the board is no longer blocked on identification. It is blocked on
    OH-36's oracle, exactly like the other Cortex-M33 boards; the test below
    counts them.
    """
    isa, core = catalogue.CHIPS["STM32C5"]
    assert core == "cortexm33", "the part is identified; do not put it back to unknown"
    assert "Cortex-M33" in isa


def test_the_cortex_m33_boards_are_seven_and_wait_on_one_oracle():
    """Counted rather than listed, so adding an Armv8-M board moves it.

    The number is worth asserting because it is the size of a single blocked
    ticket: the boards none of which can run until OH-36 has something to
    check a core against. It was nine until OH-157 moved the two XIAO
    RP2350s to their Hazard3 half, which is the ticket's own prediction --
    "seven boards rather than nine" -- held.
    """
    waiting = [b for b in catalogue.catalogue() if b.core == "cortexm33"]
    assert len(waiting) == 7, sorted(b.name for b in waiting)
    assert not any(b.runnable for b in waiting), "one claims to run without a core"
    assert not any(b.chip == "RP2350" for b in waiting)


@pytest.mark.usefixtures("built_cores")
def test_the_rp2350_runs_on_its_hazard3_half_and_says_its_m33_half_does_not():
    """OH-157's done-when, held: both XIAO RP2350s runnable and verified on
    `riscv32`, the chip's ISA still naming both halves because the silicon
    has both, and the board module saying plainly which half is not modelled
    and where that work lives."""
    from webui.boards import rp2350

    isa, core = catalogue.CHIPS["RP2350"]
    assert core == "riscv32"
    assert "Cortex-M33" in isa and "Hazard3" in isa, isa
    boards = {b.name: b for b in catalogue.catalogue() if b.chip == "RP2350"}
    assert set(boards) == {"XIAO-RP2350-DIP", "XIAO-RP2350-SMD"}
    assert all(b.runnable and b.firmware_verified for b in boards.values()), boards
    assert "**The Cortex-M33 half is not modelled.**" in rp2350.__doc__
    assert "that is OH-36" in rp2350.__doc__


def test_every_board_states_whether_a_sketch_can_be_built_for_it():
    """**The picker offered Build on all 26 boards and 9 runnable ones
    400ed only after the attempt** (OH-140). `buildable` rides /api/boards
    -- stated at the route because `compile` imports the catalogue and
    layering points one way -- and the Uno and the SAMD21s are the boards
    with recipes today, which the recipe table itself says."""
    from tools import board_manifest
    from webui import compile as compile_service
    from webui import emulator_server
    payload = emulator_server.handle_api(None, "/api/boards", {}, {})
    # A row in tools/board_manifest.py is buildable only against its own
    # variant (OH-179), which `test_a_manifest_board_is_buildable_exactly_
    # where_its_own_table_compiles` holds; every other board by its chip.
    rows = {row.board for row in board_manifest.ROWS}
    for entry in payload["boards"]:
        assert isinstance(entry["buildable"], bool), entry["board" if "board" in entry else "name"]
        assert entry["name"] in rows or entry["buildable"] == (
            entry["chip"] in compile_service.RECIPES
        ), entry["name"]
    by_name = {entry["name"]: entry for entry in payload["boards"]}
    assert by_name["Arduino Uno"]["buildable"] is True
    assert by_name["SparkFun Thing Plus ESP32-C6"]["buildable"] is True
    assert by_name["XIAO-RP2040-DIP"]["buildable"] is False, (
        "the RP2040 has no recipe yet; if one landed, update this and OH-140"
    )


@pytest.mark.usefixtures("built_cores")
def test_the_board_listing_is_answered_while_the_session_lock_is_held(monkeypatch):
    """`/api/boards` asks `recipe_for` of every board, which runs a compiler
    for a manifest board's table (OH-183), and touches no session state: it
    is answered without the lock, so a listing never stalls a step.

    **The property is that the handler never asks for the lock**, and that is
    what is watched (OH-166): the handler's `lock` is swapped for a wrapper
    that records the ask and delegates to a real lock this test holds. A
    handler that asks fails the test at once, naming that; one that does not
    is waited for as long as the listing is allowed to compile, so machine
    speed cannot fail it. The first version asked for the reply inside 10 s,
    and the listing, which runs a compiler, takes 4-6 s alone here."""
    import json
    import threading
    import time
    import urllib.request

    from tools import board_manifest
    from webui import compile as compile_service
    from webui import emulator_server

    asked = threading.Event()

    class Recording:
        def __init__(self, real):
            self.real = real

        def acquire(self, *args, **kwargs):
            asked.set()
            return self.real.acquire(*args, **kwargs)

        def release(self):
            self.real.release()

        def __enter__(self):
            asked.set()
            return self.real.__enter__()

        def __exit__(self, *exc):
            return self.real.__exit__(*exc)

    # A manifest row's table is checked by `compile.compiled_gaps`, which
    # runs g++ and then gcc (webui/compile.py ~741-755), and `_syntax_errors`
    # gives each run its own `TIMEOUT_SECONDS`; the rows are checked one
    # after another. Plus a margin for the rest of the listing.
    runs_per_row = 2
    bound = (compile_service.TIMEOUT_SECONDS * runs_per_row
             * len(board_manifest.ROWS) + 30)

    compile_service._ASKED.clear()
    server = emulator_server.build_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    real = threading.Lock()
    monkeypatch.setattr(server.RequestHandlerClass, "lock", Recording(real))
    real.acquire()
    outcome: dict[str, object] = {}
    replied = threading.Event()

    def ask() -> None:
        host, port = server.server_address[:2]
        try:
            with urllib.request.urlopen(f"http://{host}:{port}/api/boards",
                                        timeout=bound) as reply:
                outcome["names"] = {
                    entry["name"] for entry in json.loads(reply.read())["boards"]}
        except Exception as exc:  # reported below, with the request that raised it
            outcome["error"] = exc
        replied.set()

    asker = threading.Thread(target=ask, daemon=True)
    try:
        asker.start()
        give_up = time.monotonic() + bound
        while not (asked.is_set() or replied.is_set()):
            assert time.monotonic() < give_up, (
                f"/api/boards neither replied nor asked for the session lock "
                f"in {bound} s (compile.TIMEOUT_SECONDS {compile_service.TIMEOUT_SECONDS}"
                f" x {runs_per_row} runs x {len(board_manifest.ROWS)} manifest rows + 30 s)")
            time.sleep(0.01)
        assert not asked.is_set(), (
            "the /api/boards handler asked for the session lock, which this "
            "test holds: a listing would stall behind every step")
        assert "error" not in outcome, (
            f"/api/boards raised {outcome['error']!r} while the lock was held")
    finally:
        real.release()
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
        # `asker` is a daemon and is not joined: on a regression its handler
        # is let go by the release above and compiles for seconds, which
        # failing fast should not wait for.
    names = outcome["names"]
    assert "Adafruit Feather ESP32-C6" in names, sorted(names)


def test_one_boards_compiler_failing_to_run_is_that_boards_refusal_only(monkeypatch):
    """An `OSError` running a manifest board's compiler turns that board's
    Build off and leaves the listing, and every other board, standing."""
    from webui import compile as compile_service
    from webui import emulator_server
    table = (compile_service.BOARD_SUPPORT / "arduino-esp32" / "variants"
             / "adafruit_feather_esp32c6" / "pins_arduino.h")
    if not table.is_file():
        pytest.skip(f"SKIPPED: no {table}; python tools/import_pindefs.py --fetch")
    try:
        compile_service.toolchain_root(compile_service.RECIPES["ESP32-C6"])
    except compile_service.ToolchainMissing as exc:
        pytest.skip(str(exc))

    def denied(command, deadline):
        raise PermissionError(f"access denied running {command[0]}")

    monkeypatch.setattr(compile_service, "_ASKED", {})
    monkeypatch.setattr(compile_service, "_run", denied)
    payload = emulator_server.handle_api(None, "/api/boards", {}, {})
    by_name = {entry["name"]: entry["buildable"] for entry in payload["boards"]}
    assert by_name["Adafruit Feather ESP32-C6"] is False
    assert by_name["XIAO-ESP32-C6-DIP"] is True


def test_a_manifest_board_is_buildable_exactly_where_its_own_table_compiles(
        tmp_path, monkeypatch):
    """The route asks `recipe_for`, so a row's Build button is on where its
    own variant builds and off where it is refused (OH-179). Since OH-185
    all three ESP32 rows are on; with the Thing Plus's table copied under a
    `tmp_path` root, the capability it uses renamed to one no header here
    defines, its Build is off and the other two stay on."""
    from tools import board_manifest
    from webui import compile as compile_service
    from webui import emulator_server
    pilot = "SparkFun Thing Plus ESP32-C6"
    tables = {}
    for board in (pilot, "Adafruit Feather ESP32-C6", "Adafruit QT Py ESP32-C3"):
        row = board_manifest.row(board)
        table = pathlib.Path(row.package, "variants", row.variant, "pins_arduino.h")
        tables[board] = table
        if not (compile_service.BOARD_SUPPORT / table).is_file():
            pytest.skip(f"SKIPPED: no {table}; python tools/import_pindefs.py --fetch")

    def buildable() -> dict[str, bool]:
        payload = emulator_server.handle_api(None, "/api/boards", {}, {})
        return {entry["name"]: entry["buildable"] for entry in payload["boards"]
                if entry["name"] in tables}

    assert buildable() == dict.fromkeys(tables, True)
    for board, table in tables.items():
        text = (compile_service.BOARD_SUPPORT / table).read_text(encoding="utf-8")
        if board == pilot:
            assert "SOC_GPIO_PIN_COUNT" in text
            text = text.replace("SOC_GPIO_PIN_COUNT", "NOT_IN_ANY_HEADER")
        (tmp_path / table).parent.mkdir(parents=True)
        (tmp_path / table).write_text(text, encoding="utf-8")
    monkeypatch.setattr(compile_service, "BOARD_SUPPORT", tmp_path)
    assert buildable() == {**dict.fromkeys(tables, True), pilot: False}
