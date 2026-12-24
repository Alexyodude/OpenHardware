# OpenHardware - the shared ESP32 RISC-V behaviour, held to the hand-written C6.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
#
# `webui/boards/esp32c6.py` was written by hand and has watched compiled
# firmware run. `webui/boards/esp32_riscv.py` is given that chip's own facts
# here -- `esp32c6` itself as its register module -- and has to make the same
# calls and give the same answers. What these tests cannot see is a C6 fact
# that is wrong for an H2; `test_esp32h2_board.py` is for that.
from __future__ import annotations

import functools
import pathlib
import re

import pytest

from tests.riscv32 import encode as e
from webui.boards import esp32_riscv, esp32c6, esp32h2_regs

C6 = esp32_riscv.Esp32Riscv(
    name="ESP32-C6", isa=esp32c6.ISA, regs=esp32c6, sram_size=esp32c6.SRAM_SIZE,
    cpu_hz=esp32c6.CPU_HZ, pads=esp32c6.IO_MUX_PADS, adc_channels=esp32c6.ADC1_CHANNELS)

SDA, SCL = 22, 23


class Recorder:
    """A `Cpu` that writes down what it is told."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple, dict]] = []

    def __getattr__(self, name: str):
        def record(*args, **kwargs):
            # The I2C callback is each module's own function, so only its bus
            # is compared here; what it does is compared on a real core below.
            args = tuple(("callback", a.keywords["bus"])
                         if isinstance(a, functools.partial) else a for a in args)
            self.calls.append((name, args, kwargs))
        return record


def test_the_shared_module_installs_a_c6_by_the_same_calls():
    by_hand, shared = Recorder(), Recorder()
    esp32c6.install(by_hand)
    esp32_riscv.install(shared, C6)
    assert len(by_hand.calls) > 100
    for want, got in zip(by_hand.calls, shared.calls, strict=True):
        assert got == want


def test_pins_and_volts_reach_the_core_by_the_same_calls():
    by_hand, shared = Recorder(), Recorder()
    esp32c6.drive_pins(by_hand, {0: True, 9: False, 30: True})
    esp32c6.hold_volts(by_hand, {0: 0.4, 6: 3.3, 20: 1.0})
    esp32_riscv.drive_pins(shared, C6, {0: True, 9: False, 30: True})
    esp32_riscv.hold_volts(shared, C6, {0: 0.4, 6: 3.3, 20: 1.0})
    assert shared.calls == by_hand.calls


def test_every_register_fact_the_module_asks_for_is_in_both_chips():
    """The C6's are written by hand and the H2's generated, so a name missing
    from either is an AttributeError in a path no other test may reach."""
    source = pathlib.Path(esp32_riscv.__file__).read_text(encoding="utf-8")
    names = set(re.findall(r"\bregs\.([A-Z]\w+)", source))
    names |= {bit for bits in esp32_riscv.RESET_CODES.values() for bit in bits}
    assert len(names) > 50
    for regs in (esp32c6, esp32h2_regs):
        assert not sorted(name for name in names if not hasattr(regs, name)), regs


def test_a_clock_that_is_not_whole_instructions_to_a_tick_is_refused():
    for hz in (100_000_000, 0):
        with pytest.raises(ValueError, match=rf"{hz} Hz .* 16000000 Hz"):
            esp32_riscv.Esp32Riscv(
                name="X", isa="RV32IMAC", regs=esp32c6, sram_size=1, cpu_hz=hz,
                pads={}, adc_channels={})


# ---- two real cores --------------------------------------------------------

class Device:
    """An I2C part at 0x18 that acknowledges, answers 0xA0 and up, and keeps
    a log of what the controller asked of it."""

    address = 0x18

    def __init__(self) -> None:
        self.log: list[object] = []

    def start(self, read: bool) -> bool:
        self.log.append(("start", read))
        return True

    def write(self, byte: int) -> bool:
        self.log.append(("write", byte))
        return byte != 0xEE

    def read(self) -> int:
        self.log.append("read")
        return 0xA0 + self.log.count("read")

    def stop(self) -> None:
        self.log.append("stop")


def stores(*pairs: tuple[int, int]) -> list[int]:
    program: list[int] = []
    for address, value in pairs:
        for register, word in (("a4", address), ("a5", value)):
            high = ((word + 0x800) >> 12) & 0xFFFFF
            low = (word & 0xFFF) - (0x1000 if word & 0x800 else 0)
            program += [e.lui(register, high), e.addi(register, register, low)]
        program.append(e.sw("a5", "a4", 0))
    return program


def pad(gpio: int) -> int:
    return esp32c6.IO_MUX + esp32c6.IO_MUX_GPIO0 + 4 * gpio


def out_sel(gpio: int) -> int:
    return esp32c6.GPIO + esp32c6.GPIO_FUNC_OUT_SEL_CFG0 + 4 * gpio


def in_sel(signal: int) -> int:
    return esp32c6.GPIO + esp32c6.GPIO_FUNC_IN_SEL_CFG0 + 4 * signal


CTR = esp32c6.I2C + esp32c6.I2C_CTR
DATA = esp32c6.I2C + esp32c6.I2C_DATA
GATE = esp32c6.PCR + esp32c6.PCR_I2C_SCLK_CONF
RAISED = hex(esp32c6.I2C + esp32c6.I2C_INT_RAW)
MASTER, START = 0x10, 0x30

#: Both pads to the matrix with their inputs on, and each signal out and back.
WIRED = [(pad(SDA), 0x1200), (pad(SCL), 0x1200),
         (out_sel(SDA), 46), (out_sel(SCL), 45),
         (in_sel(46), 0x80 | SDA), (in_sel(45), 0x80 | SCL)]

RSTART, STOP, END = 6 << 11, 2 << 11, 4 << 11


def write(count: int, flags: int = 0x100) -> int:
    return 1 << 11 | flags | count


def read(count: int) -> int:
    return 3 << 11 | count


def transfer(commands: list[int], data: list[int]) -> list[tuple[int, int]]:
    return ([(CTR, MASTER), (esp32c6.I2C + esp32c6.I2C_INT_CLR, 0x3FFFF)]
            + [(DATA, byte) for byte in data]
            + [(esp32c6.I2C + esp32c6.I2C_COMD0 + 4 * n, word)
               for n, word in enumerate(commands)]
            + [(CTR, START)])


WRITE_THEN_READ = (transfer([RSTART, write(2), STOP], [0x30, 0x06])
                   + transfer([RSTART, write(1), read(1), read(2), STOP], [0x31]))
POINTER = transfer([RSTART, write(2), STOP], [0x30, 0x06])

#: name -> (stores, is there a device, what comes of it): the interrupts raised,
#: TRANS_COMPLETE 0x080 and NACK 0x400, or words of the refusal.
CASES: dict[str, tuple[list[tuple[int, int]], bool, int | str]] = {
    "write, then read": (WIRED + WRITE_THEN_READ, True, 0x080),
    "nobody there": (WIRED + POINTER, False, 0x480),
    "a data byte refused": (WIRED + transfer([RSTART, write(2), STOP], [0x30, 0xEE]),
                            True, 0x480),
    "a NACK expected": (WIRED + transfer([RSTART, write(1, 0x300), STOP], [0x32]),
                        True, 0x080),
    "the clock gated": ([(GATE, 0), *WIRED, *POINTER], True, 0),
    "slave mode": ([*WIRED, (CTR, 0x20)], True, "MS_MODE clear"),
    "not routed out": (POINTER, True, "no pad with OUT_SEL 46"),
    "out on two pads": ([*WIRED, (out_sel(2), 46), *POINTER], True, "pads GPIO2 and GPIO22"),
    "off the matrix": ([*WIRED, (pad(SDA), 0x200), *POINTER], True, "MCU_SEL is 0"),
    "back past the matrix": ([*WIRED, (in_sel(46), SDA), *POINTER], True,
                             "SIG_IN_SEL is clear"),
    "back from high": ([*WIRED, (in_sel(46), 0xB8), *POINTER], True, "constantly high"),
    "back from low": ([*WIRED, (in_sel(46), 0xBC), *POINTER], True, "constantly low"),
    "back from another": ([*WIRED, (in_sel(46), 0x85), *POINTER], True, "from GPIO5"),
    "back from no pad": ([*WIRED, (in_sel(46), 0x80 | 31), *POINTER], True, "from no pad"),
    "input off": ([*WIRED, (pad(SCL), 0x1000), *POINTER], True, "FUN_IE clear"),
    "too few bytes": (WIRED + transfer([RSTART, write(3), STOP], [0x30, 0x06]), True,
                      "holds 2"),
    "too many bytes": (WIRED + transfer([RSTART, write(1), STOP], [0x30, 0x06]), True,
                       "no WRITE command consumed: 06"),
    "reading a write": (WIRED + transfer([RSTART, write(1), read(1), STOP], [0x30]), True,
                        "no device addressed for reading"),
    "an END": (WIRED + transfer([RSTART, END], []), True, "(END) is not modelled"),
    "no STOP": (WIRED + transfer([RSTART] * 8, []), True, "reached no STOP"),
}


def mapped_registers() -> list[int]:
    """Every address a C6 maps a register at, but the FIFOs, whose reads pop."""
    recorder = Recorder()
    esp32c6.install(recorder)
    return [args[0] for name, args, _kwargs in recorder.calls
            if name in ("map_register", "map_doorbell", "map_sampler", "map_input")]


def drain(abi, cpu) -> list[object]:
    """What the I2C FIFO holds, ending with what it says of a read past that."""
    held: list[object] = []
    while len(held) < 40:
        try:
            held.append(cpu.read_word(DATA))
        except abi.AbiError as error:
            return [*held, str(error)]
    raise AssertionError("the I2C FIFO never ran dry")


def outcome(abi, by_hand: bool, program: list[int], bus_parts, *, pins=None, volts=None):
    """Everything a program leaves behind: each register, the CPU's own, what
    the FIFO and the UART hold, what each device was asked, and the refusal."""
    with abi.Cpu() as cpu:
        if by_hand:
            esp32c6.install(cpu)
            esp32c6.drive_pins(cpu, pins or {})
            esp32c6.hold_volts(cpu, volts or {})
            esp32c6.hold_bus(cpu, bus_parts)
        else:
            esp32_riscv.install(cpu, C6)
            esp32_riscv.drive_pins(cpu, C6, pins or {})
            esp32_riscv.hold_volts(cpu, C6, volts or {})
            esp32_riscv.hold_bus(cpu, C6, bus_parts)
        cpu.write_block(esp32c6.IROM, b"".join(w.to_bytes(4, "little") for w in program))
        cpu.set_regs([0] * 32, esp32c6.IROM)
        refusal = None
        for _ in program:
            try:
                cpu.step()
            except abi.AbiError as error:
                refusal = f"{type(error).__name__}: {error}"
                break
        fifo = drain(abi, cpu)
        module = esp32c6.uart0_output(cpu) if by_hand else esp32_riscv.uart0_output(cpu, C6)
        levels = [esp32c6.unrouted_level(cpu, gpio) if by_hand
                  else esp32_riscv.unrouted_level(cpu, C6, gpio) for gpio in range(32)]
        return {
            "refusal": refusal, "fifo": fifo, "uart": module, "levels": levels,
            "cpu": cpu.get_regs().as_list(),
            "registers": {hex(at): hex(cpu.read_word(at)) for at in mapped_registers()},
            "asked": [part.log for _sda, _scl, part in bus_parts],
        }


def core():
    return pytest.importorskip("core.riscv32.abi")


def test_the_two_run_the_same_i2c_transfers_and_refuse_the_same_ones():
    abi = core()
    for name, (pairs, present, wanted) in CASES.items():
        program = stores(*pairs)
        by_hand, shared = (
            outcome(abi, who, program, ((SDA, SCL, Device()),) if present else ())
            for who in (True, False))
        assert shared == by_hand, name
        if isinstance(wanted, str):
            assert wanted in str(shared["refusal"]), (name, shared["refusal"])
        else:
            assert shared["refusal"] is None, name
            assert int(shared["registers"][RAISED], 16) == wanted, name
        if name == "write, then read":
            assert shared["fifo"][:-1] == [0xA1, 0xA2, 0xA3]


def test_a_bus_held_again_replaces_the_one_before():
    abi = core()
    first, second = Device(), Device()
    with abi.Cpu() as cpu:
        esp32_riscv.install(cpu, C6)
        esp32_riscv.hold_bus(cpu, C6, ((SDA, SCL, first),))
        esp32_riscv.hold_bus(cpu, C6, ((SDA, SCL, second),))
        program = stores(*WIRED, *POINTER)
        cpu.write_block(esp32c6.IROM, b"".join(w.to_bytes(4, "little") for w in program))
        cpu.set_regs([0] * 32, esp32c6.IROM)
        for _ in program:
            cpu.step()
    assert first.log == []
    assert second.log == [("start", False), ("write", 0x06), "stop"]


def test_the_two_read_the_same_pins_volts_time_and_uart():
    abi = core()
    sample = esp32c6.APB_SARADC + esp32c6.APB_SARADC_ONETIME_SAMPLE
    program = stores(
        (esp32c6.GPIO + esp32c6.GPIO_ENABLE_W1TS, 1 << 8),
        (esp32c6.GPIO + esp32c6.GPIO_OUT_W1TS, 1 << 8 | 1 << 15),
        (esp32c6.GPIO + esp32c6.GPIO_OUT_W1TC, 1 << 15),
        (esp32c6.UART0 + esp32c6.UART_FIFO, ord("h")),
        (esp32c6.UART0 + esp32c6.UART_FIFO, ord("i")),
        # Channel 1 at 12 dB, the trigger apart from the selection.
        (sample, 0x83800000), (sample, 0xA3800000),
        (esp32c6.SYSTIMER + esp32c6.SYSTIMER_UNIT0_OP, 1 << 30),
    ) + [e.lui("a4", esp32c6.SYSTIMER >> 12), e.lw("a0", "a4", 0x44), e.lw("a1", "a4", 0x04)]
    by_hand, shared = (
        outcome(abi, who, program, (), pins={9: True, 3: False}, volts={1: 1.0})
        for who in (True, False))
    assert shared == by_hand
    assert shared["refusal"] is None
    assert shared["uart"] == b"hi"
    assert shared["cpu"][10] > 0, "the time was read"
    at = esp32c6.APB_SARADC + esp32c6.APB_SARADC_SAR1_DATA
    assert int(shared["registers"][hex(at)], 16) == esp32c6.adc_code(1.0, 3) != 0


def test_adc_codes_and_their_refusals_are_the_same():
    for volts in (0.0, 0.3, 1.1, 3.3, 5.0, -1.0, float("nan"), float("inf"), True, "1", 10**400):
        for atten in (0, 1, 2, 3, 4):
            answers = []
            for module in (esp32c6, esp32_riscv):
                try:
                    answers.append(module.adc_code(volts, atten))
                except ValueError as error:
                    answers.append(str(error))
            assert answers[0] == answers[1], (volts, atten)


def test_an_absent_pad_is_refused_before_anything_changes():
    """`check_bus` in the C6's words; the pins and volts by the pads there are,
    which is this module's one stated difference."""
    with pytest.raises(ValueError) as by_hand:
        esp32c6.check_bus([(22, 31, Device())])
    recorder = Recorder()
    for refused in (
            functools.partial(esp32_riscv.check_bus, C6, [(22, 31, Device())]),
            functools.partial(esp32_riscv.hold_bus, recorder, C6, [(22, 31, Device())]),
            functools.partial(esp32_riscv.drive_pins, recorder, C6, {0: True, 31: True}),
            functools.partial(esp32_riscv.hold_volts, recorder, C6, {0: 1.0, 31: 1.0})):
        with pytest.raises(ValueError) as shared:
            refused()
        assert str(shared.value) == str(by_hand.value)
    assert recorder.calls == []
