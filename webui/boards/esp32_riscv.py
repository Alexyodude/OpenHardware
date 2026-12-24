# OpenHardware - what Espressif's C6-generation RISC-V chips do, once, for all of them.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""What an ESP32-C6 and an ESP32-H2 do at the registers a sketch reaches.

**The numbers are not here.** A chip is an `Esp32Riscv`: a module of generated
register facts (`tools/import_svd.py`) and the few things no register file
says -- its SRAM, its clock, its pads. This module is what happens at those
registers, which the two chips share.

**`esp32c6.py` is the oracle.** It was written by hand and watched running
compiled firmware, and it says at length why each function below does what it
does; that argument is not repeated here. `tests/webui/test_esp32_riscv.py`
gives this module the C6's own facts and holds the two to the same calls and
the same answers. They differ in one place, on purpose: `drive_pins` and
`hold_volts` refuse an absent pad by listing the pads there are, where the C6's
say "GPIO0 to GPIO30", because an H2's pads have gaps.

Citations below name both chips' ESP-IDF v5.5 headers (`8c750b0`), under
`components/soc/esp32c6/` and `components/soc/esp32h2/`.
"""

from __future__ import annotations

import functools
import math
import typing
from dataclasses import dataclass
from types import ModuleType

from core.riscv32.abi import DeviceRefusal

if typing.TYPE_CHECKING:
    from webui.boards.esp32c6 import Cpu

#: The flash window: 256 MMU entries of 64 KiB pages, `ext_mem_defs.h` on both.
#: Erased flash reads as ones.
IROM = 0x42000000
IROM_SIZE = 0x10000 * 256
FLASH_ERASED = 0xFF

#: Where SRAM starts on both, `SOC_IRAM_LOW` in `soc.h`. How much there is differs.
SRAM = 0x40800000

#: SYSTIMER's rate on both: 40 MHz over 2.5 on a C6, 32 MHz over 2 on an H2
#: (ESP32-H2 TRM v1.2 12.3).
SYSTIMER_HZ = 16_000_000

#: The pad bits each reset code in a TRM's IO MUX functions list stands for.
#: `1*` is MTCK's, whose pull-up is on while the pad JTAG is not disabled by
#: eFuse. `3*` is a USB pad's: its pull-up is on, but in USB_SERIAL_JTAG, so
#: the pad register reads with `FUN_WPU` clear.
RESET_CODES: dict[str, tuple[str, ...]] = {
    "0": (),
    "1": ("IO_MUX_FUN_IE",),
    "1*": ("IO_MUX_FUN_IE", "IO_MUX_FUN_PU"),
    "3": ("IO_MUX_FUN_IE", "IO_MUX_FUN_PU"),
    "3*": ("IO_MUX_FUN_IE",),
    "4": ("IO_MUX_FUN_PU",),
}

#: ADC1's reference, its attenuations' ratios, and its largest code: the
#: equation `esp32c6.py` cites the C6's manual for, and ESP32-H2 TRM v1.2 40.5.6.
ADC_VREF_VOLTS = 1.1
ADC_ATTEN_K: dict[int, float] = {0: 1.0, 1: 0.75, 2: 0.5, 3: 0.25}
ADC_FULL_CODE = 4095

#: I2C0's signals in the GPIO matrix, `gpio_sig_map.h` on both; the output
#: select that means "the GPIO block drives this pad", `SIG_GPIO_OUT_IDX` there;
#: the two input selects that are constants, `gpio_pins.h`; and `MCU_SEL`'s
#: value for a pad on the matrix, `PIN_FUNC_GPIO` in `io_mux_reg.h`.
I2CEXT0_SCL_IDX = 45
I2CEXT0_SDA_IDX = 46
GPIO_OUT_SEL_GPIO = 128
GPIO_IN_SEL_CONST_HIGH = 0x38
GPIO_IN_SEL_CONST_LOW = 0x3C
IO_MUX_FUNC_GPIO = 1

#: The command list: `i2c_ll.h` in `components/hal/<chip>/include/hal/`, whose
#: `I2C_LL_CMD_*` and `i2c_ll_hw_cmd_t` are the same on both.
I2C_OP: dict[str, int] = {"RSTART": 6, "WRITE": 1, "READ": 3, "STOP": 2, "END": 4}
I2C_OP_SHIFT = 11
I2C_ACK_EN = 1 << 8
I2C_ACK_EXPECTED = 1 << 9
I2C_COMMANDS = 8


@dataclass(frozen=True)
class Esp32Riscv:
    """One chip: its register facts, and what no register file states."""
    name: str
    isa: str
    regs: ModuleType                      # a generated `*_regs`
    sram_size: int
    cpu_hz: int
    pads: typing.Mapping[int, tuple[int, str]]   # GPIO -> (reset drive, RESET_CODES key)
    adc_channels: typing.Mapping[int, int]       # GPIO -> ADC1 channel

    def __post_init__(self) -> None:
        if self.cpu_hz <= 0 or self.cpu_hz % SYSTIMER_HZ:
            raise ValueError(
                f"{self.name} at {self.cpu_hz} Hz is not a whole number of instructions "
                f"to a SYSTIMER tick at {SYSTIMER_HZ} Hz")


def install_memory(cpu: Cpu, chip: Esp32Riscv) -> None:
    """The flash window and SRAM, both executable."""
    cpu.add_region(IROM, IROM_SIZE, executable=True, fill=FLASH_ERASED)
    cpu.add_region(SRAM, chip.sram_size, executable=True, fill=0x00)


def install_gpio(cpu: Cpu, chip: Esp32Riscv) -> None:
    """`GPIO_OUT` and `GPIO_ENABLE`, each with its W1TS and W1TC aliases.

    Reading an alias answers zero: `gpio_reg.h` has both as WT on either chip,
    and the SVD's access field, which says the same, is not read.
    """
    regs = chip.regs
    cpu.map_register(regs.GPIO + regs.GPIO_OUT, 0)
    cpu.map_alias(regs.GPIO + regs.GPIO_OUT_W1TS, regs.GPIO + regs.GPIO_OUT, "set",
                  readable=False)
    cpu.map_alias(regs.GPIO + regs.GPIO_OUT_W1TC, regs.GPIO + regs.GPIO_OUT, "clear",
                  readable=False)

    cpu.map_register(regs.GPIO + regs.GPIO_ENABLE, 0)
    cpu.map_alias(regs.GPIO + regs.GPIO_ENABLE_W1TS, regs.GPIO + regs.GPIO_ENABLE, "set",
                  readable=False)
    cpu.map_alias(regs.GPIO + regs.GPIO_ENABLE_W1TC, regs.GPIO + regs.GPIO_ENABLE, "clear",
                  readable=False)

    # Each pad's PIN register, stored as the vendor's header resets it.
    for gpio in chip.pads:
        cpu.map_register(regs.GPIO + regs.GPIO_PIN0 + regs.GPIO_PIN_STRIDE * gpio,
                         regs.GPIO_PIN_AT_RESET)


def install_gpio_in(cpu: Cpu, chip: Esp32Riscv) -> None:
    """`GPIO_IN`, reading the pins, and the IO_MUX pad register of every pad."""
    regs = chip.regs
    pads = 0
    for gpio, (drive, code) in chip.pads.items():
        word = drive << regs.IO_MUX_FUN_DRV_SHIFT | sum(
            getattr(regs, bit) for bit in RESET_CODES[code])
        cpu.map_register(regs.IO_MUX + regs.IO_MUX_GPIO0 + gpio * regs.IO_MUX_STRIDE, word)
        pads |= 1 << gpio
    cpu.map_input(
        regs.GPIO + regs.GPIO_IN,
        out=regs.GPIO + regs.GPIO_OUT,
        enable=regs.GPIO + regs.GPIO_ENABLE,
        pad_base=regs.IO_MUX + regs.IO_MUX_GPIO0,
        pad_stride=regs.IO_MUX_STRIDE,
        pads=pads,
        input_enable=regs.IO_MUX_FUN_IE,
        pull_up=regs.IO_MUX_FUN_PU,
        pull_down=regs.IO_MUX_FUN_PD,
    )


def check_pads(chip: Esp32Riscv, gpios: typing.Iterable[int]) -> None:
    """`ValueError`, naming the GPIO and the pads there are, for the first of
    `gpios` that `chip` has no pad for."""
    for gpio in gpios:
        if gpio not in chip.pads:
            raise ValueError(
                f"GPIO{gpio} has no pad on an {chip.name}; its pads are GPIO"
                f"{', GPIO'.join(str(pad) for pad in sorted(chip.pads))}")


def drive_pins(cpu: Cpu, chip: Esp32Riscv, levels: typing.Mapping[int, bool]) -> None:
    """What the outside drives onto the pins: GPIO -> high (True) or low."""
    regs = chip.regs
    check_pads(chip, levels)
    driven = 0
    high = 0
    for gpio, level in levels.items():
        driven |= 1 << gpio
        if level:
            high |= 1 << gpio
    cpu.drive_input(regs.GPIO + regs.GPIO_IN, driven=driven, levels=high)


def install_uart0(cpu: Cpu, chip: Esp32Riscv) -> None:
    """UART0, far enough for a `Serial.print` to arrive and no further."""
    regs = chip.regs
    cpu.map_register(regs.UART0 + regs.UART_CLK_CONF, regs.UART_CLK_CONF_AT_RESET)
    cpu.map_stream(regs.UART0 + regs.UART_FIFO, enable=regs.UART0 + regs.UART_CLK_CONF,
                   enable_mask=regs.UART_TX_SCLK_EN)


def uart0_output(cpu: Cpu, chip: Esp32Riscv) -> bytes:
    """Every byte this board has transmitted, oldest first."""
    regs = chip.regs
    return cpu.stream(regs.UART0 + regs.UART_FIFO)


def install_systimer(cpu: Cpu, chip: Esp32Riscv) -> None:
    """SYSTIMER unit 0, far enough for a program to read the time."""
    regs = chip.regs
    cpu.map_register(regs.SYSTIMER + regs.SYSTIMER_CONF, regs.SYSTIMER_CONF_AT_RESET)
    cpu.map_snapshot_counter(
        op=regs.SYSTIMER + regs.SYSTIMER_UNIT0_OP,
        update_mask=regs.SYSTIMER_TIMER_UNIT0_UPDATE,
        valid_mask=regs.SYSTIMER_TIMER_UNIT0_VALUE_VALID,
        low=regs.SYSTIMER + regs.SYSTIMER_UNIT0_VALUE_LO,
        high=regs.SYSTIMER + regs.SYSTIMER_UNIT0_VALUE_HI,
        high_mask=regs.SYSTIMER_TIMER_UNIT0_VALUE_HI,
        enable=regs.SYSTIMER + regs.SYSTIMER_CONF,
        enable_mask=regs.SYSTIMER_TIMER_UNIT0_WORK_EN,
        instructions_per_tick=chip.cpu_hz // SYSTIMER_HZ,
    )


def adc_code(volts: float, atten: int) -> int:
    """The 12-bit code this part's ADC gives `volts` at `atten`: the TRM's
    `Vdata = Vref / k * data / 4095` solved for `data`, rounded half up and
    held to 4095."""
    if atten not in ADC_ATTEN_K:
        raise ValueError(
            f"attenuation {atten!r} is none of ONETIME_ATTEN's {sorted(ADC_ATTEN_K)}")
    refusal = f"an ADC converts a finite voltage of 0 V or more, got {volts!r}"
    if isinstance(volts, bool) or not isinstance(volts, (int, float)):
        raise ValueError(refusal)
    try:
        as_float = float(volts)
    except OverflowError as error:
        raise ValueError(f"{refusal}, which no float can hold") from error
    if not (math.isfinite(as_float) and as_float >= 0):
        raise ValueError(refusal)
    return min(ADC_FULL_CODE,
               math.floor(as_float * ADC_ATTEN_K[atten] / ADC_VREF_VOLTS * ADC_FULL_CODE + 0.5))


def install_adc(cpu: Cpu, chip: Esp32Riscv) -> None:
    """ADC1's one-time sample, far enough for an `analogRead` and no further."""
    regs = chip.regs
    cpu.map_register(regs.APB_SARADC + regs.APB_SARADC_CTRL, regs.APB_SARADC_CTRL_AT_RESET)
    cpu.map_register(regs.PCR + regs.PCR_SARADC_CONF, regs.PCR_SARADC_CONF_AT_RESET)
    cpu.map_register(regs.PCR + regs.PCR_SARADC_CLKM_CONF, regs.PCR_SARADC_CLKM_CONF_AT_RESET)
    cpu.map_register(regs.APB_SARADC + regs.APB_SARADC_SAR1_DATA, 0)
    cpu.map_register(regs.APB_SARADC + regs.APB_SARADC_INT_RAW, 0)
    cpu.map_alias(regs.APB_SARADC + regs.APB_SARADC_INT_CLR,
                  regs.APB_SARADC + regs.APB_SARADC_INT_RAW, "clear", readable=False)
    cpu.map_sampler(
        regs.APB_SARADC + regs.APB_SARADC_ONETIME_SAMPLE,
        value=regs.ONETIME_SAMPLE_AT_RESET,
        start_mask=regs.ONETIME_START,
        key_mask=(regs.ONETIME_SAR1 | regs.ONETIME_SAR2
                  | 0xF << regs.ONETIME_CHANNEL_SHIFT | 0x3 << regs.ONETIME_ATTEN_SHIFT),
        result=regs.APB_SARADC + regs.APB_SARADC_SAR1_DATA,
        status=regs.APB_SARADC + regs.APB_SARADC_INT_RAW,
        done_mask=regs.ADC1_DONE,
        enable=regs.PCR + regs.PCR_SARADC_CLKM_CONF,
        enable_mask=regs.PCR_SARADC_CLKM_EN,
    )
    hold_volts(cpu, chip, {})


def hold_volts(cpu: Cpu, chip: Esp32Riscv, volts: typing.Mapping[int, float]) -> None:
    """What the outside holds each pin at, GPIO -> volts, as ADC1 converts it.

    A whole statement: a pin left out is at 0 V.
    """
    regs = chip.regs
    check_pads(chip, volts)
    cpu.hold_samples(regs.APB_SARADC + regs.APB_SARADC_ONETIME_SAMPLE, {
        regs.ONETIME_SAR1 | channel << regs.ONETIME_CHANNEL_SHIFT | atten << regs.ONETIME_ATTEN_SHIFT:
            adc_code(volts.get(gpio, 0.0), atten)
        for gpio, channel in chip.adc_channels.items()
        for atten in ADC_ATTEN_K
    })


def install_i2c(cpu: Cpu, chip: Esp32Riscv) -> None:
    """I2C0 far enough for a `Wire.endTransmission` and a `requestFrom`, and
    the pieces they need around it: the clock gate and the GPIO matrix."""
    regs = chip.regs
    # The H2's PCR_I2C0_CONF has a read-only READY at bit 2, which the C6's
    # lacks. The core has no read-only bits, so a program that stores a
    # whole word with it clear reads it back clear; a field update, which is
    # what ESP-IDF's `pcr_struct.h` makes, keeps it.
    cpu.map_register(regs.PCR + regs.PCR_I2C_CONF, regs.PCR_I2C_CONF_AT_RESET)
    cpu.map_register(regs.PCR + regs.PCR_I2C_SCLK_CONF, regs.PCR_I2C_SCLK_CONF_AT_RESET)
    for gpio in chip.pads:
        cpu.map_register(regs.GPIO + regs.GPIO_FUNC_OUT_SEL_CFG0 + 4 * gpio, GPIO_OUT_SEL_GPIO)
    for signal in (I2CEXT0_SCL_IDX, I2CEXT0_SDA_IDX):
        cpu.map_register(regs.GPIO + regs.GPIO_FUNC_IN_SEL_CFG0 + 4 * signal,
                         regs.GPIO_IN_SEL_I2C_AT_RESET)
    cpu.map_doorbell(regs.I2C + regs.I2C_CTR, value=regs.I2C_CTR_AT_RESET,
                     ring_mask=regs.I2C_TRANS_START,
                     write_trigger=(regs.I2C_TRANS_START | regs.I2C_CONF_UPGATE
                                    | regs.I2C_FSM_RST))
    cpu.map_register(regs.I2C + regs.I2C_FIFO_CONF, regs.I2C_FIFO_CONF_AT_RESET)
    cpu.map_register(regs.I2C + regs.I2C_INT_RAW, regs.I2C_INT_RAW_AT_RESET)
    cpu.map_alias(regs.I2C + regs.I2C_INT_CLR, regs.I2C + regs.I2C_INT_RAW, "clear",
                  readable=False)
    cpu.map_register(regs.I2C + regs.I2C_CLK_CONF, regs.I2C_CLK_CONF_AT_RESET)
    for number in range(I2C_COMMANDS):
        cpu.map_register(regs.I2C + regs.I2C_COMD0 + 4 * number, 0)
    cpu.map_fifo(regs.I2C + regs.I2C_DATA, enable=regs.PCR + regs.PCR_I2C_SCLK_CONF,
                 enable_mask=regs.PCR_I2C_SCLK_EN)
    hold_bus(cpu, chip, ())


def check_bus(chip: Esp32Riscv,
              bus: typing.Sequence[tuple[int, int, typing.Any]]) -> None:
    """`ValueError`, naming the GPIO, for a device wired to a pad this part
    does not have. Changes nothing."""
    for sda, scl, _device in bus:
        check_pads(chip, (sda, scl))


def hold_bus(cpu: Cpu, chip: Esp32Riscv,
             bus: typing.Sequence[tuple[int, int, typing.Any]]) -> None:
    """What is wired to the I2C pins, `(sda_gpio, scl_gpio, device)` each, as a
    whole statement: the controller reaches only the devices on the pads its
    routing names."""
    regs = chip.regs
    check_bus(chip, bus)
    cpu.on_ring(regs.I2C + regs.I2C_CTR, functools.partial(serve_i2c, chip=chip, bus=tuple(bus)))


def i2c_pad(cpu: Cpu, chip: Esp32Riscv, name: str, signal: int) -> int:
    """The one pad a signal leaves on and returns from, or `DeviceRefusal`
    naming what was found. Checks `OUT_SEL`, `MCU_SEL`, the matrix select,
    `IN_SEL` and `FUN_IE` -- not `PAD_DRIVER` or the pulls, as the C3's."""
    regs = chip.regs
    leaving = [gpio for gpio in chip.pads
               if cpu.read_word(regs.GPIO + regs.GPIO_FUNC_OUT_SEL_CFG0 + 4 * gpio)
               & regs.GPIO_FUNC_OUT_SEL_MASK == signal]
    if len(leaving) != 1:
        found = "pads " + " and ".join(f"GPIO{g}" for g in leaving) if leaving else "no pad"
        raise DeviceRefusal(
            f"I2C {name} (signal {signal}) must leave on exactly one pad; "
            f"found {found} "
            f"with OUT_SEL {signal}")
    gpio = leaving[0]
    pad_word = cpu.read_word(regs.IO_MUX + regs.IO_MUX_GPIO0 + gpio * regs.IO_MUX_STRIDE)
    mcu = (pad_word >> regs.IO_MUX_MCU_SEL_SHIFT) & regs.IO_MUX_MCU_SEL_MASK
    if mcu != IO_MUX_FUNC_GPIO:
        raise DeviceRefusal(
            f"I2C {name} leaves on GPIO{gpio} but its IO_MUX MCU_SEL is {mcu}, "
            f"not {IO_MUX_FUNC_GPIO}")
    back = cpu.read_word(regs.GPIO + regs.GPIO_FUNC_IN_SEL_CFG0 + 4 * signal)
    if not back & regs.GPIO_SIG_IN_SEL:
        raise DeviceRefusal(
            f"I2C {name} leaves on GPIO{gpio} but SIG_IN_SEL is clear in "
            f"IN_SEL_CFG {back:#x}: it does not return from the matrix")
    chosen = back & regs.GPIO_FUNC_IN_SEL_MASK
    if chosen != gpio:
        source = ("a constantly high input" if chosen == GPIO_IN_SEL_CONST_HIGH
                  else "a constantly low input" if chosen == GPIO_IN_SEL_CONST_LOW
                  else f"GPIO{chosen}" if chosen in chip.pads else "no pad")
        raise DeviceRefusal(
            f"I2C {name} leaves on GPIO{gpio} but returns from {source} "
            f"(IN_SEL_CFG {back:#x})")
    if not pad_word & regs.IO_MUX_FUN_IE:
        raise DeviceRefusal(
            f"I2C {name} leaves on GPIO{gpio} but its input is off (FUN_IE "
            f"clear), so it cannot read the line back")
    return gpio


def serve_i2c(cpu: Cpu, address: int, *, chip: Esp32Riscv,
              bus: tuple[tuple[int, int, typing.Any], ...]) -> None:
    """Run the command list `TRANS_START` started, to its STOP.

    An unexpected NACK ends the list with `NACK` and `TRANS_COMPLETE` both
    raised, as `esp32c3.py` reads the C3's manual. ESP32-H2 TRM v1.2 says the
    same in two places: p.848, a NACK makes `I2C_NACK_INT` and a STOP, and
    p.869, a STOP makes `I2C_TRANS_COMPLETE_INT`.
    """
    regs = chip.regs
    if not cpu.read_word(regs.PCR + regs.PCR_I2C_SCLK_CONF) & regs.PCR_I2C_SCLK_EN:
        return
    if not cpu.read_word(address) & regs.I2C_MS_MODE:
        raise DeviceRefusal(
            f"I2C TRANS_START with MS_MODE clear (CTR {cpu.read_word(address):#x}): "
            f"slave mode is not modelled")
    sda = i2c_pad(cpu, chip, "SDA", I2CEXT0_SDA_IDX)
    scl = i2c_pad(cpu, chip, "SCL", I2CEXT0_SCL_IDX)
    on_pads = [part for pads_sda, pads_scl, part in bus
               if (pads_sda, pads_scl) == (sda, scl)]
    transmit = list(cpu.take_written(regs.I2C + regs.I2C_DATA))
    received = bytearray()
    addressed = None
    reading = False
    address_sent = False
    raw = 0
    for number in range(I2C_COMMANDS):
        at = regs.I2C + regs.I2C_COMD0 + 4 * number
        word = cpu.read_word(at)
        op = (word >> I2C_OP_SHIFT) & 0x7
        count = word & 0xFF
        if op == I2C_OP["RSTART"]:
            addressed, reading, address_sent = None, False, False
        elif op == I2C_OP["WRITE"]:
            if len(transmit) < count:
                raise DeviceRefusal(
                    f"I2C COMD{number} writes {count} bytes but the TX FIFO "
                    f"holds {len(transmit)}")
            chunk, transmit = transmit[:count], transmit[count:]
            acked = True
            for byte in chunk:
                if not address_sent:
                    address_sent = True
                    reading = bool(byte & 1)
                    addressed = next((part for part in on_pads
                                      if part.address == byte >> 1), None)
                    acked = addressed is not None and addressed.start(reading)
                    if not acked:
                        addressed = None
                elif addressed is None:
                    acked = False
                else:
                    acked = addressed.write(byte)
                if not acked:
                    break
            expect_nack = bool(word & I2C_ACK_EXPECTED)
            if word & I2C_ACK_EN and acked == expect_nack:
                raw |= regs.I2C_INT_NACK | regs.I2C_INT_TRANS_COMPLETE
                break
        elif op == I2C_OP["READ"]:
            if addressed is None or not reading:
                raise DeviceRefusal(
                    f"I2C COMD{number} reads {count} bytes with no device "
                    f"addressed for reading")
            received += bytes(addressed.read() for _ in range(count))
        elif op == I2C_OP["STOP"]:
            if addressed is not None:
                addressed.stop()
            raw |= regs.I2C_INT_TRANS_COMPLETE
            cpu.write_word(at, word | regs.I2C_COMD_DONE)
            break
        else:
            raise DeviceRefusal(
                f"I2C COMD{number} is {word & 0x3FFF:#x}: op_code {op} "
                f"({next((n for n, v in I2C_OP.items() if v == op), 'none')}) "
                f"is not modelled, and a list must reach a STOP")
        cpu.write_word(at, word | regs.I2C_COMD_DONE)
    else:
        raise DeviceRefusal(
            f"I2C command list COMD0..COMD{I2C_COMMANDS - 1} reached no STOP")
    if transmit and not raw & regs.I2C_INT_NACK:
        raise DeviceRefusal(
            f"I2C TX FIFO held {len(transmit)} bytes no WRITE command consumed: "
            f"{bytes(transmit).hex()}")
    if raw & regs.I2C_INT_NACK and addressed is not None:
        addressed.stop()
    cpu.hold_readable(regs.I2C + regs.I2C_DATA, bytes(received))
    cpu.write_word(regs.I2C + regs.I2C_INT_RAW, cpu.read_word(regs.I2C + regs.I2C_INT_RAW) | raw)


def unrouted_level(cpu: Cpu, chip: Esp32Riscv, gpio: int) -> str | None:
    """`"unknown"` where a peripheral drives `gpio`'s pad (`OUT_SEL` is not 128),
    which neither `ENABLE` nor `OUT` describes; None where the GPIO block
    decides."""
    regs = chip.regs
    if gpio not in chip.pads:
        return None
    routed = (cpu.read_word(regs.GPIO + regs.GPIO_FUNC_OUT_SEL_CFG0 + 4 * gpio)
              & regs.GPIO_FUNC_OUT_SEL_MASK)
    return None if routed == GPIO_OUT_SEL_GPIO else "unknown"


def install(cpu: Cpu, chip: Esp32Riscv) -> None:
    """Every region and register these chips are modelled with, which is not every one."""
    cpu.set_isa(chip.isa)
    install_memory(cpu, chip)
    install_gpio(cpu, chip)
    # After `install_gpio`: the input register reads `OUT` and `ENABLE`.
    install_gpio_in(cpu, chip)
    install_uart0(cpu, chip)
    install_systimer(cpu, chip)
    # After `install_gpio_in`, whose pad registers `analogRead` writes.
    install_adc(cpu, chip)
    install_i2c(cpu, chip)
