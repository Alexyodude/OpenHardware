---
id: OH-389
title: build_compiler.py run on its own still stops at PlatformIO's 403, after its
  toolchains have compiled
status: done
priority: P2
owner: owner
created: '2026-12-24'
---

Left over from OH-378, which could not edit tools/build_compiler.py because OH-244 claims it. This waits on OH-244: do it once that ticket is done or lends the file.

OH-378 added tools/compiler_pins.py, which gets every pin of build_compiler.py, the one on PlatformIO's registry through PlatformIO Core, and tools/build_site.py calls it before anything compiles. A run of tools/build_compiler.py on its own does not go through it. With an empty third_party/compiler-cache, build() compiles the three toolchains first, then calls fetch_pinned on each of BUNDLE_PINS, and stops at CMSIS_ATMEL with HTTP 403, most of an hour in. Until this is done, run tools/compiler_pins.py first: build_compiler.py then finds every pin in its cache.

The change: build() gets every pin, BUNDLE_PINS and each toolchain's sources, before wasm_tools is called, and gets the registry's pin the way compiler_pins.fetch does. The simplest place for that code is then build_compiler.py itself, inside fetch_pinned, with tools/compiler_pins.py kept only as the command that gets everything, or removed. compiler_pins.fetch_all takes build_compiler's lock, and the lock refuses a second holder, so build() must not call fetch_all while it holds it. Keep the size and sha256 check on what PlatformIO gives.

In the same function, fetch_pinned renames its .partial file to the pin's name before checking it. A download cut short by the server, where the size was stated, raises nothing, so the short file is kept under the pin's name and refused on every later run until someone deletes it. Check the size and sha256 on the .partial file, and rename it only when they are right. The review of OH-378 reproduced this.

Proof it is done: a test with no network fails if build() compiles before every pin is fetched, and another fails if build_compiler.py asks the registry's address for the file directly. After that the PlatformIO step of .github/workflows/pages.yml has nothing left to do. Removing it needs a push credential with GitHub's workflow scope, so it is not part of this ticket.

## Milestones

- [x] A test with no network fails when `build()` compiles before every pin is fetched.
- [x] A test with no network fails when `build_compiler.py` asks PlatformIO's registry for the file directly.
- [x] A test with no network fails when a short or wrong download is kept under the pin's name.
- [x] The change is in `tools/build_compiler.py` on master, which needs OH-244's claim on that file.

**Note 2026-12-24:** Taken. OH-244 is still in progress and claims tools/build_compiler.py, and nobody has lent it. OH-378 is still in progress and claims tools/compiler_pins.py, tools/build_site.py and their tests. So this session edits none of them: it writes the change in a scratch copy, checks it there, and leaves it here to be applied.

## The change, ready to apply

Written and checked in a scratch clone of master at a3d45833 on 2026-12-24. It is not on master: it edits `tools/build_compiler.py`, which OH-244 claims, and `tools/compiler_pins.py` and `tests/webui/test_compiler_pins.py`, which OH-378 claims, and neither has lent them. That is why no milestone is ticked: the first three hold only where the patch is applied.

What waits on whom: either OH-244 and OH-378 are done, or the owner has them lend those three files to this ticket. Then claim the three files, and from the repository's root:

```bash
sed -n '/^```diff$/,/^```$/p' docs/tickets/OH-389-*.md | sed '1d;$d' | git apply --index
python -m pytest tests/webui/test_compiler_pins.py tests/webui/test_pages_workflow.py tests/webui/test_site_build.py
```

What it does: `fetch_pinned` gets the registry's pin through PlatformIO Core itself, checks the `.partial` file and renames it only when it is right. `build()` gets every pin first, under the lock it already holds. `tools/compiler_pins.py` stays as the command that gets everything and builds nothing.

What was checked, on the draft:

- The three suites in the command above pass, 63 tests, and `tools/checkall.py` passes its 12 checks. Three of those are skipped for want of a PICSimLab source checkout.
- Each of these, put into the draft one at a time, turns a test red: compiling before fetching, fetching only BUNDLE_PINS, asking the registry directly, renaming before checking, not checking at all, not checking a file already in the cache, and checking the size but not the sha256.
- With an empty cache and the real network, `fetch_pinned(CMSIS_ATMEL)` got 4146988 bytes with the pinned sha256, in 1m11s. It needs a Python whose `venv` works: Ubuntu's `python3` without `python3-venv` stops with an error that names `ensurepip`.
- A review by a separate agent found the code right and the tests short of the size-only case, which is now among those above. It did not look again after that.

Not checked: a whole `build()` with Docker, and `tests/webui/test_compile_wasm.py`.

**OH-379 meets this patch.** Its unlanded `tests/rules/test_pinned_downloads.py` replaces `compiler_pins.from_platformio(pin)`, which the patch removes. With the patch in, that test has to replace `build_compiler._from_platformio(pin, out)` and write to `out`. Whichever of the two lands second makes that edit. OH-379's checker calls `compiler_pins.fetch`, which the patch keeps for it.

```diff
diff --git a/tests/webui/test_compiler_pins.py b/tests/webui/test_compiler_pins.py
index 61ce4069..2410597e 100644
--- a/tests/webui/test_compiler_pins.py
+++ b/tests/webui/test_compiler_pins.py
@@ -1,4 +1,4 @@
-# OpenHardware - tools/compiler_pins.py, with no network (OH-378).
+# OpenHardware - the compiler's downloads, with no network (OH-378, OH-389).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -27,9 +27,11 @@ PIN = build_compiler.CMSIS_ATMEL._replace(sha256=hashlib.sha256(GIVEN).hexdigest
 
 @pytest.fixture
 def cache(tmp_path, monkeypatch) -> pathlib.Path:
-    """An empty cache, and a lock of its own."""
+    """An empty cache, a lock of its own, and nothing to be asked for directly."""
     monkeypatch.setattr(build_compiler, "LOCK", tmp_path / "compiler.lock")
     monkeypatch.setattr(build_compiler, "CACHE", tmp_path / "cache")
+    monkeypatch.setattr(build_compiler.urllib.request, "urlopen",
+                        lambda url: pytest.fail(f"asked {url} directly"))
     return tmp_path / "cache"
 
 
@@ -55,9 +57,8 @@ def ran(monkeypatch) -> list[tuple[list[str], dict | None]]:
 def test_platformio_core_gets_the_registrys_pin_whatever_the_caller_has_set(
         cache, ran, monkeypatch):
     monkeypatch.setenv("PLATFORMIO_CACHE_DIR", "/elsewhere")
-    compiler_pins.from_platformio(PIN)
-    assert [path.name for path in cache.iterdir()] == [PIN.name]
     assert build_compiler.fetch_pinned(PIN).read_bytes() == GIVEN
+    assert [path.name for path in cache.iterdir()] == [PIN.name]
     argv, env = ran[-1]
     assert argv[-2:] == ["--tool", "platformio/framework-cmsis-atmel@1.2.2"]
     assert "PLATFORMIO_CACHE_DIR" not in env
@@ -66,15 +67,15 @@ def test_platformio_core_gets_the_registrys_pin_whatever_the_caller_has_set(
 
 def test_a_package_with_other_bytes_is_refused_and_not_cached(cache, ran):
     with pytest.raises(build_compiler.CompilerError, match="framework-cmsis-atmel@1.2.2"):
-        compiler_pins.from_platformio(PIN._replace(sha256="0" * 64))
-    assert not cache.exists()
+        build_compiler.fetch_pinned(PIN._replace(sha256="0" * 64))
+    assert list(cache.iterdir()) == []
 
 
 def test_a_command_that_fails_is_named_with_what_it_said(cache, monkeypatch):
     monkeypatch.setattr(subprocess, "run", lambda *_, **__: types.SimpleNamespace(
         returncode=1, stdout="ensurepip is not available"))
     with pytest.raises(build_compiler.CompilerError, match="venv(?s:.*)ensurepip is not"):
-        compiler_pins.from_platformio(PIN)
+        build_compiler.fetch_pinned(PIN)
 
 
 def test_every_pin_is_got_and_only_the_registrys_by_platformio(cache, ran, monkeypatch):
@@ -105,12 +106,41 @@ def test_a_download_that_does_not_answer_or_is_cut_off_is_named(cache, monkeypat
 
         monkeypatch.setattr(build_compiler.urllib.request, "urlopen", fail)
         with pytest.raises(build_compiler.CompilerError, match=f"gcc-7.3.0.tar.xz: .*{said}"):
-            compiler_pins.fetch(build_compiler.AVR_SOURCES[0])
+            build_compiler.fetch_pinned(build_compiler.AVR_SOURCES[0])
+
+
+def test_a_short_or_wrong_download_is_refused_and_got_again_on_the_next_run(cache, monkeypatch):
+    pin = PIN._replace(url="https://example.org/gcc.tar.xz")
+    answers = [GIVEN[:-1], b"x" * len(GIVEN), GIVEN]
+    monkeypatch.setattr(build_compiler.urllib.request, "urlopen",
+                        lambda url: io.BytesIO(answers.pop(0)))
+    for size in (len(GIVEN) - 1, len(GIVEN)):
+        with pytest.raises(build_compiler.CompilerError, match=f"got {size} bytes"):
+            build_compiler.fetch_pinned(pin)
+        assert not (cache / pin.name).exists()
+    assert build_compiler.fetch_pinned(pin).read_bytes() == GIVEN
+
+
+def test_the_compiler_build_gets_every_pin_before_it_compiles(cache, monkeypatch):
+    class Compiled(Exception):
+        pass
+
+    got: list[build_compiler.Pinned] = []
+
+    def compiles(toolchain):
+        raise Compiled
+
+    monkeypatch.setattr(build_compiler, "fetch_pinned", got.append)
+    monkeypatch.setattr(build_compiler, "wasm_tools", compiles)
+    with pytest.raises(Compiled):
+        build_compiler.build()
+    assert set(got) == {*build_compiler.BUNDLE_PINS, *build_compiler.AVR_SOURCES,
+                        *build_compiler.ARM_SOURCES, *build_compiler.RISCV_SOURCES}
 
 
 def test_nothing_is_got_while_a_compiler_build_runs(cache, monkeypatch):
     got: list[build_compiler.Pinned] = []
-    monkeypatch.setattr(compiler_pins, "fetch", got.append)
+    monkeypatch.setattr(build_compiler, "fetch_pinned", got.append)
     build_compiler.LOCK.touch()
     with pytest.raises(build_compiler.CompilerError, match="another bundle build"):
         compiler_pins.fetch_all()
diff --git a/tools/build_compiler.py b/tools/build_compiler.py
index b6359e1c..143a6394 100644
--- a/tools/build_compiler.py
+++ b/tools/build_compiler.py
@@ -75,6 +75,7 @@ from __future__ import annotations
 import argparse
 import contextlib
 import hashlib
+import http.client
 import json
 import os
 import pathlib
@@ -350,7 +351,7 @@ ESP_PIN_TABLES: tuple[Pinned, ...] = (
 
 
 #: What the bundle reads, or carries in its source/, besides each toolchain's
-#: sources, which wasm_tools fetches. Every one but the two RELEASES goes
+#: sources. Every one but the two RELEASES goes
 #: into source/: XPACK_RELEASE and RISCV_RELEASE are 261 and 260 MB of
 #: executables this bundle does not run, and what each is built from is
 #: there -- ARM_SOURCES, NEWLIB, XPACK_SCRIPTS and XBB_HELPER for the one,
@@ -450,24 +451,82 @@ def sha256_of(path: pathlib.Path) -> str:
     return digest.hexdigest()
 
 
-def fetch_pinned(pin: Pinned) -> pathlib.Path:
-    """`pin`, in CACHE, checked; downloaded first when absent."""
-    path = CACHE / pin.name
-    if not path.is_file():
-        CACHE.mkdir(parents=True, exist_ok=True)
-        partial = path.with_suffix(path.suffix + ".partial")
-        print(f"fetching {pin.url}", file=sys.stderr)
-        with urllib.request.urlopen(pin.url) as response, partial.open("wb") as out:
-            shutil.copyfileobj(response, out)
-        partial.replace(path)
+PLATFORMIO = "platformio==6.2.0"
+#: Followed by owner/tool/name/version/file. It answers a plain download with
+#: 403 and "Please use PlatformIO Core to install packages".
+REGISTRY = "https://dl.registry.platformio.org/download/"
+
+
+def _run(*argv: object, **options: object) -> None:
+    done = subprocess.run([*map(str, argv)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
+                          text=True, check=False, **options)  # type: ignore[call-overload]
+    if done.returncode != 0:
+        raise CompilerError(f"{' '.join(map(str, argv))} failed "
+                            f"(exit {done.returncode}):\n{done.stdout}")
+
+
+def _from_platformio(pin: Pinned, out: pathlib.Path) -> None:
+    """`pin`, a package on PlatformIO's registry, into `out`, by PlatformIO
+    Core in an environment made for that and deleted after."""
+    owner, _, name, version, _ = pin.url.removeprefix(REGISTRY).split("/")
+    package = f"{owner}/{name}@{version}"
+    with tempfile.TemporaryDirectory(prefix="openhardware-platformio-") as scratch:
+        env, core = pathlib.Path(scratch, "env"), pathlib.Path(scratch, "core")
+        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
+        _run(sys.executable, "-m", "venv", env)
+        _run(python, "-m", "pip", "install", PLATFORMIO)
+        # The caller's own PlatformIO settings could put the download elsewhere.
+        settings = {key: value for key, value in os.environ.items()
+                    if not key.startswith("PLATFORMIO_")}
+        _run(python, "-m", "platformio", "pkg", "install", "--global", "--tool", package,
+             env=settings | {"PLATFORMIO_CORE_DIR": str(core),
+                             "PLATFORMIO_SETTING_ENABLE_TELEMETRY": "no"})
+        # PlatformIO names a download by a hash of its own.
+        found = [path for path in (core / ".cache" / "downloads").glob("*")
+                 if path.is_file() and sha256_of(path) == pin.sha256]
+        if not found:
+            raise CompilerError(f"PlatformIO installed {package}, and nothing it downloaded "
+                                f"has the pinned sha256 {pin.sha256}")
+        shutil.copyfile(found[0], out)
+
+
+def _check(pin: Pinned, path: pathlib.Path, advice: str = "") -> None:
     size, digest = path.stat().st_size, sha256_of(path)
     if (size, digest) != (pin.size, pin.sha256):
-        raise CompilerError(
-            f"{path}: expected {pin.size} bytes with sha256 {pin.sha256}, got {size} "
-            f"bytes with {digest}. Delete it to fetch it again from {pin.url}")
+        raise CompilerError(f"{path}: expected {pin.size} bytes with sha256 {pin.sha256}, "
+                            f"got {size} bytes with {digest} from {pin.url}{advice}")
+
+
+def fetch_pinned(pin: Pinned) -> pathlib.Path:
+    """`pin`, in CACHE, checked; downloaded first when absent, and given its
+    name there only once it is right."""
+    path = CACHE / pin.name
+    if path.is_file():
+        _check(pin, path, ". Delete it to fetch it again")
+        return path
+    CACHE.mkdir(parents=True, exist_ok=True)
+    partial = path.with_name(path.name + ".partial")
+    print(f"fetching {pin.url}", file=sys.stderr)
+    try:
+        if pin.url.startswith(REGISTRY):
+            _from_platformio(pin, partial)
+        else:
+            with urllib.request.urlopen(pin.url) as response, partial.open("wb") as out:
+                shutil.copyfileobj(response, out)
+    except (OSError, http.client.HTTPException) as exc:
+        raise CompilerError(f"{pin.url}: {exc}") from exc
+    _check(pin, partial)
+    partial.replace(path)
     return path
 
 
+def fetch_every_pin() -> None:
+    """BUNDLE_PINS, and each toolchain's sources, into CACHE. For a holder of
+    the lock: two at once would write one file."""
+    for pin in (*BUNDLE_PINS, *(pin for toolchain in TOOLCHAINS for pin in toolchain.sources)):
+        fetch_pinned(pin)
+
+
 @contextlib.contextmanager
 def _locked() -> Iterator[None]:
     LOCK.parent.mkdir(parents=True, exist_ok=True)
@@ -530,7 +589,7 @@ def _built_files(toolchain: Toolchain) -> list[str]:
 
 def wasm_tools(toolchain: Toolchain) -> pathlib.Path:
     """`toolchain`'s tools as WebAssembly: built by Docker unless already
-    built from exactly this recipe and these sources.
+    built from exactly this recipe and these sources, which are in CACHE.
 
     The build tree is a Docker volume named for the same key, so a second
     run of an unchanged recipe resumes where the first stopped, and a changed
@@ -542,8 +601,6 @@ def wasm_tools(toolchain: Toolchain) -> pathlib.Path:
     if (stamp.is_file() and stamp.read_text(encoding="utf-8").strip() == key
             and all((out / name).is_file() for name in _built_files(toolchain))):
         return out
-    for pin in toolchain.sources:
-        fetch_pinned(pin)
     docker = shutil.which("docker")
     if docker is None:
         raise CompilerError(
@@ -1621,9 +1678,9 @@ def build(*, sources: bool = True) -> dict[str, object]:
     """The bundle, into COMPILER, replacing it whole. Returns its manifest."""
     out = COMPILER
     with _locked():
+        # First, so a dead download stops this before the toolchains compile.
+        fetch_every_pin()
         tools = {toolchain.name: wasm_tools(toolchain) for toolchain in TOOLCHAINS}
-        for pin in BUNDLE_PINS:
-            fetch_pinned(pin)
         partial = out.with_name(out.name + ".partial")
         shutil.rmtree(partial, ignore_errors=True)
         partial.mkdir(parents=True)
diff --git a/tools/compiler_pins.py b/tools/compiler_pins.py
index 72573f9f..e76983a0 100644
--- a/tools/compiler_pins.py
+++ b/tools/compiler_pins.py
@@ -3,101 +3,36 @@
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
-"""Get every pin of `tools/build_compiler.py` into its cache.
+"""Get every pin of `tools/build_compiler.py` into its cache, and build nothing.
 
     python tools/compiler_pins.py          # third_party/compiler-cache/
 
 `tools/build_site.py` calls `fetch_all` before it does anything else, so a
-download that stopped answering stops the build before the toolchains compile
-and not after, most of an hour in (OH-378).
-
-One pin is kept only on PlatformIO's registry, which answers a plain download
-with 403 and "Please use PlatformIO Core to install packages". So PlatformIO
-Core gets it, in an environment made for that and deleted after. What it
-downloaded is checked by `build_compiler.fetch_pinned` like every other pin.
+download that stopped answering stops the site before any of it is built.
 """
 
 from __future__ import annotations
 
-import http.client
-import os
 import pathlib
-import shutil
-import subprocess
 import sys
-import tempfile
 
 REPO = pathlib.Path(__file__).resolve().parents[1]
 sys.path.insert(0, str(REPO))
 
 from tools import build_compiler  # noqa: E402
-from tools.build_compiler import CompilerError, Pinned  # noqa: E402
-
-PLATFORMIO = "platformio==6.2.0"
-#: Followed by owner/tool/name/version/file.
-REGISTRY = "https://dl.registry.platformio.org/download/"
-
-
-def _run(*argv: object, **options: object) -> None:
-    done = subprocess.run([*map(str, argv)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
-                          text=True, check=False, **options)  # type: ignore[call-overload]
-    if done.returncode != 0:
-        raise CompilerError(f"{' '.join(map(str, argv))} failed "
-                            f"(exit {done.returncode}):\n{done.stdout}")
 
-
-def from_platformio(pin: Pinned) -> None:
-    """`pin`, a package on PlatformIO's registry, into the cache."""
-    owner, _, name, version, _ = pin.url.removeprefix(REGISTRY).split("/")
-    package = f"{owner}/{name}@{version}"
-    print(f"fetching {package} with {PLATFORMIO}", file=sys.stderr)
-    with tempfile.TemporaryDirectory(prefix="openhardware-platformio-") as scratch:
-        env, core = pathlib.Path(scratch, "env"), pathlib.Path(scratch, "core")
-        python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
-        _run(sys.executable, "-m", "venv", env)
-        _run(python, "-m", "pip", "install", PLATFORMIO)
-        # The caller's own PlatformIO settings could put the download elsewhere.
-        settings = {key: value for key, value in os.environ.items()
-                    if not key.startswith("PLATFORMIO_")}
-        _run(python, "-m", "platformio", "pkg", "install", "--global", "--tool", package,
-             env=settings | {"PLATFORMIO_CORE_DIR": str(core),
-                             "PLATFORMIO_SETTING_ENABLE_TELEMETRY": "no"})
-        # PlatformIO names a download by a hash of its own.
-        found = [path for path in (core / ".cache" / "downloads").glob("*")
-                 if path.is_file() and build_compiler.sha256_of(path) == pin.sha256]
-        if not found:
-            raise CompilerError(f"PlatformIO installed {package}, and nothing it downloaded "
-                                f"has the pinned sha256 {pin.sha256}")
-        build_compiler.CACHE.mkdir(parents=True, exist_ok=True)
-        path = build_compiler.CACHE / pin.name
-        partial = path.with_name(path.name + ".partial")
-        shutil.copyfile(found[0], partial)
-        partial.replace(path)
-
-
-def fetch(pin: Pinned) -> pathlib.Path:
-    """`pin`, in the cache and checked; downloaded first when absent."""
-    try:
-        if pin.url.startswith(REGISTRY) and not (build_compiler.CACHE / pin.name).is_file():
-            from_platformio(pin)
-        return build_compiler.fetch_pinned(pin)
-    except (OSError, http.client.HTTPException) as exc:
-        raise CompilerError(f"{pin.url}: {exc}") from exc
+#: One pin, as tools/check_pinned_downloads.py (OH-379) asks for it.
+fetch = build_compiler.fetch_pinned
 
 
 def fetch_all() -> None:
-    """Every pin of `build_compiler`: BUNDLE_PINS, and each toolchain's sources.
-    Under its lock, as its own downloads are: two at once would write one file."""
     with build_compiler._locked():
-        for pin in (*build_compiler.BUNDLE_PINS,
-                    *(pin for toolchain in build_compiler.TOOLCHAINS
-                      for pin in toolchain.sources)):
-            fetch(pin)
+        build_compiler.fetch_every_pin()
 
 
 if __name__ == "__main__":
     try:
         fetch_all()
-    except CompilerError as exc:
+    except build_compiler.CompilerError as exc:
         raise SystemExit(f"compiler_pins: {exc}") from exc
     print(f"every pin is in {build_compiler.CACHE}")
```

**Note 2026-12-24:** Applied on the local branch workflow-tickets, on 95a324f, OH-244 having lent tools/build_compiler.py; the patch went on unchanged. tests/rules/test_pinned_downloads.py now replaces build_compiler._from_platformio(pin, out), as this ticket says the second of the two to land must. On ubuntuyodude (Python 3.12.3) the three suites named above and test_pinned_downloads.py give 81 passed, none skipped. Compiling before fetching, asking the registry directly, and renaming before checking each turn a test red. No open ticket claims the four files after this commit, so OH-244 can take tools/build_compiler.py back. Left: the last milestone, the push.

**Note 2026-12-24:** On master as c3698dd, and the rules run on it passed.
