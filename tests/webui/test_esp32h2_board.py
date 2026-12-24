# OpenHardware - the ESP32-H2, on the real RV32 core.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# Every address, bit and reset here is a literal, from ESP-IDF v5.5's
# `components/soc/esp32h2` headers and the H2 technical reference v1.2, and none
# is taken from the modules under test. That is the point: the shared behaviour
# is held to the C6 in `test_esp32_riscv.py`, and a C6 number left in it would
# pass there and fail here.
#
# No compiled image runs in this file. The instructions are encoded by hand, so
# the chip has no `FIRMWARE_VERIFIED` row (`rules/board-claims.md`).
from __future__ import annotations

import pytest

from tests.riscv32 import encode as e
from webui.boards import catalogue, contract, esp32h2

GPIO, IO_MUX, PCR = 0x60091000, 0x60090000, 0x60096000
UART, I2C, SYSTIMER, SARADC = 0x60000000, 0x60004000, 0x6000B000, 0x6000E000
FLASH, SRAM = 0x42000000, 0x40800000

#: Table 6.13-1: the chip's pads. GPIO6, 7 and 15 to 21 have none.
PADS = [0, 1, 2, 3, 4, 5, 8, 9, 10, 11, 12, 13, 14, 22, 23, 24, 25, 26, 27]


def pad(gpio: int) -> int:
    return IO_MUX + 4 + 4 * gpio


@pytest.fixture
def cpu():
    abi = pytest.importorskip("core.riscv32.abi")
    with abi.Cpu() as cpu:
        esp32h2.install(cpu)
        yield cpu


def stores(*pairs: tuple[int, int]) -> list[int]:
    program: list[int] = []
    for address, value in pairs:
        for register, word in (("a4", address), ("a5", value)):
            high = ((word + 0x800) >> 12) & 0xFFFFF
            low = (word & 0xFFF) - (0x1000 if word & 0x800 else 0)
            program += [e.lui(register, high), e.addi(register, register, low)]
        program.append(e.sw("a5", "a4", 0))
    return program


def run(cpu, program: list[int]) -> list[int]:
    """The registers after every word of `program` has run from flash."""
    cpu.write_block(FLASH, b"".join(word.to_bytes(4, "little") for word in program))
    cpu.set_regs([0] * 32, FLASH)
    for _ in program:
        cpu.step()
    return cpu.get_regs().as_list()


def test_the_chip_is_listed_and_is_not_a_board():
    assert catalogue.CHIPS["ESP32-H2"] == ("RV32IMAC", "riscv32")
    assert "ESP32-H2" not in catalogue.FIRMWARE_VERIFIED
    for stem in ("esp32_riscv", "esp32h2_regs"):
        assert stem in catalogue.NOT_A_BOARD and stem in contract.NOT_A_BOARD
    assert "esp32h2" not in catalogue.NOT_A_BOARD
    assert esp32h2.SUPPLY["chip"] == "ESP32-H2"


def test_the_chip_has_its_own_pads():
    assert sorted(esp32h2.PADS) == PADS


def test_flash_and_sram_are_where_this_chip_has_them(cpu):
    """16 MiB of flash window (TRM 4.3.3.1; `SOC_IROM_HIGH` 0x43000000) and
    320 KiB of SRAM (`SOC_IRAM_HIGH` 0x40850000), where a C6 has 512."""
    abi = pytest.importorskip("core.riscv32.abi")
    for first, end in ((FLASH, 0x43000000), (SRAM, 0x40850000)):
        cpu.read_word(first), cpu.read_word(end - 4)
        for outside in (first - 4, end):
            with pytest.raises(abi.MemoryFault):
                cpu.read_word(outside)


def test_a_program_sets_a_pin_and_prints_a_byte(cpu):
    run(cpu, stores((GPIO + 0x24, 1 << 8), (GPIO + 0x08, 1 << 8), (UART, ord("H"))))
    assert cpu.read_word(GPIO + 0x20) == 1 << 8, "GPIO_ENABLE"
    assert cpu.read_word(GPIO + 0x04) == 1 << 8, "GPIO_OUT"
    assert esp32h2.uart0_output(cpu) == b"H"
    assert cpu.read_word(UART + 0x88) == 0x03000000


def test_a_tick_of_the_timer_is_six_instructions(cpu):
    """96 MHz over the 16 MHz SYSTIMER. A C6's ten would read 30 here."""
    assert esp32h2.CHIP.cpu_hz == 96_000_000
    base = [e.lui("a4", SYSTIMER >> 12), e.lui("a5", 1 << 18)]
    ask = [e.sw("a5", "a4", 4)]
    read = [e.lw("a0", "a4", 0x44)]
    again = [*ask, e.lw("a1", "a4", 0x44), e.lw("a2", "a4", 4)]
    wait = [e.addi("x0", "x0", 0)] * 298
    regs = run(cpu, base + ask + read + wait + again)
    assert regs[11] - regs[10] == 300 // 6
    assert regs[12] & 1 << 29, "UNIT0_VALUE_VALID"
    assert cpu.read_word(SYSTIMER) == 0x46000000


def test_a_driven_pin_is_read_by_the_firmware(cpu):
    esp32h2.drive_pins(cpu, {22: True, 9: False})
    read = [e.lui("a4", GPIO >> 12), e.lw("a0", "a4", 0x3C)]
    # GPIO22 resets with its input off, and reads low until a program turns it on.
    assert not run(cpu, read)[10] & 1 << 22
    levels = run(cpu, stores((pad(22), 0x1200)) + read)[10]
    assert levels & 1 << 22
    assert not levels & 1 << 9
    assert levels & 1 << 23, "undriven, and pulled up at reset"
    assert not levels & 1 << 6, "no such pad"


def test_each_pad_resets_to_what_table_6_13_1_gives_it(cpu):
    """MCU_SEL [14:12], FUN_DRV [11:10], FUN_IE 9, FUN_WPU 8, FUN_WPD 7."""
    expected = {
        **dict.fromkeys((0, 1, 10, 11, 12, 13, 14, 22), 0x800),   # 0: ~20 mA alone
        **dict.fromkeys((2, 3, 5, 8, 25), 0xA00),                 # 1: input on
        4: 0xB00,                                                 # 1*: and a pull-up
        **dict.fromkeys((9, 23), 0xB00),                          # 3: the same two
        24: 0x900,                                                # 4: the pull-up alone
        26: 0xE00, 27: 0xE00,                                     # ~40 mA, input on
    }
    assert {gpio: cpu.read_word(pad(gpio)) & 0xF80 for gpio in PADS} == expected
    for gpio in (6, 7, 15, 21):
        assert not cpu.is_mapped(pad(gpio)), gpio


def test_two_pins_volts_reach_their_own_adc_channels(cpu):
    """GPIO1 is channel 0 and GPIO5 channel 4, where a C6 has 1 and 5."""
    assert esp32h2.CHIP.adc_channels == {1: 0, 2: 1, 3: 2, 4: 3, 5: 4}
    esp32h2.hold_volts(cpu, {1: 0.5, 5: 1.5})
    code = {}
    for channel in (0, 4):
        chosen = 1 << 31 | channel << 25 | 3 << 23
        regs = run(cpu, stores(
            (PCR + 0x84, 1 << 22), (SARADC + 0x4C, 1 << 31),
            (SARADC + 0x20, chosen), (SARADC + 0x20, chosen | 1 << 29),
        ) + [e.lui("a4", SARADC >> 12), e.lw("a0", "a4", 0x2C), e.lw("a1", "a4", 0x44)])
        code[channel] = regs[10] & 0xFFF
        assert regs[11] >> 31, "SARADC1_DONE"
    # V * 1/4 at 12 dB / 1.1 V * 4095: 465.3 and 1395.96.
    assert code == {0: 465, 4: 1396}


# ---- I2C -------------------------------------------------------------------

class Device:
    """An I2C part at 0x18: a register pointer, then two bytes read back."""

    address = 0x18

    def __init__(self) -> None:
        self.log: list[object] = []

    def start(self, read: bool) -> bool:
        self.log.append("start read" if read else "start write")
        return True

    def write(self, byte: int) -> bool:
        self.log.append(byte)
        return True

    def read(self) -> int:
        self.log.append("read")
        return 0xC0 + self.log.count("read")

    def stop(self) -> None:
        self.log.append("stop")


#: SDA on GPIO12 (signal 46) and SCL on GPIO22 (signal 45), out and back.
WIRED = [
    (pad(12), 0x1200), (pad(22), 0x1200),
    (GPIO + 0x554 + 4 * 12, 46), (GPIO + 0x554 + 4 * 22, 45),
    (GPIO + 0x20C, 0x80 | 12), (GPIO + 0x208, 0x80 | 22),
]

#: RSTART, WRITE 2 checking each ACK, RSTART, WRITE 1, READ 1 with an ACK,
#: READ 1 with a NACK, STOP; op_code [13:11], ack_value 10, ack_check_en 8.
TRANSFER = [
    (I2C + 0x04, 0x10), (I2C + 0x24, 0x3FFFF),
    (I2C + 0x1C, 0x30), (I2C + 0x1C, 0x05), (I2C + 0x1C, 0x31),
    (I2C + 0x58, 0x3000), (I2C + 0x5C, 0x0902), (I2C + 0x60, 0x3000),
    (I2C + 0x64, 0x0901), (I2C + 0x68, 0x1801), (I2C + 0x6C, 0x1C01),
    (I2C + 0x70, 0x1000), (I2C + 0x04, 0x30),
]


def test_a_register_is_read_over_i2c(cpu):
    part = Device()
    assert [cpu.read_word(GPIO + at) for at in (0x208, 0x20C)] == [0x38, 0x38], (
        "both lines read a constant high until a program routes them")
    esp32h2.hold_bus(cpu, ((12, 22, part),))
    regs = run(cpu, stores(*WIRED, *TRANSFER) + [
        e.lui("a4", I2C >> 12), e.lw("a0", "a4", 0x1C), e.lw("a1", "a4", 0x1C),
        e.lw("a2", "a4", 0x20), e.lw("a3", "a4", 0x70)])
    assert part.log == ["start write", 5, "start read", "read", "read", "stop"]
    assert regs[10:12] == [0xC1, 0xC2]
    assert regs[12] & 0x480 == 0x080, "TRANS_COMPLETE and no NACK"
    assert regs[13] >> 31, "COMD6 done"


def test_a_line_coming_back_from_an_absent_pad_is_refused(cpu):
    """GPIO6 on a C6 is a pad, so the check has to know this chip's."""
    abi = pytest.importorskip("core.riscv32.abi")
    esp32h2.hold_bus(cpu, ((12, 22, Device()),))
    with pytest.raises(abi.AbiError, match="returns from no pad"):
        run(cpu, stores(*WIRED, (GPIO + 0x20C, 0x80 | 6), *TRANSFER))


def test_a_pad_this_chip_does_not_have_is_refused_by_name(cpu):
    message = ("GPIO6 has no pad on an ESP32-H2; its pads are "
               + ", ".join(f"GPIO{gpio}" for gpio in PADS))
    before = [cpu.read_word(GPIO + 0x3C), cpu.read_word(pad(0))]
    for refused in (lambda: esp32h2.drive_pins(cpu, {0: True, 6: True}),
                    lambda: esp32h2.hold_volts(cpu, {1: 1.0, 6: 1.0}),
                    lambda: esp32h2.check_bus(((12, 6, Device()),)),
                    lambda: esp32h2.hold_bus(cpu, ((6, 22, Device()),))):
        with pytest.raises(ValueError) as refusal:
            refused()
        assert str(refusal.value) == message
    assert [cpu.read_word(GPIO + 0x3C), cpu.read_word(pad(0))] == before


def test_a_pad_a_peripheral_drives_has_no_known_level(cpu):
    run(cpu, stores((GPIO + 0x24, 1 << 8), (GPIO + 0x554 + 4 * 8, 45)))
    assert esp32h2.unrouted_level(cpu, 8) == "unknown"
    assert esp32h2.unrouted_level(cpu, 9) is None
