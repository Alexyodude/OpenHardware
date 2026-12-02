// OpenHardware — IEEE 754 binary32 arithmetic as FPv4-SP performs it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// Each function follows the ARM ARM's pseudocode of the same name (DDI0403E
// A2.5, "Floating-point data types and arithmetic"); softfloat.h says why the
// host FPU is not used. A real number here is a pair -- an integer significand
// and a power of two -- plus, where a result is not exact, a sticky bit. That
// is everything FPRound needs to know about `result`, so no `float` or
// `double` appears anywhere, and neither does `__int128`, which MSVC lacks.

#include "softfloat.h"

namespace cortexm0 {
namespace softfloat {
namespace {

/// FPType, from FPUnpack.
enum class Type { Zero, Nonzero, Infinity, QNaN, SNaN };

/// FPUnpack's (type, sign, value), with `value` as `mant * 2^exp`. A zero,
/// an infinity and a NaN carry no value; FPToFixed's use of the infinity's
/// 2^1000000 is handled where it is read.
struct Unpacked {
    Type type;
    bool sign;
    int exp;
    uint32_t mant;
};

bool is_nan(const Unpacked& u) {
    return u.type == Type::QNaN || u.type == Type::SNaN;
}

/// FPUnpack for N == 32.
///
/// FZ flushes a denormal to a zero of the SAME sign and raises IDC. The sign
/// matters: a flushed -denormal added to -0 is -0, not +0.
Unpacked unpack(uint32_t op, uint32_t& fpscr) {
    const bool sign = (op >> 31) != 0;
    const uint32_t exp8 = (op >> 23) & 0xFFu;
    const uint32_t frac = op & 0x7FFFFFu;
    if (exp8 == 0) {
        if (frac == 0) {
            return {Type::Zero, sign, 0, 0};
        }
        if ((fpscr & kFpscrFz) != 0) {
            fpscr |= kFpscrIdc;
            return {Type::Zero, sign, 0, 0};
        }
        return {Type::Nonzero, sign, -149, frac};
    }
    if (exp8 == 0xFF) {
        if (frac == 0) {
            return {Type::Infinity, sign, 0, 0};
        }
        return {(frac & 0x400000u) != 0 ? Type::QNaN : Type::SNaN, sign, 0, 0};
    }
    return {Type::Nonzero, sign, static_cast<int>(exp8) - 150, frac | 0x800000u};
}

/// FPUnpack for N == 16. FZ is not read: in ARMv7 a half-precision value is
/// never flushed, which is why a half denormal widens to an exact single
/// normal. AHP takes the top exponent away from infinities and NaNs and gives
/// it to ordinary numbers.
Unpacked unpack_half(uint16_t op, uint32_t fpscr) {
    const bool sign = (op >> 15) != 0;
    const uint32_t exp5 = (op >> 10) & 0x1Fu;
    const uint32_t frac = op & 0x3FFu;
    if (exp5 == 0) {
        if (frac == 0) {
            return {Type::Zero, sign, 0, 0};
        }
        return {Type::Nonzero, sign, -24, frac};
    }
    if (exp5 == 0x1F && (fpscr & kFpscrAhp) == 0) {
        if (frac == 0) {
            return {Type::Infinity, sign, 0, 0};
        }
        return {(frac & 0x200u) != 0 ? Type::QNaN : Type::SNaN, sign, 0, 0};
    }
    return {Type::Nonzero, sign, static_cast<int>(exp5) - 25, frac | 0x400u};
}

/// Index of the highest set bit of a non-zero `value`. A loop rather than
/// `__builtin_clzll`, which MSVC does not have.
int msb(uint64_t value) {
    int n = 0;
    while (value >> 1 != 0) {
        value >>= 1;
        ++n;
    }
    return n;
}

/// `value >> amount` for any `amount`, folding what falls off into `sticky`.
/// `>> 64` is undefined behaviour, and the alignments below ask for it
/// whenever two operands are far enough apart.
uint64_t shift_right_sticky(uint64_t value, int amount, bool& sticky) {
    if (amount <= 0) {
        return value;
    }
    if (amount >= 64) {
        sticky = sticky || value != 0;
        return 0;
    }
    sticky = sticky || (value & ((uint64_t{1} << amount) - 1)) != 0;
    return value >> amount;
}

Rounding rmode(uint32_t fpscr) {
    return static_cast<Rounding>((fpscr & kFpscrRMode) >> kFpscrRModeShift);
}

/// The parameters FPRound picks by N.
struct Format {
    int width;     // N
    int exp_bits;  // E
    int frac_bits; // F
    int min_exp;   // minimum_exp
};
constexpr Format kSingle = {32, 8, 23, -126};
constexpr Format kHalf = {16, 5, 10, -14};

uint32_t zero_of(bool sign, const Format& f) {
    return sign ? 1u << (f.width - 1) : 0u;
}

/// FPRound. `result` is `(sig + d) * 2^exp` for a `d` in (0, 1) when `sticky`
/// is set and 0 when it is not; `sig` must be non-zero.
///
/// A caller that sets `sticky` guarantees `sig` has at least F + 2 significant
/// bits, so every bit `d` stands for lies below the rounding position and can
/// only ever be "something non-zero below the half". Each operation below
/// keeps far more than that.
///
/// The shape is the pseudocode's on purpose. Tininess is `exponent <
/// minimum_exp` on the exact value, before any rounding -- the point on which
/// x86 differs -- and UFC needs tiny AND inexact, except under FZ, which
/// writes the zero and raises UFC alone: no IXC, though the result is plainly
/// inexact, because the pseudocode never reaches its Inexact test.
uint32_t round(bool sign, int exp, uint64_t sig, bool sticky, const Format& f,
               uint32_t& fpscr) {
    const int exponent = exp + msb(sig);
    // `N != 16`: FZ does not reach a half-precision result (VCVTB/VCVTT);
    // ARMv8 later gave half precision a flush bit of its own, FZ16.
    if ((fpscr & kFpscrFz) != 0 && f.width != 16 && exponent < f.min_exp) {
        fpscr |= kFpscrUfc;
        return zero_of(sign, f);
    }
    int biased_exp = exponent - f.min_exp + 1;
    if (biased_exp < 0) {
        biased_exp = 0;
    }
    // int_mant = RoundDown(mantissa * 2^F), where a denormal's mantissa is
    // read against minimum_exp rather than its own exponent.
    const int shift = exp - (biased_exp == 0 ? f.min_exp : exponent) + f.frac_bits;
    uint64_t int_mant;
    bool half_bit = false;
    bool below_half = sticky;
    if (shift >= 0) {
        int_mant = sig << shift;
    } else {
        const int n = -shift;
        if (n > 64) {
            int_mant = 0;
            below_half = below_half || sig != 0;
        } else {
            half_bit = ((n == 64 ? sig >> 63 : sig >> (n - 1)) & 1u) != 0;
            const uint64_t below = n == 1 ? 0 : sig & ((uint64_t{1} << (n - 1)) - 1);
            below_half = below_half || below != 0;
            int_mant = n == 64 ? 0 : sig >> n;
        }
    }
    bool inexact = half_bit || below_half;

    if (biased_exp == 0 && inexact) {
        fpscr |= kFpscrUfc;
    }

    bool round_up = false;
    bool overflow_to_inf = false;
    switch (rmode(fpscr)) {
    case Rounding::Nearest:
        round_up = half_bit && (below_half || (int_mant & 1u) != 0);
        overflow_to_inf = true;
        break;
    case Rounding::PlusInfinity:
        round_up = inexact && !sign;
        overflow_to_inf = !sign;
        break;
    case Rounding::MinusInfinity:
        round_up = inexact && sign;
        overflow_to_inf = sign;
        break;
    case Rounding::Zero:
        break;
    }
    if (round_up) {
        ++int_mant;
        if (int_mant == uint64_t{1} << f.frac_bits) {
            biased_exp = 1;  // rounded up from a denormal to the smallest normal
        }
        if (int_mant == uint64_t{1} << (f.frac_bits + 1)) {
            ++biased_exp;
            int_mant >>= 1;
        }
    }

    const uint32_t sign_bit = zero_of(sign, f);
    const uint32_t frac_mask = (1u << f.frac_bits) - 1;
    uint32_t result;
    if (f.width != 16 || (fpscr & kFpscrAhp) == 0) {
        if (biased_exp >= (1 << f.exp_bits) - 1) {
            const uint32_t inf = ((1u << f.exp_bits) - 1) << f.frac_bits;
            result = sign_bit | (overflow_to_inf ? inf : inf - 1);
            fpscr |= kFpscrOfc;
            inexact = true;
        } else {
            result = sign_bit | (static_cast<uint32_t>(biased_exp) << f.frac_bits) |
                     (static_cast<uint32_t>(int_mant) & frac_mask);
        }
    } else {
        // Alternative half precision has no infinity to overflow to, so it
        // saturates and calls that an Invalid Operation -- and, by clearing
        // `error`, explicitly not an Inexact one.
        if (biased_exp >= (1 << f.exp_bits)) {
            result = sign_bit | 0x7FFFu;
            fpscr |= kFpscrIoc;
            inexact = false;
        } else {
            result = sign_bit | (static_cast<uint32_t>(biased_exp) << f.frac_bits) |
                     (static_cast<uint32_t>(int_mant) & frac_mask);
        }
    }
    if (inexact) {
        fpscr |= kFpscrIxc;
    }
    return result;
}

/// FPProcessNaN for N == 32: the operand quietened, IOC if it was signalling,
/// and DN replaces whatever was chosen -- but only after IOC is decided, so a
/// signalling NaN still raises it under DN.
uint32_t process_nan(const Unpacked& u, uint32_t op, uint32_t& fpscr) {
    if (u.type == Type::SNaN) {
        fpscr |= kFpscrIoc;
    }
    if ((fpscr & kFpscrDn) != 0) {
        return kDefaultNaN;
    }
    return op | 0x400000u;
}

/// FPProcessNaNs: every signalling NaN outranks every quiet one, and within
/// each kind the first operand wins. So sNaN in op2 beats qNaN in op1.
bool process_nans(const Unpacked& u1, const Unpacked& u2, uint32_t op1, uint32_t op2,
                  uint32_t& result, uint32_t& fpscr) {
    if (u1.type == Type::SNaN) {
        result = process_nan(u1, op1, fpscr);
    } else if (u2.type == Type::SNaN) {
        result = process_nan(u2, op2, fpscr);
    } else if (u1.type == Type::QNaN) {
        result = process_nan(u1, op1, fpscr);
    } else if (u2.type == Type::QNaN) {
        result = process_nan(u2, op2, fpscr);
    } else {
        return false;
    }
    return true;
}

/// FPProcessNaNs3, the addend first.
bool process_nans3(const Unpacked& ua, const Unpacked& u1, const Unpacked& u2,
                   uint32_t opa, uint32_t op1, uint32_t op2, uint32_t& result,
                   uint32_t& fpscr) {
    if (ua.type == Type::SNaN) {
        result = process_nan(ua, opa, fpscr);
    } else if (u1.type == Type::SNaN) {
        result = process_nan(u1, op1, fpscr);
    } else if (u2.type == Type::SNaN) {
        result = process_nan(u2, op2, fpscr);
    } else if (ua.type == Type::QNaN) {
        result = process_nan(ua, opa, fpscr);
    } else if (u1.type == Type::QNaN) {
        result = process_nan(u1, op1, fpscr);
    } else if (u2.type == Type::QNaN) {
        result = process_nan(u2, op2, fpscr);
    } else {
        return false;
    }
    return true;
}

uint32_t infinity(bool sign) {
    return (sign ? 0x80000000u : 0u) | 0x7F800000u;
}

uint32_t invalid(uint32_t& fpscr) {
    fpscr |= kFpscrIoc;
    return kDefaultNaN;
}

/// The sign of an exact zero sum of non-zero terms: FPAdd and FPMulAdd both
/// give -0 under round-towards-minus-infinity and +0 otherwise.
uint32_t exact_zero(uint32_t fpscr) {
    return rmode(fpscr) == Rounding::MinusInfinity ? 0x80000000u : 0u;
}

/// `x + y` for two non-zero finite terms `sig * 2^exp`, each with its highest
/// set bit at or below bit 61, rounded once.
///
/// Both are first normalised to bit 61, so their low bits are zero and the
/// smaller one can shift right one place -- the only alignment under which
/// massive cancellation happens -- without losing anything. Any larger shift
/// leaves a difference above 2^60, so a bit lost to `sticky` is far below the
/// rounding position, as `round` requires. Borrowing one from a difference
/// with a sticky subtrahend keeps (sig, sticky) an honest description: the
/// true difference is then the borrowed value plus something in (0, 1).
uint32_t add_terms(bool sx, int ex, uint64_t mx, bool sy, int ey, uint64_t my,
                   uint32_t& fpscr) {
    const int nx = 61 - msb(mx);
    const int ny = 61 - msb(my);
    mx <<= nx;
    ex -= nx;
    my <<= ny;
    ey -= ny;
    if (ex < ey || (ex == ey && mx < my)) {
        const bool s = sx;
        sx = sy;
        sy = s;
        const int e = ex;
        ex = ey;
        ey = e;
        const uint64_t m = mx;
        mx = my;
        my = m;
    }
    bool sticky = false;
    my = shift_right_sticky(my, ex - ey, sticky);
    uint64_t sum;
    if (sx == sy) {
        sum = mx + my;
    } else {
        sum = mx - my - (sticky ? 1u : 0u);
        if (sum == 0 && !sticky) {
            return exact_zero(fpscr);
        }
    }
    return round(sx, ex, sum, sticky, kSingle, fpscr);
}

/// FPAdd, and FPSub when `negate2`. Subtraction is not addition of `neg(op2)`
/// from the outside: a NaN in op2 must come back with its own sign.
uint32_t add_or_sub(uint32_t op1, uint32_t op2, bool negate2, uint32_t& fpscr) {
    const Unpacked u1 = unpack(op1, fpscr);
    Unpacked u2 = unpack(op2, fpscr);
    uint32_t result;
    if (process_nans(u1, u2, op1, op2, result, fpscr)) {
        return result;
    }
    u2.sign = u2.sign != negate2;
    const bool inf1 = u1.type == Type::Infinity;
    const bool inf2 = u2.type == Type::Infinity;
    const bool zero1 = u1.type == Type::Zero;
    const bool zero2 = u2.type == Type::Zero;
    if (inf1 && inf2 && u1.sign != u2.sign) {
        return invalid(fpscr);
    }
    if (inf1 || inf2) {
        return infinity(inf1 ? u1.sign : u2.sign);
    }
    if (zero1 && zero2) {
        return u1.sign == u2.sign ? zero_of(u1.sign, kSingle) : exact_zero(fpscr);
    }
    if (zero1) {
        return round(u2.sign, u2.exp, u2.mant, false, kSingle, fpscr);
    }
    if (zero2) {
        return round(u1.sign, u1.exp, u1.mant, false, kSingle, fpscr);
    }
    return add_terms(u1.sign, u1.exp, u1.mant, u2.sign, u2.exp, u2.mant, fpscr);
}

/// floor(sqrt(value)) for any 64-bit value, digit by digit, so no host square
/// root and no floating point.
uint64_t isqrt(uint64_t value, bool& exact) {
    uint64_t root = 0;
    uint64_t rem = value;
    uint64_t bit = uint64_t{1} << 62;
    while (bit > value) {
        bit >>= 2;
    }
    while (bit != 0) {
        if (rem >= root + bit) {
            rem -= root + bit;
            root = (root >> 1) + bit;
        } else {
            root >>= 1;
        }
        bit >>= 2;
    }
    exact = rem == 0;
    return root;
}

/// FPToFixed's SatQ: `magnitude` with `negative`, clamped to `width` bits.
uint32_t saturate(bool negative, uint64_t magnitude, unsigned width, bool is_unsigned,
                  bool& overflow) {
    const uint64_t umax = (uint64_t{1} << width) - 1;
    const uint64_t smax = (uint64_t{1} << (width - 1)) - 1;
    overflow = false;
    if (is_unsigned) {
        if (negative && magnitude != 0) {
            overflow = true;
            return 0;
        }
        if (magnitude > umax) {
            overflow = true;
            return static_cast<uint32_t>(umax);
        }
        return static_cast<uint32_t>(magnitude);
    }
    if (!negative && magnitude > smax) {
        overflow = true;
        magnitude = smax;
    } else if (negative && magnitude > smax + 1) {
        overflow = true;
        magnitude = smax + 1;
    }
    // Two's complement by hand, then sign-extended past `width`.
    return static_cast<uint32_t>(negative ? 0 - magnitude : magnitude);
}

}  // namespace

uint32_t add(uint32_t op1, uint32_t op2, uint32_t& fpscr) {
    return add_or_sub(op1, op2, false, fpscr);
}

uint32_t sub(uint32_t op1, uint32_t op2, uint32_t& fpscr) {
    return add_or_sub(op1, op2, true, fpscr);
}

uint32_t mul(uint32_t op1, uint32_t op2, uint32_t& fpscr) {
    const Unpacked u1 = unpack(op1, fpscr);
    const Unpacked u2 = unpack(op2, fpscr);
    uint32_t result;
    if (process_nans(u1, u2, op1, op2, result, fpscr)) {
        return result;
    }
    const bool sign = u1.sign != u2.sign;
    const bool inf1 = u1.type == Type::Infinity;
    const bool inf2 = u2.type == Type::Infinity;
    const bool zero1 = u1.type == Type::Zero;
    const bool zero2 = u2.type == Type::Zero;
    if ((inf1 && zero2) || (zero1 && inf2)) {
        return invalid(fpscr);
    }
    if (inf1 || inf2) {
        return infinity(sign);
    }
    if (zero1 || zero2) {
        return zero_of(sign, kSingle);
    }
    // Two 24-bit significands make at most 48 bits: exact in a uint64.
    return round(sign, u1.exp + u2.exp, uint64_t{u1.mant} * u2.mant, false, kSingle,
                 fpscr);
}

uint32_t div(uint32_t op1, uint32_t op2, uint32_t& fpscr) {
    const Unpacked u1 = unpack(op1, fpscr);
    const Unpacked u2 = unpack(op2, fpscr);
    uint32_t result;
    if (process_nans(u1, u2, op1, op2, result, fpscr)) {
        return result;
    }
    const bool sign = u1.sign != u2.sign;
    const bool inf1 = u1.type == Type::Infinity;
    const bool inf2 = u2.type == Type::Infinity;
    const bool zero1 = u1.type == Type::Zero;
    const bool zero2 = u2.type == Type::Zero;
    if ((inf1 && inf2) || (zero1 && zero2)) {
        return invalid(fpscr);
    }
    if (inf1 || zero2) {
        if (!inf1) {
            fpscr |= kFpscrDzc;
        }
        return infinity(sign);
    }
    if (zero1 || inf2) {
        return zero_of(sign, kSingle);
    }
    // Normalise both to bit 23 first so a denormal divisor cannot starve the
    // quotient: (2^23..2^24) << 40 over (2^23..2^24) leaves at least 40 bits,
    // and the remainder says whether anything lies below them.
    uint64_t n = u1.mant;
    uint64_t d = u2.mant;
    int exp = u1.exp - u2.exp - 40;
    const int sn = 23 - msb(n);
    const int sd = 23 - msb(d);
    n <<= sn;
    d <<= sd;
    exp += sd - sn;
    const uint64_t q = (n << 40) / d;
    return round(sign, exp, q, (n << 40) % d != 0, kSingle, fpscr);
}

uint32_t sqrt(uint32_t op, uint32_t& fpscr) {
    const Unpacked u = unpack(op, fpscr);
    if (is_nan(u)) {
        return process_nan(u, op, fpscr);
    }
    if (u.type == Type::Zero) {
        return zero_of(u.sign, kSingle);  // sqrt(-0) is -0, not invalid
    }
    if (u.sign) {
        return invalid(fpscr);
    }
    if (u.type == Type::Infinity) {
        return infinity(false);
    }
    // Make the exponent even, then fill the radicand to bit 61 or 62 by an
    // even shift, so the root has at least 31 bits above its sticky.
    uint64_t m = u.mant;
    int exp = u.exp;
    if ((exp & 1) != 0) {
        m <<= 1;
        exp -= 1;
    }
    int s = 61 - msb(m);
    if ((s & 1) != 0) {
        --s;
    }
    m <<= s;
    exp -= s;
    bool exact;
    const uint64_t root = isqrt(m, exact);
    return round(false, exp / 2, root, !exact, kSingle, fpscr);
}

uint32_t mul_add(uint32_t addend, uint32_t op1, uint32_t op2, uint32_t& fpscr) {
    const Unpacked ua = unpack(addend, fpscr);
    const Unpacked u1 = unpack(op1, fpscr);
    const Unpacked u2 = unpack(op2, fpscr);
    const bool inf1 = u1.type == Type::Infinity;
    const bool inf2 = u2.type == Type::Infinity;
    const bool zero1 = u1.type == Type::Zero;
    const bool zero2 = u2.type == Type::Zero;
    uint32_t result;
    const bool done = process_nans3(ua, u1, u2, addend, op1, op2, result, fpscr);
    // A quiet NaN addend does not hide the product's own invalidity: inf * 0
    // is still IOC, and the answer is the default NaN, not the addend.
    if (ua.type == Type::QNaN && ((inf1 && zero2) || (zero1 && inf2))) {
        return invalid(fpscr);
    }
    if (done) {
        return result;
    }
    const bool infa = ua.type == Type::Infinity;
    const bool zeroa = ua.type == Type::Zero;
    const bool signp = u1.sign != u2.sign;
    const bool infp = inf1 || inf2;
    const bool zerop = zero1 || zero2;
    if ((inf1 && zero2) || (zero1 && inf2) || (infa && infp && ua.sign != signp)) {
        return invalid(fpscr);
    }
    if (infa || infp) {
        return infinity(infa ? ua.sign : signp);
    }
    if (zeroa && zerop) {
        return ua.sign == signp ? zero_of(ua.sign, kSingle) : exact_zero(fpscr);
    }
    if (zerop) {
        return round(ua.sign, ua.exp, ua.mant, false, kSingle, fpscr);
    }
    const uint64_t product = uint64_t{u1.mant} * u2.mant;
    const int product_exp = u1.exp + u2.exp;
    if (zeroa) {
        return round(signp, product_exp, product, false, kSingle, fpscr);
    }
    return add_terms(ua.sign, ua.exp, ua.mant, signp, product_exp, product, fpscr);
}

uint32_t compare(uint32_t op1, uint32_t op2, bool quiet_nan_exc, uint32_t& fpscr) {
    const Unpacked u1 = unpack(op1, fpscr);
    const Unpacked u2 = unpack(op2, fpscr);
    if (is_nan(u1) || is_nan(u2)) {
        if (u1.type == Type::SNaN || u2.type == Type::SNaN || quiet_nan_exc) {
            fpscr |= kFpscrIoc;
        }
        return kFpscrC | kFpscrV;
    }
    // Sign-magnitude to an ordered integer. A flushed denormal compares as the
    // zero it was read as, and both zeros map to 0, so +0 == -0.
    auto key = [](const Unpacked& u, uint32_t op) -> int64_t {
        const int64_t magnitude = u.type == Type::Zero ? 0 : (op & 0x7FFFFFFFu);
        return u.sign ? -magnitude : magnitude;
    };
    const int64_t k1 = key(u1, op1);
    const int64_t k2 = key(u2, op2);
    if (k1 == k2) {
        return kFpscrZ | kFpscrC;
    }
    return k1 < k2 ? kFpscrN : kFpscrC;
}

uint32_t to_fixed(uint32_t op, unsigned width, unsigned fraction_bits,
                  bool is_unsigned, bool round_zero, uint32_t& fpscr) {
    const Unpacked u = unpack(op, fpscr);
    if (is_nan(u)) {
        // FPUnpack's value for a NaN is 0.0, which converts to 0 exactly.
        fpscr |= kFpscrIoc;
        return 0;
    }
    const Rounding mode = round_zero ? Rounding::Zero : rmode(fpscr);
    // The pseudocode rounds the signed value with RoundDown and an error in
    // [0, 1). On the magnitude that is the same thing with the directed
    // modes swapped for a negative value, which is what this does.
    uint64_t magnitude = 0;
    bool inexact = false;
    bool huge = u.type == Type::Infinity;
    if (u.type == Type::Nonzero) {
        const int shift = u.exp + static_cast<int>(fraction_bits);
        if (shift >= 0) {
            // A 24-bit significand shifted past bit 40 is beyond any width's
            // range; stopping there keeps `<<` defined.
            if (shift > 40) {
                huge = true;
            } else {
                magnitude = uint64_t{u.mant} << shift;
            }
        } else {
            const int n = -shift;
            bool half = false;
            bool below = false;
            if (n > 32) {
                below = true;  // u.mant < 2^24, so all of it is below the half
            } else {
                const uint64_t mant = u.mant;  // `>> 32` on a uint32_t is undefined
                half = ((mant >> (n - 1)) & 1u) != 0;
                below = (mant & ((uint64_t{1} << (n - 1)) - 1)) != 0;
                magnitude = mant >> n;
            }
            inexact = half || below;
            bool up = false;
            switch (mode) {
            case Rounding::Nearest:
                up = half && (below || (magnitude & 1u) != 0);
                break;
            case Rounding::PlusInfinity:
                up = inexact && !u.sign;
                break;
            case Rounding::MinusInfinity:
                up = inexact && u.sign;
                break;
            case Rounding::Zero:
                break;
            }
            if (up) {
                ++magnitude;
            }
        }
    }
    bool overflow;
    const uint32_t result = saturate(u.sign, huge ? uint64_t{1} << 40 : magnitude,
                                     width, is_unsigned, overflow);
    if (overflow) {
        fpscr |= kFpscrIoc;
    } else if (inexact) {
        fpscr |= kFpscrIxc;
    }
    if (width == 16) {
        // SatQ produced 16 bits; the instruction writes them extended.
        return is_unsigned ? result & 0xFFFFu
                           : ((result & 0x8000u) != 0 ? result | 0xFFFF0000u
                                                      : result & 0xFFFFu);
    }
    return result;
}

uint32_t from_fixed(uint32_t op, unsigned width, unsigned fraction_bits,
                    bool is_unsigned, bool round_nearest, uint32_t& fpscr) {
    uint32_t bits = width == 16 ? op & 0xFFFFu : op;
    const uint32_t top = 1u << (width - 1);
    const bool negative = !is_unsigned && (bits & top) != 0;
    // The magnitude of the two's complement value, -2^(width-1) included.
    uint64_t magnitude = bits;
    if (negative) {
        magnitude = (uint64_t{1} << width) - bits;
    }
    if (magnitude == 0) {
        return 0;  // FPZero('0'): +0 whatever the mode
    }
    if (!round_nearest) {
        return round(negative, -static_cast<int>(fraction_bits), magnitude, false,
                     kSingle, fpscr);
    }
    // FixedToFP's `fpscr_val<23:22> = '00'` is on its own copy; the caller's
    // RMode is untouched and only the flags come back.
    uint32_t local = fpscr & ~kFpscrRMode;
    const uint32_t result =
        round(negative, -static_cast<int>(fraction_bits), magnitude, false, kSingle, local);
    fpscr |= local & ~kFpscrRMode;
    return result;
}

uint32_t half_to_single(uint16_t op, uint32_t& fpscr) {
    const Unpacked u = unpack_half(op, fpscr);
    if (is_nan(u)) {
        if (u.type == Type::SNaN) {
            fpscr |= kFpscrIoc;
        }
        if ((fpscr & kFpscrDn) != 0) {
            return kDefaultNaN;
        }
        // sign : '11111111 1' : operand<8:0> : Zeros(13) -- the payload kept,
        // the quiet bit set.
        return (u.sign ? 0x80000000u : 0u) | 0x7FC00000u |
               ((static_cast<uint32_t>(op) & 0x1FFu) << 13);
    }
    if (u.type == Type::Infinity) {
        return infinity(u.sign);
    }
    if (u.type == Type::Zero) {
        return zero_of(u.sign, kSingle);
    }
    // Exact: every half, AHP's included, is a single normal.
    return round(u.sign, u.exp, u.mant, false, kSingle, fpscr);
}

uint16_t single_to_half(uint32_t op, uint32_t& fpscr) {
    const Unpacked u = unpack(op, fpscr);
    const bool ahp = (fpscr & kFpscrAhp) != 0;
    if (is_nan(u)) {
        if (u.type == Type::SNaN || ahp) {
            fpscr |= kFpscrIoc;
        }
        if (ahp) {
            return 0;  // no NaN to write: Zeros(16), positive whatever the sign
        }
        if ((fpscr & kFpscrDn) != 0) {
            return 0x7E00u;
        }
        return static_cast<uint16_t>((u.sign ? 0x8000u : 0u) | 0x7E00u |
                                     ((op >> 13) & 0x1FFu));
    }
    if (u.type == Type::Infinity) {
        if (ahp) {
            fpscr |= kFpscrIoc;
            return static_cast<uint16_t>((u.sign ? 0x8000u : 0u) | 0x7FFFu);
        }
        return static_cast<uint16_t>((u.sign ? 0x8000u : 0u) | 0x7C00u);
    }
    if (u.type == Type::Zero) {
        return static_cast<uint16_t>(zero_of(u.sign, kHalf));
    }
    return static_cast<uint16_t>(round(u.sign, u.exp, u.mant, false, kHalf, fpscr));
}

}  // namespace softfloat
}  // namespace cortexm0
