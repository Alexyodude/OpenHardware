// OpenHardware — ask rp2040js what Armv6-M's MRS, MSR and barriers do (OH-365).
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// ## Why this is not the corpus
//
// `gen_armv6m_tests.mjs` samples one instruction at a time and compares r0-r15
// and the flags, and an `MSR PSP` or `MSR CONTROL` changes neither. So each
// case here is a short program that moves a special register into a general
// one before it ends, and what is compared is the registers at the end.
//
// ## What rp2040js is NOT asked
//
// Where it answers differently from DDI0419, and the core under test follows
// DDI0419, the case is left out here and held by hand in
// `tests/cortexm0/test_special_registers_v6m.py`, which names each one:
//
// - `MRS` of xPSR, EPSR or IEPSR: rp2040js reads the T bit, which B5.2.2 says
//   reads as zero. Its IAPSR, EAPSR and IEPSR are unimplemented and read 0.
// - `MSR` of xPSR: rp2040js writes IPSR from it; B5.2.3 ignores the write.
// - `MSR CONTROL` with nPRIV set: rp2040js models unprivileged Thread mode,
//   and the core under test has no such model and refuses the write.
// - Every unallocated SYSm: rp2040js warns and carries on.
//
// ## Steps
//
// rp2040js takes an exception at the top of `executeInstruction` and runs an
// instruction in the same call, where the core under test makes entry its own
// step (see gen_armv6m_exception.mjs). So nothing here counts steps: every
// program runs until PC reaches its final `b .`, and only that state is kept.
//
// Prints JSON on stdout. `test_special_registers_v6m.py` runs it wherever a
// built rp2040js exists and compares with the copy it records; where none
// does, that one test skips.
//
//   node tools/gen_armv6m_system.mjs

import { createRequire } from "node:module";
import { existsSync } from "node:fs";
import { join, resolve } from "node:path";

const require = createRequire(import.meta.url);

// Same resolution order and contract as the other rp2040js tools: no oracle
// is exit 3 and SKIPPED.
const SEARCH = [
  process.env.RP2040JS_ROOT,
  resolve(process.cwd(), "..", "rp2040js"),
  resolve(process.cwd(), "third_party", "rp2040js"),
].filter(Boolean);

function findOracle() {
  for (const root of SEARCH) {
    if (root && existsSync(join(root, "dist", "cjs", "rp2040.js"))) return root;
  }
  return null;
}

const root = findOracle();
if (!root) {
  console.error(
    "gen_armv6m_system: no built rp2040js found. SKIPPED.\n" +
      "  Looked in: " + SEARCH.join(", ") + "\n" +
      "  Fix: git clone https://github.com/wokwi/rp2040js ../rp2040js && " +
      "(cd ../rp2040js && npm install && npm run build)\n" +
      "  or set RP2040JS_ROOT."
  );
  process.exit(3);
}

const { RP2040 } = require(join(root, "dist", "cjs", "rp2040.js"));

// The test file's addresses, so the registers compare without translation.
// All of them are in the RP2040's SRAM and in the test's one flat region.
const CODE = 0x20001000;
const HANDLER = 0x20001800;
const VECTORS = 0x20008000;
const MSP0 = 0x2000c000;
const PSP0 = 0x2000e000;
const SVCALL = 11;

const B_SELF = 0xe7fe;
const mrs = (rd, sysm) => [0xf3ef, 0x8000 | (rd << 8) | sysm];
const msr = (sysm, rn) => [0xf380 | rn, 0x8800 | sysm];
const movFrom = (rd, rm) => 0x4600 | ((rd & 8) << 4) | (rm << 3) | (rd & 7);
const [APSR, IPSR, MSP, PSP, PRIMASK, CONTROL] = [0, 5, 8, 9, 16, 20];

/// Run `program` from CODE in Thread mode on the main stack until its final
/// `b .`, with `regs` loaded and `flags` in APSR; the registers after.
function run(program, regs = {}, flags = 0, handler = null) {
  const rp2040 = new RP2040();
  const core = rp2040.core;
  const code = [...program, B_SELF];
  code.forEach((h, i) => rp2040.writeUint16(CODE + 2 * i, h));
  const end = CODE + 2 * (code.length - 1);
  if (handler) {
    core.VTOR = VECTORS;
    rp2040.writeUint32(VECTORS + 4 * SVCALL, HANDLER | 1);
    handler.forEach((h, i) => rp2040.writeUint16(HANDLER + 2 * i, h));
  }
  for (let n = 0; n < 16; n++) core.registers[n] = 0;
  for (const [n, value] of Object.entries(regs)) core.registers[Number(n)] = value >>> 0;
  core.SP = MSP0;
  core.PC = CODE;
  core.APSR = flags;
  for (let i = 0; i < 64 && (core.PC & ~1) !== end; i++) core.executeInstruction();
  if ((core.PC & ~1) !== end) throw new Error("did not reach the end: 0x" + core.PC.toString(16));
  return {
    regs: Array.from({ length: 15 }, (_, n) => core.registers[n] >>> 0),
    flags: core.APSR >>> 0,
  };
}

const SENTINELS = { 0: 0x0a0a0a0a, 1: 0x1b1b1b1b, 2: 0x2c2c2c2c, 3: 0x3d3d3d3d };

console.log(JSON.stringify({
  oracle: "rp2040js",
  root,
  addresses: { code: CODE, handler: HANDLER, vectors: VECTORS, msp0: MSP0, psp0: PSP0 },
  // Every allocated register read once, from Thread mode on the main stack.
  reads: run(
    [0xb672, ...msr(PSP, 6), ...mrs(0, APSR), ...mrs(1, IPSR), ...mrs(2, PRIMASK),
     ...mrs(3, MSP), ...mrs(4, CONTROL), ...mrs(5, PSP)],
    { 6: PSP0 }, 0xa0000000,
  ),
  // APSR takes the flags and nothing else; PRIMASK takes bit 0; MSP is SP.
  writes: run(
    [...msr(APSR, 0), ...mrs(1, APSR), ...msr(PRIMASK, 2), ...mrs(3, PRIMASK),
     ...msr(PRIMASK, 4), ...mrs(5, PRIMASK), ...msr(MSP, 6), movFrom(7, 13)],
    { 0: 0x58000000, 2: 1, 4: 0xfffffffe, 6: MSP0 - 0x100 },
  ),
  // SPSEL moves Thread mode onto the process stack; a push lands there.
  control: run(
    [...msr(PSP, 0), ...msr(CONTROL, 1), ...mrs(3, CONTROL), ...mrs(4, MSP),
     ...mrs(5, PSP), 0xb404, movFrom(6, 13), ...mrs(7, PSP)],
    { 0: PSP0, 1: 2, 2: 0x5e5e5e5e },
  ),
  // The three barriers, and one with an option other than SY, change nothing.
  barriers: run(
    [0xf3bf, 0x8f4f, 0xf3bf, 0x8f5f, 0xf3bf, 0x8f6f, 0xf3bf, 0x8f5b],
    SENTINELS, 0x60000000,
  ),
  // An exception from the process stack: it stacks on PSP, the handler runs
  // on MSP with LR 0xFFFFFFFD, and its return goes back to PSP and SPSEL.
  psp_svc: run(
    [...msr(PSP, 0), ...msr(CONTROL, 1), 0xdf00, ...mrs(5, CONTROL), ...mrs(6, PSP),
     movFrom(7, 13)],
    { 0: PSP0, 1: 2 }, 0,
    [movFrom(8, 14), movFrom(9, 13), ...mrs(10, PSP), ...mrs(11, IPSR), 0x4770],
  ),
}, null, 2));
