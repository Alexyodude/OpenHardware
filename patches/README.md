# Patches to PICSimLab

Changes this project needs in upstream's C++, kept as diffs rather than as a
copy of the files they change.

## Licence

**These patches are licensed under the GNU General Public License, version 2
or (at your option) any later version -- not MIT.** A diff against a GPL file is a
derivative of it, and the rest of this repository being MIT does not change
that. `LICENSE` covers the repository's own code; this directory is the stated
exception, and `tools/check_licenses.py` enforces the split rather than
trusting anyone to remember it.

That is not a problem to solve. It is the honest description of what a patch
to somebody else's GPL source is.

## Why patches and not a fork

This repository used to *be* a fork, carrying all of PICSimLab so that one
enum member could be added to one header. A patch file states the same change
in 24 lines, is reviewable at a glance, and cannot drift silently the way a
vendored tree does. See `docs/picsimlab-reference.md`.

## Applying them

    tools/apply_patches.sh                    # uses the resolved reference
    tools/apply_patches.sh /path/to/picsimlab # or an explicit checkout

The script refuses to apply a patch twice and refuses to apply to a dirty
tree, so a half-applied checkout is not a state you can reach by accident.

## The patches

### `0001-board-arch-x86.patch`

Adds `ARCH_X86` to the architecture enum in `src/lib/board.h`, for the x86-16
core (`i8086.int.arch-enum` in `docs/features/i8086.md`).

`MGetArchitecture()` is a pure virtual returning one of these values, so a new
architecture cannot be added without extending the enum. There is no registry
and no extension point: this is the one edit the i8086 work cannot avoid.

`ARCH_X86` is its own one-member enum, `ARCH_UNKNOWN + 1`, a few lines below
upstream's and out of the reach of the patch's context lines. That is not
tidiness. The first cut put `ARCH_X86` inside upstream's enum, before
`ARCH_UNKNOWN`. Upstream then added `ARCH_ESP32` to that same line, and the
patch stopped applying: CI's "patches still apply" failed on every run from
then on. Placed outside the enum, the line applies to the reference this
repository is checked against and to upstream after `ARCH_ESP32` alike, and an
architecture upstream adds later moves `ARCH_X86` up with it rather than
colliding.

It also renumbers nothing upstream has. This was checked before the first cut:
`ARCH_*` values appear only as symbolic return values from `MGetArchitecture()`
implementations across `src/sim_backend/` and
`src/boards/board_Breadboard.cc`, and are never serialised. A `.pzw` workspace
is a zip storing board and processor **by name**, so no integer is saved that
`ARCH_X86`'s value changing between upstream versions could invalidate.

**This patch should not be permanent.** One enum member is an obvious upstream
contribution. Offering it to `lcgamboa/picsimlab` would retire this file and
leave the project with no patches at all, which is the goal.

### `0002-bsim-i8086-board-x86.patch`

Adds an `x86` board to PICSimLab, driven by this repository's 8086 core
(`i8086.int.bsim-skeleton` and `i8086.int.board-skeleton` in
`docs/features/i8086.md`). Applied after 0001, whose `ARCH_X86` it returns.

It adds files and edits none: a backend in `src/sim_backend/bsim_i8086.{h,cc}`,
a board in `src/boards/board_x86.{h,cc}`, and the board's picture and image
map in `share/boards/x86/`. Upstream's makefile already globs
`sim_backend/bsim*.cc` and `boards/board*.cc`, so nothing else changes.

**The core is loaded, not linked.** libi8086 is MIT and this patch is GPL, so
the backend opens it at run time with `dlopen` (`LoadLibrary` on Windows), the
way `bsim_qemu` opens QEMU, and the core stays a separate component. It looks
in the same place QEMU's libraries live: `<lib path>/i8086/libi8086.so` on
Linux, `<executable dir>/lib/i8086/i8086.dll` on Windows, where
`tools/build_core.py` puts the DLL under that name. A library that is missing,
lacks a symbol, or reports an ABI version other than the one in
`core/i8086/abi.h` is a named error from the board, never a crash: every call
that would reach the core checks for it first. So is one whose register
struct differs in size from the backend's copy of it.

**A reset waits for the simulation thread.** rcontrol's `reset` runs on
rcontrol's own thread, so the backend only records it, and the next step on
the simulation thread performs it; the core is never entered from two
threads. A stopped simulation does not step at all, though `sim stop` leaves a
timer tick already queued to arrive.

**The debug memory view is a mirror.** The core's memory sits behind its ABI,
and rcontrol reads the board's memory a byte at a time through a pointer. So
the backend keeps a 1 MB copy, refreshed with one bulk read whenever a step,
reset, load or erase may have changed it. `dumpr` shows the whole 20-bit
address space; `dumpf` shows the top 64K, physical `F0000`-`FFFFF`. The 8086
has no ROM of its own: "flash" on this board means the boot window, where the
reset vector and the image live, and nothing more.

**An image must carry its own reset jump.** An 8086 starts at `FFFF:0000`,
physical `FFFF0`, whatever the hex file says, so the loader ignores the start
address records (03 and 05) and an image has to put a far jump at `FFFF0`
itself. Memory is RAM and survives a reset, as it does on silicon.

**A bare `dumpr` prints 65,536 lines**, one per 16 bytes of the megabyte. Give
it an address and a length.

**This patch should go upstream with 0001.** It needs 0001's enum member and
nothing else, and the two together are a new board in upstream's own shape.
Offered as a pair, they would retire both files.

## Offered upstream, not applied

`patches/upstream/` holds diffs to the **other** projects PICSimLab builds
against. Each is written to be sent to that project's maintainer, and none is
ever applied here: `tools/apply_patches.sh` takes only the `*.patch` files at
the top of this directory. `tools/check_deltas.py` still holds each one to
this ledger, under a heading that names it as `upstream/<file>`.

### `upstream/lxrad_nogui-home-without-login.patch`

For `lcgamboa/lxrad_nogui`, the library PICSimLab's NOGUI build links. It is
cut against f109786.

`lxGetHomeDir`, `lxGetDocumentsDir` and `lxGetUserDataDir` in
`lib/lxutils.cc` build every path from `"/home/" + getlogin()`. A process
with no login session gets NULL from `getlogin()`, and that includes a CI
runner, a systemd service and a container. So every path is `/home//...`, and
PICSimLab_NOGUI aborts creating `/home//.picsimlab` before rcontrol is up
(x86-board-probe run 46991338271). The patch keeps the login name first, so a
desktop session sees no change. Only when `getlogin()` gives NULL or `""` does
the home directory come from `$HOME`, and failing that from
`getpwuid(getuid())`.

It was checked against upstream's own library, built from f109786 and linked
into a probe that prints the three paths. Run under `setsid` with no login
session, the unpatched library printed `/home//.picsimlab`. Patched, it
printed `$HOME/.picsimlab`, and the password database's home when `HOME` was
unset or empty.

**Until lxrad_nogui carries it, x86-board-probe.yml creates
`/home/.picsimlab` for the runner.** That step and this file go together once
upstream has the fix. The patch was sent as
https://github.com/lcgamboa/lxrad_NOGUI/pull/1.
