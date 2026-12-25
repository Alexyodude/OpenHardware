// OpenHardware — Cortex-M0+ registers, flags, and whatever memory a board gives it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.

#include "cpu.h"
#include "softfloat.h"

#include <cassert>

#include <algorithm>

namespace cortexm0 {
namespace {

/// One entry of the map. Kept local because the map is this file's business:
/// callers ask about addresses, never about regions.
struct Region {
    uint32_t base;
    uint32_t size;
};

/// True when `bytes` starting at `address` fits wholly inside `region`.
///
/// The remaining-space form, not `offset + bytes <= size`: that addition wraps
/// for an address near the top of the space and reports a wildly out-of-range
/// access as fitting.
bool contains(const Region& region, uint32_t address, uint32_t bytes, uint32_t& offset) {
    if (address < region.base) {
        return false;
    }
    offset = address - region.base;
    return offset < region.size && bytes <= region.size - offset;
}

}  // namespace

// No memory. A board adds it; see cpu.h for why the map is not here.
Cpu::Cpu() = default;

void Cpu::reset() {
    regs_.fill(0);
    apsr_ = 0;
    // Back to Armv6-M, the profile every board before OH-64 was written for,
    // so a reset machine decodes as one of them until its board says
    // otherwise. ITSTATE goes with it: a reset core is outside any IT block.
    profile_ = Profile::V6M;
    itstate_ = 0;
    // The FPU's registers go with the core's: `clear_registers` below resets
    // them, and CPACR, FPCCR and the rest of the System Control Space.
    exclusive_ = {};
    clear_memory();
    // Power-on, so the whole board goes: both the peripherals and the memory
    // map. Clearing only one leaves a machine with RAM and no registers, or
    // registers and no RAM -- half a board, which is exactly the
    // looks-reset-and-is-not state this is here to prevent. The call to
    // `clear_regions` was missing while this comment already claimed it,
    // which is how a reset machine kept its flash.
    clear_registers();
    clear_regions();
    // Virtual time restarts with the machine. A reset core whose timer kept
    // running would let firmware read a clock from before it existed.
    executed_ = 0;
}

void Cpu::clear_registers() {
    mmio_.clear();
    // Streams go with them. They are registered in both tables, so clearing
    // one and not the other would leave a stream whose address no longer
    // responds -- and, worse, would carry one board's captured output into the
    // next board installed over it.
    streams_.clear();
    counters_.clear();
    compares_.clear();
    tasks_.clear();
    inputs_.clear();
    // The System Control Space is reset rather than removed: it is the
    // architecture's, not a board's, so no board can be installed without it
    // and none can take it away. See cpu.h -- an enabled SysTick surviving
    // into the next test is the same leak the two lines above prevent.
    // R13 has to hold MSP before the bank holding PSP is thrown away; otherwise
    // the process stack's value would survive as the main one.
    set_spsel(false);
    scs_ = SystemControl{};
    // TakeReset (ARM DDI0403E B1.5.5) clears CONTROL.FPCA, and the FP state an
    // image left is not the next image's. S0-S31 are UNKNOWN after a reset, so
    // zero is one of the values the part may show; FPSCR is zeroed with them.
    // Without this, an FPCA set by one run made the next run's first exception
    // stack an extended frame (EXC_RETURN 0xFFFFFFED, not 0xFFFFFFFD).
    sregs_.fill(0);
    fpscr_ = 0;
    fpca_ = false;
}

void Cpu::tick_systick() {
    if ((scs_.systick_csr & kSystEnable) == 0) {
        return;
    }
    if (scs_.systick_current == 0) {
        // Reload happens on the tick *after* the counter reads zero, so the
        // sequence for a reload of 3 is 3, 2, 1, 0, 3, 2, 1, 0 -- and the
        // **period is SYST_RVR plus one**, not SYST_RVR. That is the part's
        // own behaviour and not an off-by-one: it is exactly why
        // `SysTick_Config(n)` writes `n - 1`, and a model that fired every
        // SYST_RVR ticks would make every Arduino `delay` fractionally short
        // in a way no single test notices.
        //
        // A reload of zero leaves the counter stopped, which is what the
        // architecture says and what `SysTick_Config` relies on to refuse a
        // reload it cannot represent.
        scs_.systick_current = scs_.systick_reload;
        return;
    }
    --scs_.systick_current;
    if (scs_.systick_current != 0) {
        return;
    }
    scs_.countflag = true;
    if ((scs_.systick_csr & kSystTickInt) != 0) {
        // Pending, not taken. Taking it here would stack a frame in the middle
        // of `note_executed`, where the instruction that just retired has
        // already moved PC -- so the exception would return to the right place
        // by luck rather than by construction. `ServicePending` takes it at the
        // top of the next `step`, which is the only point where the machine is
        // between instructions.
        scs_.systick_pending = true;
    }
}

void Cpu::set_fpscr(uint32_t value) {
    fpscr_ = value & softfloat::kFpscrWritable;
}

bool Cpu::in_system_control(uint32_t address) const {
    switch (address & ~3u) {
        case kScbCpacr:
        case kFpFpccr:
        case kFpFpcar:
        case kFpFpdscr:
            // An Armv6-M part has no FPU, so these fault there as any other
            // unmodelled address does rather than reading back what was
            // written -- which would let firmware believe it had enabled one.
            return profile_ == Profile::V7EM;
        case kSystCsr:
        case kSystRvr:
        case kSystCvr:
        case kSystCalib:
        case kScbIcsr:
        case kScbVtor:
        case kScbAircr:
        case kScbShpr2:
        case kScbShpr3:
            return true;
        default:
            return nvic_word(address) >= 0;
    }
}

int Cpu::nvic_word(uint32_t address) const {
    const uint32_t word = address & ~3u;
    const unsigned bank_words = nvic_lines() / 32;
    for (const uint32_t bank : {kNvicIser, kNvicIcer, kNvicIspr, kNvicIcpr}) {
        if (word >= bank && word < bank + 4u * bank_words) {
            return static_cast<int>((word - bank) / 4u);
        }
    }
    if (word >= kNvicIpr && word < kNvicIpr + nvic_lines()) {
        return static_cast<int>((word - kNvicIpr) / 4u);
    }
    return -1;
}

bool Cpu::scs_read(uint32_t address, uint32_t& out) const {
    switch (address & ~3u) {
        case kSystCsr:
            out = scs_.systick_csr | (scs_.countflag ? kSystCountFlag : 0u);
            // The read is what clears it. See the `mutable` note in cpu.h.
            scs_.countflag = false;
            return true;
        case kSystRvr:
            out = scs_.systick_reload;
            return true;
        case kSystCvr:
            out = scs_.systick_current;
            return true;
        case kSystCalib:
            // **Zero is the answer, and it is not a shrug.** TENMS zero means
            // "the calibration value is unknown", which is exactly true of a
            // core whose clock is retired instructions. A made-up ten
            // milliseconds would let firmware compute a tick rate from it and
            // believe the result.
            out = 0;
            return true;
        case kScbIcsr:
            out = (scs_.systick_pending ? kIcsrPendstSet : 0u) |
                  (scs_.pendsv_pending ? kIcsrPendsvSet : 0u) |
                  (scs_.ipsr & kIcsrVectActive);
            return true;
        case kScbVtor:
            out = scs_.vector_table;
            return true;
        case kScbAircr:
            out = kAircrVectKeyStat | (uint32_t{scs_.prigroup} << kAircrPrigroupShift);
            return true;
        case kScbShpr2:
            out = scs_.handler_priority[0];
            return true;
        case kScbShpr3:
            out = scs_.handler_priority[1];
            return true;
        case kScbCpacr:
            out = scs_.cpacr;
            return true;
        case kFpFpccr:
            out = scs_.fpccr;
            return true;
        case kFpFpcar:
            out = scs_.fpcar;
            return true;
        case kFpFpdscr:
            out = scs_.fpdscr;
            return true;
        default:
            break;
    }
    const int index = nvic_word(address);
    if (index < 0) {
        return false;
    }
    const uint32_t word = address & ~3u;
    if (word >= kNvicIpr) {
        // Four lines' priority bytes, the lowest-numbered in the low byte.
        out = 0;
        for (unsigned i = 0; i < 4; ++i) {
            out |= uint32_t{scs_.irq_priority[4u * index + i]} << (8u * i);
        }
    } else if (word >= kNvicIspr) {
        // ISPR and ICPR both read as the pending bits.
        out = scs_.irq_pending[index];
    } else {
        // ISER and ICER both read as the enable bits.
        out = scs_.irq_enabled[index];
    }
    return true;
}

bool Cpu::scs_write(uint32_t address, uint32_t value, uint32_t byte_mask) {
    // A byte or halfword write arrives already shifted into place with the
    // rest zero, exactly as `mmio_write` documents, so the mask is applied the
    // same way here: keep what this access does not address.
    const auto merge = [&](uint32_t stored) {
        return (stored & ~byte_mask) | (value & byte_mask);
    };
    switch (address & ~3u) {
        case kSystCsr:
            // COUNTFLAG is not writable, and is held outside the word anyway.
            scs_.systick_csr = merge(scs_.systick_csr) & ~kSystCountFlag;
            return true;
        case kSystRvr:
            scs_.systick_reload = merge(scs_.systick_reload) & 0x00FFFFFFu;
            return true;
        case kSystCvr:
            // **Any write clears it, whatever the value.** That is the
            // architecture, and it is what `SysTick_Config` depends on: it
            // writes zero and expects the first period to be a full one rather
            // than however far a previous count had got.
            scs_.systick_current = 0;
            scs_.countflag = false;
            return true;
        case kSystCalib:
            // Read-only on the part. Ignored rather than refused, as hardware
            // ignores it -- the same choice `map_constant` makes.
            return true;
        case kScbIcsr:
            if ((value & kIcsrPendstSet) != 0) {
                scs_.systick_pending = true;
            }
            // Clear is checked second and wins, because a write naming both is
            // architecturally UNPREDICTABLE and the safer of the two readings
            // is the one that does not leave an exception pending nobody asked
            // for. No firmware here writes both; this is which way it falls.
            if ((value & kIcsrPendstClr) != 0) {
                scs_.systick_pending = false;
            }
            // PendSV's pair falls the same way, for the same reason.
            if ((value & kIcsrPendsvSet) != 0) {
                scs_.pendsv_pending = true;
            }
            if ((value & kIcsrPendsvClr) != 0) {
                scs_.pendsv_pending = false;
            }
            return true;
        case kScbVtor:
            scs_.vector_table = merge(scs_.vector_table);
            return true;
        case kScbAircr:
            // A keyed reset request never arrives here: `mmio_accepts`
            // refused it before `mmio_write` called this (OH-292), so what is
            // left of a keyed write is PRIGROUP.
            if (byte_mask == 0xFFFFFFFFu && (value >> 16) == kAircrVectKey &&
                profile_ == Profile::V7EM) {
                scs_.prigroup =
                    static_cast<uint8_t>((value & kAircrPrigroup) >> kAircrPrigroupShift);
            }
            return true;
        // Only the bytes that name an exception this core has, and only their
        // implemented bits: SVCall in SHPR2's top byte, PendSV and SysTick in
        // SHPR3's top two. A reserved byte reads as zero whatever was written.
        case kScbShpr2:
            scs_.handler_priority[0] =
                merge(scs_.handler_priority[0]) & (uint32_t{priority_mask()} << 24);
            return true;
        case kScbShpr3:
            scs_.handler_priority[1] =
                merge(scs_.handler_priority[1]) &
                ((uint32_t{priority_mask()} << 24) | (uint32_t{priority_mask()} << 16));
            return true;
        // Each keeps only the fields the architecture gives it. CPACR's other
        // coprocessors are not implemented, and the ARM ARM reads an
        // unimplemented one's field as zero whatever was written.
        case kScbCpacr:
            scs_.cpacr = merge(scs_.cpacr) & kCpacrCp10Cp11;
            return true;
        case kFpFpccr:
            scs_.fpccr = merge(scs_.fpccr) & kFpccrWritable;
            return true;
        case kFpFpcar:
            scs_.fpcar = merge(scs_.fpcar) & kFpcarWritable;
            return true;
        case kFpFpdscr:
            scs_.fpdscr = merge(scs_.fpdscr) & kFpdscrWritable;
            return true;
        default:
            break;
    }
    const int index = nvic_word(address);
    if (index < 0) {
        return false;
    }
    const uint32_t word = address & ~3u;
    if (word >= kNvicIpr) {
        for (unsigned i = 0; i < 4; ++i) {
            if (((byte_mask >> (8u * i)) & 0xFFu) != 0) {
                scs_.irq_priority[4u * index + i] =
                    static_cast<uint8_t>(value >> (8u * i)) & priority_mask();
            }
        }
        return true;
    }
    // The four banks are write-one-to-act: a zero bit changes nothing, so a
    // narrow write's unaddressed bytes, arriving as zero, change nothing too.
    const uint32_t bits = value & byte_mask;
    if (word >= kNvicIcpr) {
        scs_.irq_pending[index] &= ~bits;
    } else if (word >= kNvicIspr) {
        scs_.irq_pending[index] |= bits;
    } else if (word >= kNvicIcer) {
        scs_.irq_enabled[index] &= ~bits;
    } else {
        scs_.irq_enabled[index] |= bits;
    }
    return true;
}

bool Cpu::add_region(uint32_t base, uint32_t size, bool executable, uint8_t fill) {
    // An overlapping region is a mistake in a board description, not a
    // layering choice. Accepting it silently allocated a second buffer that
    // nothing could ever read, because the lookup returns the first match --
    // so the board would appear to work while half its writes went nowhere.
    for (const Extra& existing : regions_) {
        const bool disjoint =
            base + size <= existing.base || existing.base + existing.size <= base;
        if (!disjoint) {
            return false;
        }
    }
    Extra region;
    region.base = base;
    region.size = size;
    region.executable = executable;
    region.fill = fill;
    region.bytes.assign(size, fill);
    regions_.push_back(std::move(region));
    return true;
}

void Cpu::clear_regions() { regions_.clear(); }

void Cpu::clear_memory() {
    // Back to each region's own fill byte, not to zero: erased flash reads
    // 0xFF, and clearing it to zero would turn a region that stops the core
    // into one that executes a million no-ops.
    for (Extra& region : regions_) {
        std::fill(region.bytes.begin(), region.bytes.end(), region.fill);
    }
}

void Cpu::map_register(uint32_t address, uint32_t value) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    entry.value = value;
    entry.target = at;
    entry.source = at;
    mmio_[at] = entry;
}

void Cpu::map_masked(uint32_t address, uint32_t value, uint32_t mask) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    entry.value = value;
    entry.target = at;
    entry.source = at;
    entry.mask = mask;
    mmio_[at] = entry;
}

void Cpu::map_alias(uint32_t address, uint32_t target, WriteOp op, bool readable) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    entry.target = target & ~3u;
    entry.source = target & ~3u;
    entry.op = op;
    entry.readable = readable;
    mmio_[at] = entry;
}

void Cpu::map_mirror(uint32_t address, uint32_t source, bool invert, uint32_t mask) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    entry.target = at;
    entry.source = source & ~3u;
    entry.invert = invert;
    entry.mask = mask;
    mmio_[at] = entry;
}

void Cpu::map_field(uint32_t address, uint32_t target, uint32_t shift) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    // `source` is the word itself, so a read starts from this entry's own
    // fields; `target` is where bit 0 lives. See `map_field` in cpu.h.
    entry.target = target & ~3u;
    entry.source = at;
    entry.field = true;
    entry.shift = shift & 31u;
    mmio_[at] = entry;
}

void Cpu::map_constant(uint32_t address, uint32_t value) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    Mapped entry;
    entry.value = value;
    entry.target = at;
    entry.source = at;
    entry.writable = false;
    mmio_[at] = entry;
}

void Cpu::map_stream(uint32_t address, uint32_t enable_address,
                     uint32_t enable_mask) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    // Registered in `mmio_` as well, so `is_mapped` sees it and a read answers
    // this entry's value, which stays zero. The stream table alone would make
    // the address respond to writes and fault on reads.
    Mapped entry;
    entry.target = at;
    entry.source = at;
    mmio_[at] = entry;

    Stream stream;
    stream.enable = enable_address & ~3u;
    stream.enable_mask = enable_mask;
    streams_[at] = stream;
}

void Cpu::map_counter(uint32_t address, uint32_t instructions_per_tick,
                      unsigned width) {
    const uint32_t at = address & ~3u;
    forget_input(at);
    // Registered in `mmio_` too, so `is_mapped` sees it and a write lands
    // somewhere harmless. TIMERAWL is "RO" per pico-sdk's timer.h, and a write
    // to it is ignored rather than refused, which is what the part does.
    //
    // **No `writable = false` here, and it was there until mutation testing
    // removed it.** A counter's read is served from `counters_` before the
    // stored-word path is reached, so the word a write lands in is never read
    // back -- the flag changed nothing observable. That is the same argument
    // `map_mirror` makes about itself, and the same conclusion the `read_only`
    // flag reached before it was deleted.
    Mapped entry;
    entry.target = at;
    entry.source = at;
    mmio_[at] = entry;

    // Zero would divide by zero on the first read. A board asking for a
    // counter that never advances has asked for the hang this exists to
    // prevent, so it is corrected to the fastest legal rate rather than
    // honoured.
    Counter counter;
    counter.instructions_per_tick =
        instructions_per_tick == 0 ? 1u : instructions_per_tick;
    counter.origin = executed_;
    // `1u << 32` is undefined, so the whole word is spelled rather than
    // shifted to.
    counter.mask = width == 0 || width >= 32 ? 0xFFFFFFFFu
                                             : (1u << width) - 1;
    counters_[at] = counter;
}

void Cpu::map_input(uint32_t address, uint32_t out_address,
                    uint32_t enable_address, uint32_t pad_base,
                    uint32_t pad_stride, uint32_t pads, uint32_t connect_mask,
                    uint32_t connect_value, uint32_t pull_mask,
                    uint32_t pull_up_value) {
    const uint32_t at = address & ~3u;
    // Registered in `mmio_` too, so `is_mapped` sees it; `mmio_read` asks
    // `inputs_` first, and a write lands in a word that ignores it, as a
    // read-only register's does. A stream or counter here is replaced, as
    // mapping anything over an input replaces the input.
    streams_.erase(at);
    counters_.erase(at);
    Mapped entry;
    entry.target = at;
    entry.source = at;
    entry.writable = false;
    mmio_[at] = entry;

    Input input;
    input.out = out_address & ~3u;
    input.enable = enable_address & ~3u;
    input.pad_base = pad_base;
    input.pad_stride = pad_stride;
    input.pads = pads;
    input.connect_mask = connect_mask;
    input.connect_value = connect_value;
    input.pull_mask = pull_mask;
    input.pull_up_value = pull_up_value;
    // Assigned whole, so mapping the same address again forgets its drive.
    inputs_[at] = input;
}

bool Cpu::drive_input(uint32_t address, uint32_t driven, uint32_t levels) {
    const auto found = inputs_.find(address & ~3u);
    if (found == inputs_.end()) {
        return false;
    }
    found->second.driven = driven;
    found->second.levels = levels;
    return true;
}

bool Cpu::input_levels(const Input& input, uint32_t address,
                       uint32_t& out) const {
    // A source that is itself an input is refused rather than read: an
    // input over itself, or two over each other, would recurse until the
    // stack ran out.
    const auto source = [this](uint32_t at, uint32_t& word) {
        return inputs_.find(at & ~3u) == inputs_.end() && mmio_read(at, word);
    };
    uint32_t out_word = 0;
    uint32_t enable_word = 0;
    if (!source(input.out, out_word) || !source(input.enable, enable_word)) {
        note_fault(address, false);
        return false;
    }
    uint32_t value = 0;
    for (uint32_t pin = 0; pin < 32; ++pin) {
        const uint32_t bit = 1u << pin;
        if ((input.pads & bit) == 0) {
            continue;
        }
        uint32_t pad = 0;
        if (!source(input.pad_base + pin * input.pad_stride, pad)) {
            // Named at the input register, the address the instruction used:
            // `mmio_read` may have recorded the pad's own address on the way,
            // and this replaces it.
            note_fault(address, false);
            return false;
        }
        if ((pad & input.connect_mask) != input.connect_value) {
            continue;
        }
        if ((enable_word & bit) != 0) {
            value |= out_word & bit;
        } else if ((input.driven & bit) != 0) {
            value |= input.levels & bit;
        } else if ((pad & input.pull_mask) == input.pull_up_value) {
            value |= bit;
        }
    }
    out = value;
    return true;
}

bool Cpu::is_plain_word(uint32_t address) const {
    const uint32_t at = address & ~3u;
    const auto found = mmio_.find(at);
    if (found == mmio_.end() || counters_.count(at) != 0 ||
        streams_.count(at) != 0) {
        return false;
    }
    const Mapped& entry = found->second;
    return entry.target == at && entry.source == at &&
           entry.op == WriteOp::Store && !entry.field && !entry.invert &&
           entry.readable && entry.writable && entry.mask == 0xFFFFFFFFu;
}

bool Cpu::map_compare(uint32_t counter, uint32_t compare, uint32_t event,
                      unsigned irq, uint32_t enable, uint32_t enable_mask) {
    if (counters_.count(counter & ~3u) == 0 || !is_plain_word(compare) ||
        !is_plain_word(event) || !is_plain_word(enable) ||
        irq >= nvic_lines()) {
        return false;
    }
    Compare attached;
    attached.counter = counter & ~3u;
    attached.compare = compare & ~3u;
    attached.event = event & ~3u;
    attached.enable = enable & ~3u;
    attached.enable_mask = enable_mask;
    attached.irq = irq;
    compares_.push_back(attached);
    return true;
}

bool Cpu::map_overflow(uint32_t counter, uint32_t event, unsigned irq,
                       uint32_t enable, uint32_t enable_mask) {
    if (counters_.count(counter & ~3u) == 0 || !is_plain_word(event) ||
        !is_plain_word(enable) || irq >= nvic_lines()) {
        return false;
    }
    Compare attached;
    attached.counter = counter & ~3u;
    attached.event = event & ~3u;
    attached.enable = enable & ~3u;
    attached.enable_mask = enable_mask;
    attached.irq = irq;
    attached.overflow = true;
    compares_.push_back(attached);
    return true;
}

bool Cpu::map_counter_tasks(uint32_t counter, uint32_t start, uint32_t stop,
                            uint32_t clear) {
    const uint32_t at = counter & ~3u;
    const uint32_t words[] = {start & ~3u, stop & ~3u, clear & ~3u};
    const auto found = counters_.find(at);
    if (found == counters_.end() || words[0] == at || words[1] == at ||
        words[2] == at || words[0] == words[1] || words[0] == words[2] ||
        words[1] == words[2]) {
        return false;
    }
    const TaskKind kinds[] = {TaskKind::Start, TaskKind::Stop, TaskKind::Clear};
    for (int i = 0; i < 3; ++i) {
        forget_input(words[i]);
        streams_.erase(words[i]);
        counters_.erase(words[i]);
        Mapped entry;
        entry.target = words[i];
        entry.source = words[i];
        entry.readable = false;
        mmio_[words[i]] = entry;
        tasks_[words[i]] = Task{at, kinds[i]};
    }
    found->second.held = 0;
    found->second.running = false;
    return true;
}

uint32_t Cpu::count(const Counter& counter) const {
    const uint64_t ticks =
        counter.running
            ? (executed_ - counter.origin) / counter.instructions_per_tick
            : 0;
    return (counter.held + static_cast<uint32_t>(ticks)) & counter.mask;
}

void Cpu::trigger(const Task& task) {
    const auto found = counters_.find(task.counter);
    if (found == counters_.end()) {
        return;  // Something else has been mapped over the counter.
    }
    Counter& counter = found->second;
    counter.held = task.kind == TaskKind::Clear ? 0 : count(counter);
    // Every task restarts the tick in progress, as START and CLEAR restart
    // the part's prescaler (PS v1.7, §6.22.2).
    counter.origin = executed_;
    if (task.kind != TaskKind::Clear) {
        counter.running = task.kind == TaskKind::Start;
    }
}

void Cpu::end_step(bool retired) {
    stepping_ = false;
    if (retired) {
        note_executed();
    }
    // Empty on a fault: a store that faults is refused before any word of it
    // is written.
    for (const Task& task : pending_tasks_) {
        trigger(task);
    }
    pending_tasks_.clear();
}

bool Cpu::compare_serves(const Compare& attached) const {
    return (attached.overflow || is_plain_word(attached.compare)) &&
           is_plain_word(attached.event) && is_plain_word(attached.enable);
}

void Cpu::tick_compares() {
    for (const Compare& attached : compares_) {
        const auto counter = counters_.find(attached.counter);
        if (counter == counters_.end()) {
            continue;
        }
        // `executed_` was incremented before this runs, so `elapsed` is at
        // least 1 and, while the counter runs, is a multiple of the rate
        // exactly when the value a read answers moved on this instruction. A
        // count that did not move did not *become* anything, which is what
        // keeps a CC written equal to the current count from firing --
        // nRF52840 PS v1.7, §6.22.7.
        //
        // The part says a CC written to COUNTER + 1 in the cycle the counter
        // moves "may not" fire; here it does. Nothing written against the
        // part can depend on a "may not".
        const uint64_t elapsed = executed_ - counter->second.origin;
        if (!counter->second.running ||
            elapsed % counter->second.instructions_per_tick != 0) {
            continue;
        }
        const uint32_t value = count(counter->second);
        // Asked only once the count moved, so a tick that cannot match costs
        // no lookups. A word mapped over since `map_compare` is skipped
        // rather than written: see `compare_serves`.
        if (!compare_serves(attached)) {
            continue;
        }
        // An overflow's CC is 0: a count that moved to 0 wrapped.
        const uint32_t cc = attached.overflow
                                ? 0u
                                : mmio_.find(attached.compare)->second.value;
        if (cc != value) {
            continue;
        }
        const auto event = mmio_.find(attached.event);
        const auto enable = mmio_.find(attached.enable);
        // The event is set whatever INTEN says: INTEN gates the interrupt,
        // not the event (§6.22.9). A line not yet enabled at the NVIC stays
        // pending until it is, as on the part.
        event->second.value = 1;
        if ((enable->second.value & attached.enable_mask) != 0) {
            scs_.irq_pending[attached.irq / 32] |= 1u << (attached.irq % 32);
        }
    }
}

void Cpu::pend_gated_compares(uint32_t written) {
    for (const Compare& attached : compares_) {
        if (attached.enable != written || !compare_serves(attached)) {
            continue;
        }
        const auto event = mmio_.find(attached.event);
        const auto enable = mmio_.find(attached.enable);
        // Only the gate's write is a level change this looks at. A write of 1
        // to the event word with the gate already set is the same level by
        // the other input, and nothing has asked for it yet.
        if (event->second.value == 0 ||
            (enable->second.value & attached.enable_mask) == 0) {
            continue;
        }
        scs_.irq_pending[attached.irq / 32] |= 1u << (attached.irq % 32);
    }
}

const std::vector<uint8_t>& Cpu::stream(uint32_t address) const {
    static const std::vector<uint8_t> none;
    const auto found = streams_.find(address & ~3u);
    return found == streams_.end() ? none : found->second.bytes;
}

bool Cpu::is_mapped(uint32_t address) const {
    // The System Control Space is checked first and is always present: it is
    // part of the processor rather than of the board, so there is no core
    // without it and no board that can install one over it.
    return in_system_control(address) || mmio_.find(address & ~3u) != mmio_.end();
}

bool Cpu::mmio_read(uint32_t address, uint32_t& out) const {
    if (in_system_control(address)) {
        return scs_read(address, out);
    }
    const auto found = mmio_.find(address & ~3u);
    if (found == mmio_.end()) {
        return false;
    }
    // An input, like a counter, derives its answer rather than storing one.
    const auto input = inputs_.find(address & ~3u);
    if (input != inputs_.end()) {
        return input_levels(input->second, address, out);
    }
    // A counter derives its answer rather than storing one, so it is checked
    // before the stored-value path below.
    const auto counter = counters_.find(address & ~3u);
    if (counter != counters_.end()) {
        out = count(counter->second);
        return true;
    }

    const Mapped& entry = found->second;
    if (!entry.readable) {
        // The architecture's answer, not an absence. See `map_alias`.
        out = 0;
        return true;
    }
    // One hop only. A mirror of a mirror would need a loop, and a loop needs a
    // cycle check; nothing has asked for it, so the shape that cannot loop is
    // the one that ships.
    uint32_t value = entry.value;
    if (entry.source != (address & ~3u)) {
        const auto origin = mmio_.find(entry.source);
        if (origin == mmio_.end()) {
            // A mirror whose source was never mapped. Faulting is right: it is
            // a mistake in the board description, and answering zero would be
            // the silent-hang failure this whole design refuses.
            note_fault(address, false);
            return false;
        }
        value = origin->second.value;
    }
    if (entry.field) {
        const auto owner = mmio_.find(entry.target);
        if (owner == mmio_.end()) {
            // A field whose register was never mapped: a board description
            // mistake, faulted for the reason the mirror's is above.
            note_fault(address, false);
            return false;
        }
        value = (value & ~1u) | ((owner->second.value >> entry.shift) & 1u);
    }
    if (entry.invert) {
        value = ~value;
    }
    out = value & entry.mask;
    return true;
}

bool Cpu::mmio_accepts(uint32_t address, uint32_t value, uint32_t byte_mask) const {
    if (in_system_control(address)) {
        // A keyed AIRCR write asking for a reset is **refused**, so the step
        // stops naming AIRCR -- see `kAircrResetRequests` for why neither
        // taking it nor ignoring it is right. Only a whole-word write carries
        // VECTKEY, and Armv6-M reserves VECTRESET, so bit 0 there is an
        // ordinary keyed write (DDI0419 B3.2.6). Every other SCS word takes
        // every write.
        const uint32_t requests = profile_ == Profile::V7EM ? kAircrResetRequests
                                                            : kAircrResetRequestsV6m;
        if ((address & ~3u) == kScbAircr && byte_mask == 0xFFFFFFFFu &&
            (value >> 16) == kAircrVectKey && (value & requests) != 0) {
            // Noted as a reset request, not a fault, so `step` can say which
            // it was (OH-327).
            note_reset_request(address);
            return false;
        }
        return true;
    }
    const uint32_t at = address & ~3u;
    const auto found = mmio_.find(at);
    if (found == mmio_.end()) {
        return false;
    }
    const auto stream = streams_.find(at);
    if (stream != streams_.end()) {
        if (mmio_.find(stream->second.enable) == mmio_.end()) {
            // The gate register was never mapped. A board description mistake,
            // and faulting says so; capturing regardless would print bytes a
            // real part would have discarded.
            note_fault(address, false);
            return false;
        }
        return true;
    }
    if (!found->second.writable) {
        // A read-only register ignores the write, as hardware does. See
        // `map_constant`. Ignoring is accepting: nothing is refused.
        return true;
    }
    if (mmio_.find(found->second.target) == mmio_.end()) {
        // An alias or a field whose target was never mapped, faulted for the
        // reason the stream's gate is above.
        note_fault(address, false);
        return false;
    }
    return true;
}

bool Cpu::mmio_write(uint32_t address, uint32_t value, uint32_t byte_mask) {
    // Asked first, and then only acted on: every lookup below that could
    // miss has already been answered by `mmio_accepts`, which is the one
    // place a mapped word refuses (OH-292).
    if (!mmio_accepts(address, value, byte_mask)) {
        return false;
    }
    if (in_system_control(address)) {
        return scs_write(address, value, byte_mask);
    }
    const uint32_t at = address & ~3u;
    const auto found = mmio_.find(at);

    // A stream is checked before the word behaviours, because it is not one:
    // its write appends rather than stores, and falling through would latch
    // the byte into a register nobody reads.
    const auto stream = streams_.find(at);
    if (stream != streams_.end()) {
        const auto gate = mmio_.find(stream->second.enable);
        if ((gate->second.value & stream->second.enable_mask) != 0) {
            stream->second.bytes.push_back(static_cast<uint8_t>(value >> 0));
        }
        // Writing to a disabled transmitter is not an error on the part, so
        // the access succeeds and the byte goes nowhere -- which is what the
        // hardware does with it.
        return true;
    }

    const auto task = tasks_.find(at);
    if (task != tasks_.end()) {
        if ((value & 1u) == 0) {
            return true;
        }
        if (stepping_) {
            pending_tasks_.push_back(task->second);
        } else {
            trigger(task->second);
        }
        return true;
    }

    const Mapped& entry = found->second;
    if (!entry.writable) {
        return true;
    }
    const auto target = mmio_.find(entry.target);
    if (entry.field) {
        // The word keeps its own fields and the bit goes to its owner. A write
        // that did not address byte 0 did not address the bit, so the owner is
        // left alone -- a `STRB` to `PIN_CNF`'s PULL byte must not turn a pin
        // into an input.
        uint32_t& own = found->second.value;
        own = (own & ~byte_mask) | (value & byte_mask);
        if ((byte_mask & 1u) != 0) {
            const uint32_t bit = 1u << entry.shift;
            uint32_t& owned = target->second.value;
            owned = (value & 1u) != 0 ? (owned | bit) : (owned & ~bit);
        }
        return true;
    }
    // `value` always arrives already confined to `byte_mask`: the sub-word
    // accessors shift the byte or halfword into place and leave the rest zero,
    // and the word path passes a full mask. So set, clear and xor need no
    // masking of their own -- a byte contributing zero is the identity for all
    // three, which is the property that makes a partial write to an atomic
    // alias mean what it says.
    //
    // **Store is the exception, and the only reason the mask is a parameter.**
    // It has to preserve the bytes it does not address; without the mask a
    // `STRB` would zero the other three. Masking the other three ops as well
    // was written first and mutation testing found it dead -- deleting it
    // changed nothing observable, the same way the `read_only` flag on
    // `map_mirror` did before it was removed.
    uint32_t& stored = target->second.value;
    switch (entry.op) {
        case WriteOp::Store:
            stored = (stored & ~byte_mask) | (value & byte_mask);
            break;
        case WriteOp::Set: stored |= value; break;
        case WriteOp::Clear: stored &= ~value; break;
        case WriteOp::Xor: stored ^= value; break;
    }
    pend_gated_compares(entry.target);
    return true;
}

const std::vector<uint8_t>* Cpu::region_for(uint32_t address, uint32_t bytes,
                                            uint32_t& offset) const {
    for (const Extra& region : regions_) {
        if (contains(Region{region.base, region.size}, address, bytes, offset)) {
            return &region.bytes;
        }
    }
    note_fault(address, false);
    return nullptr;
}

bool Cpu::executable_at(uint32_t address) const {
    for (const Extra& region : regions_) {
        uint32_t offset = 0;
        if (contains(Region{region.base, region.size}, address, 2, offset)) {
            return region.executable;
        }
    }
    // Not in any region. The fetch will fault on the read anyway; saying
    // "executable" here keeps this function about permission rather than
    // about existence.
    return true;
}

std::vector<uint8_t>* Cpu::region_for(uint32_t address, uint32_t bytes,
                                      uint32_t& offset) {
    // The const overload holds the logic; this one casts its result rather
    // than repeating the map, so the two cannot drift.
    const Cpu* self = this;
    return const_cast<std::vector<uint8_t>*>(self->region_for(address, bytes, offset));
}

bool Cpu::in_range(uint32_t address, uint32_t bytes) const {
    uint32_t offset = 0;
    return region_for(address, bytes, offset) != nullptr;
}

bool Cpu::read_word(uint32_t address, uint32_t& out) const {
    // MMIO is checked before the regions, not after, so a mapped register
    // cannot be shadowed by a region that happens to cover it.
    if (is_mapped(address)) {
        return mmio_read(address, out);
    }
    uint32_t offset = 0;
    const std::vector<uint8_t>* region = region_for(address, 4, offset);
    if (region == nullptr) {
        return false;
    }
    // Byte at a time, little-endian, rather than casting to a uint32_t*. The
    // cast is an alignment fault on some targets and a strict-aliasing
    // violation on all of them.
    out = static_cast<uint32_t>((*region)[offset]) |
          (static_cast<uint32_t>((*region)[offset + 1]) << 8) |
          (static_cast<uint32_t>((*region)[offset + 2]) << 16) |
          (static_cast<uint32_t>((*region)[offset + 3]) << 24);
    return true;
}

bool Cpu::write_word(uint32_t address, uint32_t value) {
    if (is_mapped(address)) {
        return mmio_write(address, value);
    }
    uint32_t offset = 0;
    std::vector<uint8_t>* region = region_for(address, 4, offset);
    if (region == nullptr) {
        return false;
    }
    (*region)[offset] = static_cast<uint8_t>(value);
    (*region)[offset + 1] = static_cast<uint8_t>(value >> 8);
    (*region)[offset + 2] = static_cast<uint8_t>(value >> 16);
    (*region)[offset + 3] = static_cast<uint8_t>(value >> 24);
    return true;
}

bool Cpu::accepts_word(uint32_t address, uint32_t value) const {
    // The same two doors `write_word` takes, in the same order, so a mapped
    // register cannot be judged by a region that happens to cover it.
    if (is_mapped(address)) {
        return mmio_accepts(address, value, 0xFFFFFFFFu);
    }
    return in_range(address, 4);
}

bool Cpu::write_words(uint32_t address, const uint32_t* values, size_t count) {
    for (size_t i = 0; i < count; ++i) {
        if (!accepts_word(address + 4u * static_cast<uint32_t>(i), values[i])) {
            return false;
        }
    }
    // Every word said yes, and none of these writes can change another's
    // answer -- see `accepts_word` -- so a refusal here is a bug in this
    // file, asserted as `write_byte` asserts its range rather than returned
    // as a fault that would have left the earlier words written.
    for (size_t i = 0; i < count; ++i) {
        const bool written = write_word(address + 4u * static_cast<uint32_t>(i), values[i]);
        assert(written && "write_words asked every word first");
        (void)written;
    }
    return true;
}

// The four sub-word accessors below check `is_mapped` first, exactly as the
// word pair does. They did not, and the gap was invisible for as long as
// nothing needed it: every peripheral modelled here was word-accessed, so
// `LDRB` from a mapped register faulted with a message about leaving the
// modelled memory -- for an address the board had explicitly mapped. A UART
// data register is the first one firmware reaches a byte at a time.

bool Cpu::read_halfword(uint32_t address, uint16_t& out) const {
    if (is_mapped(address)) {
        uint32_t word = 0;
        if (!mmio_read(address, word)) {
            return false;
        }
        out = static_cast<uint16_t>(word >> ((address & 2u) * 8u));
        return true;
    }
    uint32_t offset = 0;
    const std::vector<uint8_t>* region = region_for(address, 2, offset);
    if (region == nullptr) {
        return false;
    }
    out = static_cast<uint16_t>((*region)[offset] |
                                (static_cast<uint16_t>((*region)[offset + 1]) << 8));
    return true;
}

bool Cpu::write_halfword(uint32_t address, uint16_t value) {
    if (is_mapped(address)) {
        const uint32_t shift = (address & 2u) * 8u;
        return mmio_write(address, static_cast<uint32_t>(value) << shift,
                          static_cast<uint32_t>(0xFFFFu) << shift);
    }
    uint32_t offset = 0;
    std::vector<uint8_t>* region = region_for(address, 2, offset);
    if (region == nullptr) {
        return false;
    }
    (*region)[offset] = static_cast<uint8_t>(value);
    (*region)[offset + 1] = static_cast<uint8_t>(value >> 8);
    return true;
}

bool Cpu::read_byte_checked(uint32_t address, uint8_t& out) const {
    if (is_mapped(address)) {
        uint32_t word = 0;
        if (!mmio_read(address, word)) {
            return false;
        }
        out = static_cast<uint8_t>(word >> ((address & 3u) * 8u));
        return true;
    }
    uint32_t offset = 0;
    const std::vector<uint8_t>* region = region_for(address, 1, offset);
    if (region == nullptr) {
        return false;
    }
    out = (*region)[offset];
    return true;
}

bool Cpu::write_byte_checked(uint32_t address, uint8_t value) {
    if (is_mapped(address)) {
        const uint32_t shift = (address & 3u) * 8u;
        return mmio_write(address, static_cast<uint32_t>(value) << shift,
                          static_cast<uint32_t>(0xFFu) << shift);
    }
    uint32_t offset = 0;
    std::vector<uint8_t>* region = region_for(address, 1, offset);
    if (region == nullptr) {
        return false;
    }
    (*region)[offset] = value;
    return true;
}

uint8_t Cpu::read_byte(uint32_t address) const {
    uint8_t value = 0;
    // The return value is dropped deliberately, and the assert is why that is
    // safe rather than the zero-on-failure this file otherwise refuses. Both
    // callers -- the ABI's block functions -- range-check the whole span
    // first, so reaching here out of range is a bug in this file, not bad
    // input. Returning a silent zero would make it look like data.
    const bool present = read_byte_checked(address, value);
    assert(present && "read_byte is unchecked; callers must range-check first");
    (void)present;
    return value;
}

void Cpu::write_byte(uint32_t address, uint8_t value) {
    const bool present = write_byte_checked(address, value);
    assert(present && "write_byte is unchecked; callers must range-check first");
    (void)present;
}

}  // namespace cortexm0
