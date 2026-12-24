# Chip library: a new chip from facts plus shared behaviour

Asked for by the owner on 2026-12-25 ("Build"). Ledger: `docs/features/chip-library.md`.
Trial chip: the ESP32-H2, on the RV32 core that already runs the C3, C5 and C6.

## Scope

In: a register importer for Espressif's published SVD files; one shared
behaviour module for the ESP32 RISC-V family; the ESP32-H2 on both; one H2
board that runs a compiled sketch; the effort, measured.
Out, each its own ticket: moving the C3, C5 and C6 onto the shared module
(OH-161 claims those files); the Cortex-M chips; I2C1, RMT, SPI, LEDC,
radio; other vendors' SVDs; anything under an NDA, which this public
repository cannot hold.

## Phase 0: what exists

- `webui/boards/esp32c3.py`, `esp32c5.py`, `esp32c6.py`: 1440, 1402 and 1368
  lines, about 520 of code each. Compared function by function with comments
  stripped, 14 of 18 functions are the same between the C5 and C6. `check_bus`
  differs in the chip's name; `drive_pins` and `hold_volts` in that and in how
  they word the pad list; `install` in `EXECUTES` against `ISA`.
- All of them reach the core through the `Cpu` Protocol in the same file
  (`map_register`, `map_stream`, `map_doorbell`, ...), so behaviour needs no
  new core API.
- `docs/research/peripheral-layer/README.md` (OH-33, 2026-08-25) rejected a
  register-map engine, a vocabulary of kinds, and an SVD drafter.

### Why OH-33's rejection does not cover this

It had two boards and 29 mapping calls, and said a schema "moves where the
facts are written; it does not find them". There are now eight chips and
about 200 calls, and three files are copies. This is not an engine or a
schema: behaviour stays Python functions. The SVD is used for what it does
do, which is to *find* that a new chip's block is one already modelled:
Espressif's C6 and H2 files give I2C0, SYSTIMER and APB_SARADC the same
registers, offsets, fields and resets. OH-33's other rulings stand: no
callback seam, no open-bus default, unmapped addresses fault.

An SVD can be wrong (ST's gives a RCC_CR reset its manual contradicts), so
no value is taken from it alone: each is checked against ESP-IDF's headers.

## Shape

```
tools/import_svd.py                 reads pinned SVDs; compares chips; writes facts
webui/boards/esp32_riscv.py         behaviour, once; takes an Esp32Riscv
webui/boards/esp32h2_regs.py        generated: bases, offsets, resets
webui/boards/esp32h2.py             the H2's own facts, cited, and its bindings
tests/rules/test_import_svd.py
tests/webui/test_esp32_riscv.py     shared module against esp32c6.py
tests/webui/test_esp32h2_board.py
```

```python
# tools/import_svd.py          problem solved: "what are this chip's numbers, against a chip already modelled?"
@dataclass(frozen=True)
class Source:   chip: str; url: str; sha256: str          # espressif/svd be20aa1, Apache-2.0
@dataclass(frozen=True)
class Field:    name: str; lsb: int; width: int
@dataclass(frozen=True)
class Register: name: str; offset: int; reset: int; fields: tuple[Field, ...]
@dataclass(frozen=True)
class Block:    name: str; base: int; registers: tuple[Register, ...]

def read_svd(text: str) -> dict[str, Block]               # refuses a DOCTYPE; resolves derivedFrom and dim
def differences(a: Block, b: Block) -> list[str]          # per expanded array element, resets included;
                                                          # the base is reported separately
WANTED: dict[str, tuple[str, str, str | None]]            # our name -> block, register, field, per chip
                                                          # where the vendor renamed it
OVERRIDES: dict[tuple[str, str], tuple[int, str]]         # (chip, name) -> value, citation
def emit(chip, blocks, resets=None) -> str      # only WANTED; `resets` is header_resets(chip, idf_root); refuses one the header contradicts
                                                          # unless OVERRIDES cites one; writes the SPDX header,
                                                          # source commit, licence and sha256
# CLI: --fetch | --compare ESP32-C6 ESP32-H2 | --write | --check (exits 3, SKIPPED, with no SVD)
```

```python
# webui/boards/esp32_riscv.py  problem solved: "make a cpu behave as this ESP32 RISC-V part"
@dataclass(frozen=True)
class Esp32Riscv:
    name: str                             # "ESP32-H2", for errors
    isa: str
    regs: ModuleType                      # generated constants; slice 2 passes esp32c6 itself
    sram_size: int
    cpu_hz: int                           # refused, with both numbers, if not a multiple of SYSTIMER_HZ
    pads: Mapping[int, tuple[int, str]]   # gpio -> (reset drive, reset code); gaps allowed
    adc_channels: Mapping[int, int]       # gpio -> ADC1 channel

def install(cpu: Cpu, chip: Esp32Riscv) -> None
def drive_pins(cpu, chip, ...) -> None    # these three keep esp32c6.py's arguments after `chip`
def hold_volts(cpu, chip, ...) -> None
def hold_bus(cpu, chip, ...) -> None
def check_bus(chip, bus) -> None
def uart0_output(cpu, chip) -> bytes
def unrouted_level(cpu, chip, gpio)       # return type as esp32c6.py's
```

Call stack for a sketch:

```
api.load_firmware(board, image) -> catalogue.CHIPS["ESP32-H2"] -> esp32h2.install(cpu)
  -> esp32_riscv.install(cpu, CHIP) -> install_memory, install_gpio, install_gpio_in,
     install_uart0, install_systimer, install_adc, install_i2c
```

`esp32h2.py` exposes what `api.py` and `compile.py` read from a chip module:
the seven functions above, `GPIO`, `GPIO_ENABLE`, `GPIO_OUT`, `SUPPLY` and
`IROM`. Its clock is `CHIP.cpu_hz` until a board can be loaded; slice 4 adds
`CPU_HZ = CHIP.cpu_hz` for `BoardSession.cpu_hz`, and with it the pointer to
`esp32h2.py` that `test_clock.py` then asks of the comments in `clock.js` and
`emulator.js`. It has no `pin_states`, `HEADER`, `PIN_NAMES` or
`LED_PIN`: its only board is a manifest row, which `api.py` reads otherwise.

Facts no SVD carries are constants in the shared module, each saying it is the
same on every chip served (C6 and H2) and citing both: I2C signals 45 and 46,
plain-GPIO output select 128 and its 8-bit mask (the C5 has 256 and 9), the
flash window, SYSTIMER's 16 MHz, the reset-code legend, and the ADC's
reference, attenuation and full code. A chip that breaks one makes it a field.

## The H2 against the C6

SYSTIMER at 0x6000B000 (C6 0x6000A000); SRAM 320 KB (C6 512 KB); CPU 96 MHz,
so 6 instructions a tick (C6 10); pads GPIO0-5, 8-14, 22-27; ADC1 channels
0-4 on GPIO1-5; `PCR_I2C0_CONF` resets to 5 (C6 1); UART0 `CLK_CONF` resets
to 0x03000000 on both, the C6's SVD saying 0x03701000 where its header and
`esp32c6.py` have the other; GPIO26 and 27 reset at 40 mA. I2C0, SYSTIMER and
APB_SARADC are the same blocks by `--compare`; GPIO, UART0, IO_MUX and PCR are
not, and only the registers used here are claimed to match.

**The H2's SVD is wrong once already**: it resets every `FUNC_IN_SEL_CFG` to 60,
and `gpio_reg.h` gives 56 for I2C's 45 and 46. That is a named test. The pad
gaps are not in the IDF, whose `soc_caps.h` calls 28 pins valid; they come from
the TRM. Sources: ESP-IDF
v5.5 `8c750b0`, TRM v1.2 table 6.13-1, datasheet v1.3 table 5-3.

## Slices, each with its check

1. Importer. A test each for a flipped offset, field and reset, a
   `derivedFrom`, and the I2C reset above. SVD and IDF share an origin, so
   their agreement shows correct transcription and not correct silicon; bases
   and modelled resets are also held to the TRM.
2. Shared module, on the C6's facts. Oracle: `esp32c6.py`. A recording `Cpu`
   gets the same `install` calls (a `partial` compared by its bus), then two
   real cores given the same pins, volts, I2C traffic, bad routings and
   refusals agree in registers, results and error text. The one stated
   difference: the shared module lists the pads, as the C5 does, because
   "GPIO{min} to GPIO{max}" is false on a part with gaps. A test holds every
   `regs.X` it reads to exist in both `esp32c6` and `esp32h2_regs`.
3. H2 chip. Facts equal the headers'; an absent pad (GPIO6) is refused by name.
   Both helper stems join both `NOT_A_BOARD` sets.
4. Compile recipe, with `oh_board.h`'s addresses taken from the IDF headers and
   held to them by a test, not copied from `esp32h2.py`.
5. Olimex ESP32-H2-DevKit-LiPo as a manifest row. A sketch built against its own
   variant and loaded by the board's name blinks a header pad, prints on
   UART0, and `delay(1)` is a millisecond. The claim goes in
   `BOARD_FIRMWARE_VERIFIED`. `ESP32-H2-MINI-1_EXP` is a package other boards
   put a C3 in, so the module is known by its value.
6. Effort, in the ticket: per-chip cost, board and variant files included, with
   the importer and shared module counted once and apart.

## Against the rulings already here

`esp32c6.py:1095-1098` keeps its copy on purpose, and rule 7 merges only what
changes together. Nine commits have touched the C3, C5 and C6 together, of 18,
16 and 13 that touched each.

## Reviewed

An Opus critic approved this with fifteen changes on 2026-12-25; all are in the
text above. It kept the generated Python constants, `regs: ModuleType`, leaving
C3/C5/C6 alone for now, and blinking `SCK` (GPIO10), the board's `LED_BUILTIN`
being an RGB LED numbered past the last pin. This makes the next ESP RISC-V
chip cheaper. For another vendor it offers the SVD reader and nothing more.
