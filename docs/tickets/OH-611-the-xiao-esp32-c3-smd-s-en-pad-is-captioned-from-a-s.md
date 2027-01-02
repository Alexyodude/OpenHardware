---
id: OH-611
title: The XIAO ESP32-C3 SMD's EN pad is captioned from a source that names the ESP32-C3FH4's
  pad 7
status: blocked
priority: P2
owner: worker/oh-611
created: '2026-12-20'
---

Split out of OH-290. Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net EN on pad 7 of the ESP32-C3FH4, but its footprint names a pin function on none of its pads, so the tracer cannot caption the C3 SMD's and C3 DIP-SMD's EN as it captions the C5's and C6's CHIP_PU. OH-290 gave both pads the reason _ESP32C3_EN instead, and test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to reads every clause of it back. What is left: name pad 7 from a source that does name it, most likely Espressif's own ESP32-C3 datasheet pin table (QFN32; pad 7 is believed to be CHIP_EN, not yet checked against the PDF) or a KiCad footprint with pin functions for the same package, citing it the way the registry cites every other source, and then caption EN with chip_index null. The reason's clause 'no pin is read here from a pad number' is what such a source would retire. Needs no webui/boards module edit: a caption is no HEADER row.

**Note 2026-12-25:** Claims nothing until taken: tools/import_pindefs.py and its test go from OH-290 to OH-536 next. When taken, it claims tools/import_pindefs.py, tests/rules/test_import_pindefs.py, webui/boards/XIAO-ESP32-C3-SMD.json and webui/boards/XIAO-ESP32-C3-DIP-SMD.json.

**Note 2026-12-25:** Skipped by a batch of small tickets, unchanged: the fix is in tools/import_pindefs.py with its test in tests/rules/test_import_pindefs.py, and OH-536 (in-progress) claims both. The two board files are generated from the registry, so they cannot be captioned on their own.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] Pad 7 of the ESP32-C3FH4 is read off Espressif's own PDF, and its name, page, version and sha256 are in this ticket
- [x] A test in tests/rules/test_import_pindefs.py has `EN` of XIAO-ESP32-C3-SMD and XIAO-ESP32-C3-DIP-SMD captioned `CHIP_EN` with `chip_index` null, and fails without the change
- [x] A test holds the datasheet's pad numbers to Seeed's own footprint: each D pad's net reaches the pad the table gives the GPIO that the board-support packages name
- [x] A test has a pad that the table does not name, and a chip that is not the table's, refused and not read as no pin
- [x] The two board files are the generator's own output, and no other file in webui/boards changes
- [x] The rules checkers and the whole test suite pass with the change, or fail only where the base does
- [x] A reviewer who did not write the change approves it, and it is on origin/master, or, while its files are claimed, the patch in this ticket applies to origin/master and passes its tests

**Note 2026-12-25, what pad 7 is:** Espressif's own PDF names it `CHIP_EN`, Analog. Read off https://www.espressif.com/sites/default/files/documentation/esp32-c3_datasheet_en.pdf as the URL serves it now: v2.5, 78 pages, sha256 `fede706c39ce663c861136724ffe32dff3f1407fa7f2dac18bbd0d21f0634205`, pin 7 in Table 2-1 (p. 16) and in the Consolidated Pin Overview (p. 68). The repository already transcribes that table as `ESP32_C3FH4` in `tools/board_manifest.py`, from v2.4 (sha256 `833fc000...`), with pad 7 the same, so the fix cites that table and transcribes nothing twice. The URL no longer serves v2.4, which `PinTable.pdf_sha256` allows for: it is the digest of the PDF when it was read.

**Note 2026-12-25, the fix:** `seeed_pcb_numbered` is a source whose board file numbers its MCU's pads and names none of them; it reads a net's pad off Seeed's file and that pad's name off the datasheet's table. `EN` of XIAO-ESP32-C3-SMD and XIAO-ESP32-C3-DIP-SMD is now `CHIP_EN` with `chip_index` null, and `_ESP32C3_EN` is gone. A pad the table does not name, a chip that is not the table's, a net on no pad and a net on several pads are each refused. Because the source is a hand download, `ANSWERS` in tests/rules/test_import_pindefs_captions.py gets its row, so CI checks both board files without it.

Measured on 1f985ea8 with every vendor file on disk: tests/rules/test_import_pindefs.py and test_import_pindefs_captions.py pass, and with `tools/import_pindefs.py` and the board files put back 12 of their tests fail. With `third_party/seeed-pcb` absent, as in CI, they pass too, and a wrong caption planted in the SMD's file fails. An opus reviewer approved the three commits; the rebase since changed only the lines around them.

## The patch

The commits are 5aceef84, 6632573f and 468c0db9 on the local branch `oh-611-owner-r2`, over 1e3f0e87 (OH-645 is in it); they land together, because the first two alone fail the captions tests. The same change as one diff:

```diff
diff --git a/tests/rules/test_import_pindefs.py b/tests/rules/test_import_pindefs.py
index f12439a8..d2a8c966 100644
--- a/tests/rules/test_import_pindefs.py
+++ b/tests/rules/test_import_pindefs.py
@@ -1269,8 +1269,10 @@ def test_the_two_artefacts_cite_the_same_revisions_as_each_other():
                 f"another revision for it"
             )
     # The RP2350's board file answers only the SMD's `EN`, a caption on its
-    # `RUN` pad, so rp2350.py's block, all GPIO rows, cites no CAD at all.
-    assert uncited == {("XIAO-RP2350-SMD", "seeed-pcb")}, sorted(uncited)
+    # `RUN` pad, so rp2350.py's block, all GPIO rows, cites no CAD at all; nor
+    # does esp32c3.py's, whose SMDs' file answers only `EN` (OH-611).
+    assert uncited == {(board, "seeed-pcb") for board in (
+        "XIAO-ESP32-C3-DIP-SMD", "XIAO-ESP32-C3-SMD", "XIAO-RP2350-SMD")}, sorted(uncited)
 
 
 def test_the_committed_modules_match_the_generator():
@@ -1390,8 +1392,11 @@ def test_the_board_file_and_the_module_agree_on_every_labelled_pad():
     assert len(checked) == 15, sorted(checked)
     # The SMD EN pads Seeed's own board files join to the chip (OH-290): the
     # C5's and C6's on a net Seeed names `EN`, the RP2350's by position on
-    # '/04 RP2350/RUN'. The C3's is not here and says why in its `why_null`.
+    # '/04 RP2350/RUN'. The C3's file only numbers the pad, and Espressif's
+    # pin table names it (OH-611).
     assert captioned == {
+        ("XIAO-ESP32-C3-DIP-SMD", "EN", "CHIP_EN"),
+        ("XIAO-ESP32-C3-SMD", "EN", "CHIP_EN"),
         ("XIAO-ESP32-C5-SMD", "EN", "CHIP_PU"),
         ("XIAO-ESP32-C6-SMD", "EN", "CHIP_PU"),
         ("XIAO-RP2350-SMD", "EN", "RUN"),
@@ -2312,15 +2317,17 @@ def test_every_pad_either_names_its_pin_or_says_why_it_has_none():
     # ESP32 Feather (OH-248), whose file names 21, and the Olimex ESP32-POE,
     # whose file names 16. 651 once OH-290 captioned three XIAO SMD `EN`
     # pads from Seeed's own board files: the C5's and C6's `CHIP_PU` and
-    # the RP2350's `RUN`, three out of `supplies` below.
-    assert naming == 651, naming
+    # the RP2350's `RUN`, three out of `supplies` below. 653 once OH-611
+    # captioned the two C3 SMD boards' `EN`, `CHIP_EN`, two more out of it.
+    assert naming == 653, naming
     # 211 once OH-231 counted the XIAO STM32C5's two VOUT_3V3 pads. 218 once
     # OH-218 kept the ESP32-C3 DIP-SMD's underside VBAT, EN and two GND, and
     # the nRF54LM20A DIP's castellated 3V3_OUT, GND and VBUS. 227 with the
     # HUZZAH32's six (VBAT, EN, VBUS, RESET, 3.3V, GND) and the POE's three
     # (+5V, +3.3V, GND). 224 once OH-290 captioned the XIAO ESP32-C5, C6 and
-    # RP2350 SMD's `EN`, which counted here while its `chip_pin` was null.
-    assert supplies == 224, supplies
+    # RP2350 SMD's `EN`, which counted here while its `chip_pin` was null. 222
+    # once OH-611 captioned the two C3 SMD boards'.
+    assert supplies == 222, supplies
     # 41 before `nRF54_RST` was given the reason its two neighbours in the
     # same debug cluster already carried; 42 until the six SWD pads on the
     # RP2040, SAMD21 and nRF52840 stopped saying nobody had published them.
@@ -2821,6 +2828,18 @@ def test_no_board_file_says_its_pins_came_from_packages_alone_while_one_rests_on
 _CITES_CAD = re.compile(r"\.kicad_pcb\b|board file")
 
 
+def test_a_packages_derivation_beside_a_reason_that_cites_the_cad_names_the_pad():
+    """OH-203's rule for a board every pin of which a package named. The two C3
+    SMDs were the last such boards with a reason citing the CAD, until OH-611
+    read their `EN` from it, so the rule is held here on its own."""
+    assert pindefs.packages_derivation(pindefs.DERIVATION, ()) == pindefs.DERIVATION
+    said = pindefs.packages_derivation(pindefs.DERIVATION, ("EN",))
+    assert "Nothing was inferred from the CAD" not in said, said
+    assert "No `chip_pin` was inferred from the CAD" in said, said
+    assert said.endswith(" The reason given for `EN` having no `chip_pin` cites the "
+                         "vendor's own board CAD."), said
+
+
 def test_a_board_file_whose_null_reasons_cite_the_cad_does_not_say_nothing_came_from_it():
     """OH-203. Every `chip_pin` on XIAO-RP2350-SMD came from board-support
     packages, so `BOARD_DERIVATION` was true of them; but its SWDIO, SWDCLK
@@ -5049,7 +5068,8 @@ def test_every_seeed_pcb_zip_states_no_licence_and_says_so_in_its_board_files():
         packages = json.loads(path.read_text(encoding="utf-8")).get("pindefs", {}).get("packages", [])
         traced.update({path.stem: one["licence"] for one in packages if one["name"] == "seeed-pcb"})
     assert traced == dict.fromkeys(
-        ["XIAO-ESP32-C5-DIP", "XIAO-ESP32-C5-SMD", "XIAO-ESP32-C6-DIP", "XIAO-ESP32-C6-SMD",
+        ["XIAO-ESP32-C3-DIP-SMD", "XIAO-ESP32-C3-SMD",
+         "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C5-SMD", "XIAO-ESP32-C6-DIP", "XIAO-ESP32-C6-SMD",
          "XIAO-MG24-DIP", "XIAO-MG24-SMD", "XIAO-nRF54LM20A-DIP", "XIAO-nRF54LM20A-SMD",
          "XIAO-nRF54l15-DIP", "XIAO-nRF54l15-SMD", "XIAO-RP2350-SMD"],
         "none stated",
@@ -5352,8 +5372,8 @@ def _pads_on_net(text: str, net: str) -> list[tuple[str, str, str | None, int]]:
     function or None, how many pads of that footprint name a function)`.
 
     Read here rather than through `_footprints`, which keeps only pads that
-    name a function -- the C3's MCU names none, and that is the clause under
-    test.
+    name a function -- the C3's MCU names none, which is why its `EN` is read
+    through the datasheet's table.
     """
     out = []
     for block in re.split(r"\n\t\(footprint ", text)[1:]:
@@ -5375,9 +5395,9 @@ def test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to
     The C5's and C6's files put the net `EN` on one pad of the MCU and name
     that pad `CHIP_PU`, so the board JSON captions `EN` with it and no index.
     The C3's file puts `EN` on the ESP32-C3FH4's pad 7 and names a function on
-    none of that footprint's pads, so `EN` stays null and its `why_null` is
-    `_ESP32C3_EN`, every clause of which is read back here: the digest, the
-    part, the pad, and that no pad of the part is named.
+    none of that footprint's pads, so the name is Espressif's, `CHIP_EN`, read
+    off the pin table the board JSON cites (OH-611), and the JSON says the
+    footprint does not give it.
 
     The JSON half runs everywhere; the file half skips without the hand
     download, as every `third_party/seeed-pcb` reader here does.
@@ -5390,11 +5410,21 @@ def test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to
     for board in ("XIAO-ESP32-C5-SMD", "XIAO-ESP32-C6-SMD"):
         pad = en(board)
         assert (pad["chip_pin"], pad["chip_index"]) == ("CHIP_PU", None), pad
-    (reason,) = [why for label, why in pindefs._ESP32C3_EN if label == "EN"]
+    table = board_manifest.ESP32_C3FH4
     for board in ("XIAO-ESP32-C3-SMD", "XIAO-ESP32-C3-DIP-SMD"):
-        assert dict(BOARDS[board].reasons)["EN"] == reason
         pad = en(board)
-        assert pad["chip_pin"] is None and pad["why_null"] == reason, pad
+        assert (pad["chip_pin"], pad["chip_index"]) == ("CHIP_EN", None), pad
+        assert pad["chip_pin"] == dict(table.not_gpio)["7"], pad
+        assert pad["pin_source"] == "own" and "why_null" not in pad, pad
+        document = json.loads(pindefs.board_path(board).read_text(encoding="utf-8"))
+        (cad,) = [one for one in document["pindefs"]["packages"] if one["name"] == "seeed-pcb"]
+        assert cad["pin_table"] == {
+            "cite": table.cite, "url": table.url, "sha256": table.pdf_sha256}, cad
+        assumption = document["assumption"]
+        assert ("`EN` reaches a pad the vendor's footprint numbers and does not name; the "
+                "pin table cited in `pindefs` names it `CHIP_EN`, with no GPIO number, so "
+                "its `chip_pin` is a caption only") in assumption, assumption
+        assert "the vendor's footprint names" not in assumption, assumption
 
     for name, part in (("ESP32-C5", "ESP32-C5"), ("ESP32-C6", "ESP32-C6FH4")):
         path = SEEED_PCB / f"{name}.kicad_pcb"
@@ -5408,10 +5438,100 @@ def test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to
     if not path.is_file():
         pytest.skip(f"{path} is a hand download (seeed-pcb) and is absent")
     text = path.read_text(encoding="utf-8", errors="replace")
-    assert f"sha256:{pindefs._digest((text,))}" in reason, reason
     mcu = [one for one in _pads_on_net(text, "EN") if one[0].startswith("ESP32-C3")]
     assert mcu == [("ESP32-C3FH4", "7", None, 0)], mcu
-    assert "pad 7 of the ESP32-C3FH4" in reason and "none of that footprint's pads" in reason
+
+
+# --- a pad number read against the datasheet's table (OH-611) -----------------
+
+
+def _c3_asked(*nets: str) -> dict[str, pindefs.Traced]:
+    """`nets` asked of Seeed's own ESP32-C3 board file by the registry's own
+    source, so the table and the part under test are the ones it ships."""
+    (source,) = [one for one in BOARDS["XIAO-ESP32-C3-SMD"].sources if one.pin_table]
+    path = source.root / source.paths[0]
+    if not path.is_file():
+        pytest.skip(f"{path} is a hand download (seeed-pcb) and is absent")
+    return source.read((path.read_text(encoding="utf-8", errors="replace"),),
+                       **({"asked": nets} if nets else {}))
+
+
+def test_the_c3s_en_is_the_pin_espressifs_table_names_at_the_pad_seeeds_file_numbers():
+    (found,) = _c3_asked().values()
+    assert found == pindefs.Traced(
+        ChipPin("CHIP_EN", None),
+        f"EN -> U4 pad 7 = CHIP_EN ({board_manifest.ESP32_C3FH4.cite})")
+
+
+def test_seeeds_c3_footprint_numbers_its_pads_as_espressifs_page_does():
+    """**The table is right about pad 7 only if the footprint counts as the
+    page does.** Every `D` net of Seeed's file whose pad the table
+    transcribes is read through it here, and must give the GPIO the
+    board-support packages name for that label: a footprint numbered from
+    another corner, or the other way round, would give another."""
+    _needs_the_fetched_packages()
+    named = {pad["label"]: pad["chip_pin"] for pad in board_report("XIAO-ESP32-C3-DIP")["pads"]}
+    nets = {"D1": "D1", "D2": "D2", "D3": "D3", "D4": "D4", "D5": "D5", "D8": "D8",
+            "D10": "D10", "TX_D6": "D6", "RX_D7": "D7"}
+    read = {net: found.pin.name for net, found in _c3_asked(*nets).items()}
+    by_number = {re.match(r"D\d+", label).group(0): pin for label, pin in named.items()
+                 if re.match(r"D\d+", label)}
+    assert read == {net: by_number[label] for net, label in nets.items()}
+    assert len(set(read.values())) == len(nets), read
+
+
+def test_a_c3_pad_the_table_does_not_transcribe_is_refused_and_not_read_as_no_pin():
+    """`D0` and `D9` are on pads 6 and 15, GPIO2 and GPIO9, which no header of
+    a board the manifest's table is kept for reaches, so the table leaves them
+    out. Asked for, each is refused."""
+    for net, pad in (("D0", "6"), ("D9", "15")):
+        with pytest.raises(PindefError, match=re.escape(f"{net!r} reaches U4 pad {pad}, which")):
+            _c3_asked(net)
+
+
+def _asked(signals: dict[str, list[str]], *nets: str,
+           table: board_manifest.PinTable | None = None) -> dict[str, pindefs.Traced]:
+    return pindefs.read_kicad_traced(
+        (_kicad_traced_board(signals),), path=pathlib.Path("probe.kicad_pcb"), select=(),
+        table=table or _TABLE, asked=nets)
+
+
+def test_a_net_asked_for_by_name_answers_with_the_pages_name_or_is_refused():
+    """A header's net on a pad with no GPIO gives none and says why; a net
+    asked for by name wants that pad's name, so it gets it, as a caption. On
+    no pad, on two, or on one past the page's pins there is no one name to
+    give, and on a pad the table leaves out or a part it is not for there is
+    nothing read at all: each is refused."""
+    assert _asked({"EN": ["U1.3"], "TX": ["U1.1"]}, "EN", "TX") == {
+        "EN": pindefs.Traced(ChipPin("3V3", None),
+                             "EN -> U1 pad 3 = 3V3 (this test's own table)"),
+        "TX": pindefs.Traced(ChipPin("GPIO4", 4),
+                             "TX -> U1 pad 1 = GPIO4 (this test's own table)")}
+    # The same net on the header, and not asked for, still names no pin.
+    assert _kicad_traced(_kicad_traced_board({"EN": ["J1.1", "U1.3"]})) == {"EN": None}
+
+    twice = dataclasses.replace(_TABLE, not_gpio=(("3", "3V3"), ("4", "3V3")))
+    for signals, table, said in (
+            ({"TX": ["U1.1"]}, None, "'EN' is asked for by name and reaches no pad of U1"),
+            ({"EN": ["U1.3", "U1.4"]}, twice, "'EN' is asked for by name and reaches U1 2 pads = 3V3"),
+            ({"EN": ["U1.5"]}, None, "'EN' is asked for by name and reaches U1 pad 5"),
+            ({"EN": ["U1.4"]}, None, "'EN' reaches U1 pad 4, which"),
+            ({"EN": ["U1.3"]}, dataclasses.replace(_TABLE, value="OTHER"),
+             "0 footprints in probe.kicad_pcb are placed as")):
+        with pytest.raises(PindefError, match=re.escape(said)):
+            _asked(signals, "EN", table=table)
+
+
+def test_the_assumption_says_whether_the_footprint_or_the_datasheet_named_a_caption():
+    """The C3's footprint only numbers the pad its `EN` reaches (OH-611), so
+    "a pad the vendor's footprint names" is not said of it, and is said of a
+    caption beside it that the footprint does name."""
+    said = pindefs.assumption_for("FAKE", True, True, off_page=("EN",),
+                                  captions=(("EN", "CHIP_EN"), ("RST", "RESET")))
+    assert "`EN` reaches a pad the vendor's footprint numbers and does not name" in said
+    assert "names it `CHIP_EN`, with no GPIO number" in said
+    assert "a pad the vendor's footprint names `RESET`" in said
+    assert "footprint names `CHIP_EN`" not in said
 
 
 def test_what_the_described_assumption_says_of_the_pin_view_is_what_it_shows():
@@ -5425,7 +5545,7 @@ def test_what_the_described_assumption_says_of_the_pin_view_is_what_it_shows():
     which, that a caption does not by itself make a pad answer, and that a
     pad without a `chip_pin` is reported as not modelled. The last two are
     measured here, on every board file that says them, rather than left
-    true by accident: no null pad is modelled, and the three captions are
+    true by accident: no null pad is modelled, and the five captions are
     not either.
     """
     from webui import api
@@ -5449,4 +5569,4 @@ def test_what_the_described_assumption_says_of_the_pin_view_is_what_it_shows():
                 captions += 1
                 assert not pad["modelled"], (name, pad)
     assert boards == 15, boards
-    assert captions == 3, captions
+    assert captions == 5, captions
diff --git a/tests/rules/test_import_pindefs_captions.py b/tests/rules/test_import_pindefs_captions.py
index 4a4dc1db..a1970f09 100644
--- a/tests/rules/test_import_pindefs_captions.py
+++ b/tests/rules/test_import_pindefs_captions.py
@@ -28,6 +28,7 @@ from tests.rules.test_import_pindefs import (
     _pins_only,
     _unread_without_a_compiler,
 )
+from tools import board_manifest
 from tools import import_pindefs as pindefs
 
 
@@ -44,6 +45,13 @@ def _by_net(pin, net, part):
 
 #: board file -> reader -> everything it answers there, label -> answer.
 ANSWERS = {
+    "ESP32-C3.kicad_pcb": {
+        pindefs.read_kicad_traced: {
+            "EN": pindefs.Traced(
+                _pin("CHIP_EN"),
+                f"EN -> U4 pad 7 = CHIP_EN ({board_manifest.ESP32_C3FH4.cite})"),
+        },
+    },
     "ESP32-C5.kicad_pcb": {
         pindefs.read_seeed_net_names: {
             "MTDI": _pin("GPIO3", 3),
@@ -261,7 +269,7 @@ def _pinned(source):
         }
     assert board_file in ANSWERS, f"neither TRACED nor ANSWERS has a row for {board_file}"
     asked = source.read.keywords
-    labels = {*asked["labels"], *(asked.get("nets") or {})}
+    labels = {*asked.get("labels", ()), *(asked.get("nets") or {}), *asked.get("asked", ())}
     answers = ANSWERS[board_file].get(source.read.func, {})
     assert set(answers) == labels, (
         f"ANSWERS needs {source.read.func.__name__} of {board_file} to answer {sorted(labels)}")
diff --git a/tools/import_pindefs.py b/tools/import_pindefs.py
index 7cd350f3..31d1bd56 100644
--- a/tools/import_pindefs.py
+++ b/tools/import_pindefs.py
@@ -57,7 +57,7 @@ or preferring a package, would silently pick a winner. Measured on the
 revisions `--list` prints, nothing currently disagrees -- worth knowing, and
 not the same as the mechanism being untested.
 
-**A pad no package covers stays null.** `3V3_OUT`, `VBUS`, `GND`, `EN`, `PAD`
+**A pad no package covers stays null.** `3V3_OUT`, `VBUS`, `GND`, `PAD`
 and the SWD pads are not GPIOs, and `SAMD11_SWDIO` belongs to the other chip
 on the board. The existing null is honest and this tool leaves it alone.
 
@@ -1010,6 +1010,22 @@ def seeed_pcb_traced(board_file: str, part: str, labels: tuple[str, ...],
     )
 
 
+def seeed_pcb_numbered(board_file: str, nets: tuple[str, ...],
+                       table: board_manifest.PinTable) -> Source:
+    """Seeed's own board file for a chip whose footprint numbers its pads and
+    names none of them (OH-611): each net of `nets`, itself the pad's label,
+    traced to a pad number and read against the chip's datasheet table."""
+    root = REPO / "third_party" / "seeed-pcb"
+    return Source(
+        "seeed-pcb",
+        (board_file,),
+        functools.partial(read_kicad_traced, path=root / board_file, select=(),
+                          asked=nets, table=table),
+        root=root,
+        pin_table=table,
+    )
+
+
 def seeed_xiao_stm32c5(labels: tuple[str, ...],
                        nets: dict[str, str] | None = None) -> Source:
     """The XIAO STM32C5's own KiCad board file, followed from each header
@@ -1032,8 +1048,8 @@ def seeed_xiao_stm32c5(labels: tuple[str, ...],
 
 @dataclasses.dataclass(frozen=True)
 class Traced:
-    """What a traced source found for one net: a pin, or None where the net
-    reaches only pads its table gives no GPIO, and the path that says so."""
+    """What a traced source found for one net: a pin, or None where a header's
+    net reaches only pads its table gives no GPIO, and the path that says so."""
 
     pin: ChipPin | None
     via: str
@@ -1101,7 +1117,7 @@ def _numbered(pad: kicad.Pad) -> str:
 
 def read_kicad_traced(
     texts: tuple[str, ...], *, path: pathlib.Path, select: tuple[str, ...],
-    table: board_manifest.PinTable,
+    table: board_manifest.PinTable, asked: tuple[str, ...] = (),
 ) -> dict[str, Traced]:
     """The same trace in the vendor's own KiCad board file (OH-192). A
     footprint is a part as an EAGLE element is: named by its reference, and
@@ -1125,7 +1141,11 @@ def read_kicad_traced(
     the chip, a header, a resistor `R<n>` with two numbered pins -- because
     one pin is on one net, as `tools/import_board.py` refuses it on a
     header. Elsewhere it does not stop the row: such a pad is a contact on
-    each of its nets."""
+    each of its nets.
+
+    `asked` is nets asked for by name, for a board whose labels name them
+    and whose headers are not read (OH-611). `_trace` answers each of them
+    or refuses it."""
     (text,) = texts
     try:
         board = kicad.read_board(path, text=text)
@@ -1179,11 +1199,11 @@ def read_kicad_traced(
             one_net(placed, placed.pads)
     (chip,) = [part for part, placed in zip(parts, board.placements, strict=True)
                if placed is placed_as[0]]
-    return _trace(chip, parts, header, table)
+    return _trace(chip, parts, header, table, asked)
 
 
 def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
-           table: board_manifest.PinTable) -> dict[str, Traced]:
+           table: board_manifest.PinTable, asked: tuple[str, ...] = ()) -> dict[str, Traced]:
     """Each header net, traced to `chip` among the board's `parts` and read
     against the chip's datasheet table: the one rule an EAGLE and a KiCad
     board are both read by.
@@ -1200,8 +1220,13 @@ def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
     (3V3, EN, GND) names none and says which. A net on a pad the table
     does not transcribe, or on a GPIO and another pad, is refused, and so
     is a net whose name carries a GPIO its copper does not reach.
+
+    A net `asked` for by name is traced by the same rule and must reach one
+    pin of the chip: where the table gives that pin no GPIO, the answer is
+    the page's name for it, without a number, which is a caption (OH-611). On
+    no pad, on several, or on one past the page's pins, it is refused.
     """
-    gpio = dict(table.gpio)
+    gpio, not_gpio = dict(table.gpio), dict(table.not_gpio)
     page = dict(table.footprint_pads)
 
     def number(pad: str) -> str:
@@ -1211,7 +1236,7 @@ def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
 
     # A pad the footprint numbers past the page's count is on the chip and
     # is no pin of it: reached, so no resistor is crossed from it, and named.
-    named = {**dict(table.not_gpio), **{
+    named = {**not_gpio, **{
         number(pad): f"not a pin of the part (past the page's {table.pins})"
         for pad, _ in chip.pads
         if number(pad).isdigit() and int(number(pad)) > table.pins}}
@@ -1221,7 +1246,7 @@ def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
         return [pad for pad, on in chip.pads if on == net]
 
     traced: dict[str, Traced] = {}
-    for net in dict.fromkeys(net for net in header if net):
+    for net in dict.fromkeys(net for net in (*header, *asked) if net):
         reached, crossed = pads_on(net), []
         for part in parts if not reached else ():
             nets = [on for _, on in part.pads]
@@ -1264,7 +1289,15 @@ def _trace(chip: _Part, parts: list[_Part], header: list[str | None],
         if reached:
             via = f"{' -> '.join(chain)} -> {chip.name} {at} ({table.cite})"
             pin = ChipPin(f"GPIO{numbered[0]}", numbered[0]) if numbered else None
+            if net in asked and len(reached) == 1 and number(reached[0]) in not_gpio:
+                pin = ChipPin(not_gpio[number(reached[0])], None)
             traced[net] = Traced(pin, via)
+        if net in asked and (net not in traced or traced[net].pin is None):
+            raise PindefError(
+                f"{net!r} is asked for by name and reaches "
+                f"{f'{chip.name} {at}' if reached else f'no pad of {chip.name}'}, "
+                f"which is not one pin of the part"
+            )
     return traced
 
 
@@ -1964,7 +1997,7 @@ class Package:
     #: since `--fetch` skips every `cloned=False` package.
     fetch: str | None = None
     #: Where a board file's pins are read against a chip's datasheet table,
-    #: that table.
+    #: that table. `Source.pin_table` where the package is several chips'.
     pin_table: board_manifest.PinTable | None = None
 
     def how_to_fetch(self) -> str:
@@ -2016,6 +2049,9 @@ class Source:
     #: chip. A claim from it carries this as `Claim.family`, and a pad whose
     #: every claim does is `pin_source: "family"` in the board file (OH-173).
     family: bool = False
+    #: The datasheet table this source's pads are read against, where its
+    #: package is several chips' and cannot carry one: `seeed_pcb_numbered`.
+    pin_table: board_manifest.PinTable | None = None
 
     def pins(self, checkout: pathlib.Path,
              texts: tuple[str, ...]) -> tuple[dict[str, typing.Any], tuple[str, ...]]:
@@ -2269,6 +2305,16 @@ _ESP32C3 = (
     zephyr_connector("xiao_esp32c3", flat_gpio),
     arduino_flat("arduino-esp32", "XIAO_ESP32C3"),
 )
+#: The SMD pads' `EN` (OH-611). Seeed's file puts the net `EN` on the
+#: ESP32-C3FH4's pad 7 and names a pin function on none of that footprint's
+#: pads, so the number is read against Espressif's own pin table, which
+#: names pin 7 `CHIP_EN`: a caption, and no row of esp32c3.py's `HEADER`. The
+#: table is the manifest's, under the name Seeed's footprint has. Not the
+#: DIP's, which has no `EN` pad.
+_ESP32C3_SMD = _ESP32C3 + (
+    seeed_pcb_numbered("ESP32-C3.kicad_pcb", ("EN",), dataclasses.replace(
+        board_manifest.ESP32_C3FH4, package="QFN32G-0.5-5X5MM")),
+)
 #: The SMD footprint's JTAG pads. With `BOOT` they are five pads read from
 #: Seeed's own board file for each board (OH-200), the only source wired in
 #: for them: no file the two boards read from a board-support package defines
@@ -2603,24 +2649,6 @@ _RP2350_BOOT = (
      "after reset and enter BOOTSEL if it is driven low, so this pad is that "
      "strap and there is no GPIO number for it to have"),
 )
-#: **The C3's EN is the one XIAO SMD EN pad not captioned** (OH-290), and
-#: not because its copper is unread: Seeed's `ESP32-C3.kicad_pcb` puts the
-#: net `EN` on the ESP32-C3FH4's pad 7, as the C5's and C6's files put theirs
-#: on a pad they name `CHIP_PU`. Its footprint names a pin function on none of
-#: its pads, so what the file joins the label to is a pad number, and this
-#: tool reads no pin from a pad number. No source the C3 boards resolve from
-#: reads this file; the digest says which copy the sentence was read from,
-#: and `test_the_xiao_esp32_smd_en_pads_say_what_seeeds_own_board_files_join_them_to`
-#: reads every clause of it back.
-_ESP32C3_EN = (
-    ("EN",
-     "Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net named "
-     "for this label, 'EN', on pad 7 of the ESP32-C3FH4, and names a pin "
-     "function on none of that footprint's pads, so the file joins this pad "
-     "to a pad number and not to a pin; no pin is read here from a pad "
-     "number, where the C5's and C6's own board files name the pad their EN "
-     "reaches 'CHIP_PU'"),
-)
 # The nRF54L15's own debug pads carry no reason since OH-172 slice 2's
 # review: `_NRF54L15` traces them, and the board file names each pad.
 
@@ -2815,8 +2843,8 @@ _NRF54LM20A_OTHER = (("SHPHLD", _POWER_IC),)
 
 BOARDS = {
     "XIAO-ESP32-C3-DIP": Board("ESP32-C3", _ESP32C3),
-    "XIAO-ESP32-C3-DIP-SMD": Board("ESP32-C3", _ESP32C3, reasons=_ESP32C3_EN),
-    "XIAO-ESP32-C3-SMD": Board("ESP32-C3", _ESP32C3, reasons=_ESP32C3_EN),
+    "XIAO-ESP32-C3-DIP-SMD": Board("ESP32-C3", _ESP32C3_SMD),
+    "XIAO-ESP32-C3-SMD": Board("ESP32-C3", _ESP32C3_SMD),
     "XIAO-ESP32-C5-DIP": Board("ESP32-C5", _ESP32C5, on_board=("LED",)),
     "XIAO-ESP32-C5-SMD": Board("ESP32-C5", _ESP32C5, on_board=("LED",)),
     "XIAO-ESP32-C6-DIP": Board("ESP32-C6", _ESP32C6, on_board=("LED",)),
@@ -3221,8 +3249,8 @@ def cad_reasons_clause(cited: tuple[str, ...]) -> str:
 
     `cited` is those pads' labels, from `read_off_cad`. A reason is typed in
     `Board.reasons`, not read from a source in `packages`, so the CAD it cites
-    need not be one of them: on the RP2350 SMD it is Seeed's RP2350.kicad_pcb,
-    and no pin of that board is read from it.
+    need not be one of them: the RP2350 SMD's was not before OH-290 read its
+    `EN` from Seeed's RP2350.kicad_pcb.
     """
     if not cited:
         return ""
@@ -3515,7 +3543,9 @@ def board_report(
                 "licence": PACKAGES[package].licence,
                 **({"pin_table": {"cite": table.cite, "url": table.url,
                                   "sha256": table.pdf_sha256}}
-                   if (table := PACKAGES[package].pin_table) else {}),
+                   if (table := PACKAGES[package].pin_table or next(
+                       (source.pin_table for source in board.sources
+                        if source.package == package and source.pin_table), None)) else {}),
             }
             for package in packages
         ],
@@ -3926,7 +3956,7 @@ def assumption_for(chip: str, described: bool, covered: bool,
                    keyed_by: tuple[str, ...] = (), manifest: bool = False,
                    cad: tuple[str, ...] = (), answered: tuple[str, ...] = (),
                    captions: tuple[tuple[str, str], ...] = (),
-                   not_read: str = "") -> str:
+                   off_page: tuple[str, ...] = (), not_read: str = "") -> str:
     """What a board file says about its own `pin`, `chip_pin` and `chip_index`.
 
     Three shapes, because three things can be true of a board. `pin` is null
@@ -3960,13 +3990,16 @@ def assumption_for(chip: str, described: bool, covered: bool,
     pad is not -- so the sentence says no more. `chip_index` is null on it
     for that reason and not the unnumbered sentence's, so it is said apart,
     after that one, and the uncovered sentence counts only the pins the gate
-    takes as the ones "in a spelling this tool recognises".
+    takes as the ones "in a spelling this tool recognises". `off_page` is the
+    captions whose name is the datasheet's and not the footprint's, which
+    only numbers the pad (OH-611), and theirs is a sentence that says so.
     """
     def listed(items: list[str]) -> str:
         return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]
 
     joined = [(label, pin) for label, pin in captions if _GPIO_JOINED.match(pin)]
-    captions = [one for one in captions if one not in joined]
+    paged = [one for one in captions if one[0] in off_page]
+    captions = [one for one in captions if one not in joined and one not in paged]
     captioned = ""
     if captions:
         one = len(captions) == 1
@@ -3977,6 +4010,16 @@ def assumption_for(chip: str, described: bool, covered: bool,
             f"number, so {'its' if one else 'their'} `chip_pin` is a caption only: "
             f"`chip_index` is null and no level is read through it."
         )
+    if paged:
+        one = len(paged) == 1
+        captioned += (
+            f" {listed([f'`{label}`' for label, _ in paged])} "
+            f"{'reaches a pad' if one else 'reach pads'} the vendor's footprint "
+            f"numbers and does not name; the pin table cited in `pindefs` names "
+            f"{'it' if one else 'them'} {listed([f'`{pin}`' for _, pin in paged])}, "
+            f"with no GPIO number, so {'its' if one else 'their'} `chip_pin` is a "
+            f"caption only: `chip_index` is null and no level is read through it."
+        )
     if joined:
         one = len(joined) == 1
         captioned += (
@@ -4167,6 +4210,10 @@ def filled_board(
     ))
     captions = tuple((pad["label"], pad["chip_pin"]) for pad in pads
                      if pad["chip_pin"] is not None and not _CHIP_PIN_NAME.match(pad["chip_pin"]))
+    # The captions a datasheet's pin table named, by the claim that cites it.
+    cites = [entry["pin_table"]["cite"] for entry in report["packages"] if "pin_table" in entry]
+    off_page = tuple(entry["label"] for entry in report["pads"]
+                     if any(cite in source for cite in cites for source in entry["sources"]))
     # The caption sentence says `chip_index` is null, so a caption with a
     # number is refused here rather than written beside a sentence it
     # contradicts (OH-172 slice 2's review).
@@ -4205,7 +4252,7 @@ def filled_board(
                 report["chip"], described, covered, spellings,
                 report["resolved"], report["unresolved"], keyed_by,
                 manifest=name in MANIFEST, cad=cad, answered=answered,
-                captions=captions, not_read=BOARDS[name].not_read,
+                captions=captions, off_page=off_page, not_read=BOARDS[name].not_read,
             )
             filled_document["pindefs"] = pindefs
     if "pindefs" not in filled_document:
diff --git a/webui/boards/XIAO-ESP32-C3-DIP-SMD.json b/webui/boards/XIAO-ESP32-C3-DIP-SMD.json
index 5f72793a..4097b87f 100644
--- a/webui/boards/XIAO-ESP32-C3-DIP-SMD.json
+++ b/webui/boards/XIAO-ESP32-C3-DIP-SMD.json
@@ -7,10 +7,10 @@
     "file": "webui/boards/XIAO-ESP32-C3-DIP-SMD.svg"
   },
   "derivation": "Generated by tools/import_board.py from the vendor's own KiCad footprint. Pad centres are exact millimetres from a 22.48 x 18.43 mm extent, plus a 1.0 mm margin. Pin names joined from Seeed_Studio_XIAO_Series.kicad_sym on pad number. A pin is in group 'underside' where it meets the module's underside: every land of it wholly inside the footprint's F.Fab outline, or, reaching it, over copper that ESP32-C3.kicad_pcb, the module's own board file, puts on B.Cu alone and over no plated-through pad. Nothing here was measured off an image. Scaled at 8.0 px/mm.",
-  "assumption": "Every `pin` is null: that field is the rcontrol pin index of a PICSimLab board implementation (webui/pinmap.py), and none exists for this board. `chip_pin` and `chip_index` are what tools/import_pindefs.py read out of the board-support packages named in `pindefs`; a pad whose `chip_pin` is null says why in `why_null`. webui/boards/esp32c3.py reads a level through the same table, for the pads it keys and no others, and the pin view's `modelled` flag says which those are: a `chip_pin` is a caption and does not by itself make a pad answer, and a pad without one is drawn and reported as not modelled.",
+  "assumption": "Every `pin` is null: that field is the rcontrol pin index of a PICSimLab board implementation (webui/pinmap.py), and none exists for this board. `chip_pin` and `chip_index` are what tools/import_pindefs.py read out of the sources named in `pindefs`: the vendor's own CAD, `seeed-pcb`, for `EN`, and the board-support packages for the rest; a pad whose `chip_pin` is null says why in `why_null`. webui/boards/esp32c3.py reads a level through the same table, for the pads it keys and no others, and the pin view's `modelled` flag says which those are: a `chip_pin` is a caption and does not by itself make a pad answer, and a pad without one is drawn and reported as not modelled. `EN` reaches a pad the vendor's footprint numbers and does not name; the pin table cited in `pindefs` names it `CHIP_EN`, with no GPIO number, so its `chip_pin` is a caption only: `chip_index` is null and no level is read through it.",
   "pindefs": {
     "generated_by": "tools/import_pindefs.py",
-    "derivation": "Generated by tools/import_pindefs.py from the board-support packages in `packages`, at those revisions. No `chip_pin` was inferred from the CAD, the silkscreen or a pinout image: a label resolves only when every package covering the board that defines it names the same pin, and `python tools/import_pindefs.py <board>` prints the file that named it. The reason given for `EN` having no `chip_pin` cites the vendor's own board CAD.",
+    "derivation": "Generated by tools/import_pindefs.py from the sources in `packages`, at those revisions, and not every one of them is a board-support package. The vendor's own CAD among them, `seeed-pcb`, answered `EN`; the board-support packages, `arduino-esp32`, `zephyr`, answered every other pad that resolves. Nothing was inferred from the silkscreen or a pinout image: a label resolves only when every source in `packages` that defines it names the same pin, and `python tools/import_pindefs.py <board>` prints the file that named it.",
     "packages": [
       {
         "name": "arduino-esp32",
@@ -18,6 +18,17 @@
         "revision": "2787dab",
         "licence": "LGPL-2.1-or-later"
       },
+      {
+        "name": "seeed-pcb",
+        "repository": "https://wiki.seeedstudio.com/ -- each XIAO's own page, as a zip",
+        "revision": "fe4d97040b09",
+        "licence": "none stated",
+        "pin_table": {
+          "cite": "ESP32-C3 Series Datasheet v2.4, p. 67, ESP32-C3 Consolidated Pin Overview: Pin No. against IO MUX Function 1",
+          "url": "https://www.espressif.com/sites/default/files/documentation/esp32-c3_datasheet_en.pdf",
+          "sha256": "833fc000b4b3c3d39c496fcbd597fed5806956503ce7390b19cc8ae82f19f968"
+        }
+      },
       {
         "name": "zephyr",
         "repository": "https://github.com/zephyrproject-rtos/zephyr.git",
@@ -25,8 +36,8 @@
         "licence": "Apache-2.0"
       }
     ],
-    "resolved": 15,
-    "unresolved": 7,
+    "resolved": 16,
+    "unresolved": 6,
     "disputed": 0,
     "on_board": []
   },
@@ -151,9 +162,9 @@
     {
       "label": "EN",
       "pin": null,
-      "chip_pin": null,
+      "chip_pin": "CHIP_EN",
       "chip_index": null,
-      "why_null": "Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net named for this label, 'EN', on pad 7 of the ESP32-C3FH4, and names a pin function on none of that footprint's pads, so the file joins this pad to a pad number and not to a pin; no pin is read here from a pad number, where the C5's and C6's own board files name the pad their EN reaches 'CHIP_PU'",
+      "pin_source": "own",
       "x": 140.2,
       "y": 71.6,
       "group": "underside",
diff --git a/webui/boards/XIAO-ESP32-C3-SMD.json b/webui/boards/XIAO-ESP32-C3-SMD.json
index b190f0ad..0e88c7e8 100644
--- a/webui/boards/XIAO-ESP32-C3-SMD.json
+++ b/webui/boards/XIAO-ESP32-C3-SMD.json
@@ -7,10 +7,10 @@
     "file": "webui/boards/XIAO-ESP32-C3-SMD.svg"
   },
   "derivation": "Generated by tools/import_board.py from the vendor's own KiCad footprint. Pad centres are exact millimetres from a 18.91 x 22.55 mm extent, plus a 1.0 mm margin. Pin names joined from Seeed_Studio_XIAO_Series.kicad_sym on pad number. A pin is in group 'underside' where it meets the module's underside: every land of it wholly inside the footprint's F.Fab outline, or, reaching it, over copper that ESP32-C3.kicad_pcb, the module's own board file, puts on B.Cu alone and over no plated-through pad. Nothing here was measured off an image. Scaled at 8.0 px/mm.",
-  "assumption": "Every `pin` is null: that field is the rcontrol pin index of a PICSimLab board implementation (webui/pinmap.py), and none exists for this board. `chip_pin` and `chip_index` are what tools/import_pindefs.py read out of the board-support packages named in `pindefs`; a pad whose `chip_pin` is null says why in `why_null`. webui/boards/esp32c3.py reads a level through the same table, for the pads it keys and no others, and the pin view's `modelled` flag says which those are: a `chip_pin` is a caption and does not by itself make a pad answer, and a pad without one is drawn and reported as not modelled.",
+  "assumption": "Every `pin` is null: that field is the rcontrol pin index of a PICSimLab board implementation (webui/pinmap.py), and none exists for this board. `chip_pin` and `chip_index` are what tools/import_pindefs.py read out of the sources named in `pindefs`: the vendor's own CAD, `seeed-pcb`, for `EN`, and the board-support packages for the rest; a pad whose `chip_pin` is null says why in `why_null`. webui/boards/esp32c3.py reads a level through the same table, for the pads it keys and no others, and the pin view's `modelled` flag says which those are: a `chip_pin` is a caption and does not by itself make a pad answer, and a pad without one is drawn and reported as not modelled. `EN` reaches a pad the vendor's footprint numbers and does not name; the pin table cited in `pindefs` names it `CHIP_EN`, with no GPIO number, so its `chip_pin` is a caption only: `chip_index` is null and no level is read through it.",
   "pindefs": {
     "generated_by": "tools/import_pindefs.py",
-    "derivation": "Generated by tools/import_pindefs.py from the board-support packages in `packages`, at those revisions. No `chip_pin` was inferred from the CAD, the silkscreen or a pinout image: a label resolves only when every package covering the board that defines it names the same pin, and `python tools/import_pindefs.py <board>` prints the file that named it. The reason given for `EN` having no `chip_pin` cites the vendor's own board CAD.",
+    "derivation": "Generated by tools/import_pindefs.py from the sources in `packages`, at those revisions, and not every one of them is a board-support package. The vendor's own CAD among them, `seeed-pcb`, answered `EN`; the board-support packages, `arduino-esp32`, `zephyr`, answered every other pad that resolves. Nothing was inferred from the silkscreen or a pinout image: a label resolves only when every source in `packages` that defines it names the same pin, and `python tools/import_pindefs.py <board>` prints the file that named it.",
     "packages": [
       {
         "name": "arduino-esp32",
@@ -18,6 +18,17 @@
         "revision": "2787dab",
         "licence": "LGPL-2.1-or-later"
       },
+      {
+        "name": "seeed-pcb",
+        "repository": "https://wiki.seeedstudio.com/ -- each XIAO's own page, as a zip",
+        "revision": "fe4d97040b09",
+        "licence": "none stated",
+        "pin_table": {
+          "cite": "ESP32-C3 Series Datasheet v2.4, p. 67, ESP32-C3 Consolidated Pin Overview: Pin No. against IO MUX Function 1",
+          "url": "https://www.espressif.com/sites/default/files/documentation/esp32-c3_datasheet_en.pdf",
+          "sha256": "833fc000b4b3c3d39c496fcbd597fed5806956503ce7390b19cc8ae82f19f968"
+        }
+      },
       {
         "name": "zephyr",
         "repository": "https://github.com/zephyrproject-rtos/zephyr.git",
@@ -25,8 +36,8 @@
         "licence": "Apache-2.0"
       }
     ],
-    "resolved": 15,
-    "unresolved": 7,
+    "resolved": 16,
+    "unresolved": 6,
     "disputed": 0,
     "on_board": []
   },
@@ -85,9 +96,9 @@
     {
       "label": "EN",
       "pin": null,
-      "chip_pin": null,
+      "chip_pin": "CHIP_EN",
       "chip_index": null,
-      "why_null": "Seeed's own ESP32-C3.kicad_pcb (sha256:fe4d97040b09) puts the net named for this label, 'EN', on pad 7 of the ESP32-C3FH4, and names a pin function on none of that footprint's pads, so the file joins this pad to a pad number and not to a pin; no pin is read here from a pad number, where the C5's and C6's own board files name the pad their EN reaches 'CHIP_PU'",
+      "pin_source": "own",
       "x": 73.3,
       "y": 55.6,
       "group": "underside",
```

**Note 2026-12-25, to land it:** claim the five files, apply the diff with `git apply --3way`, run tests/rules/test_import_pindefs.py, tests/rules/test_import_pindefs_captions.py, tests/webui/test_pin_view.py and tests/webui/test_board_catalogue.py, then `python tools/checkall.py`.

- Before OH-645 landed it applied over OH-644's patch (6b852f60), and both test files passed there. Not tried again since.
- Over OH-536's version (local branch `oh-536-snap5`, 2a9ff9fe) it conflicts only in the running counts of tests/rules/test_import_pindefs.py. The sums are right: `naming` 672, `supplies` 229, `boards` 16, `captions` 5. With them that file passes.

**Note 2026-12-25, whole suite with the change:** on 1f985ea8 with the vendor files on disk, everything passes but three tests of tests/rules/test_compose_board_3d.py, which fail the same way without it: `test_every_composed_boards_placements_are_drawn_or_explained`, `test_each_manifest_board_counts_the_same_things_bodyless` and `test_every_manifest_passive_is_drawn_as_the_kind_its_vendor_states`. check_licenses, check_deltas, check_banned_symbols and check_board_claims exit 0. check_layering, check_board_contract and check_part_schemas exit 3, SKIPPED, with and without the change: this machine has no PICSimLab source, so they checked nothing.

**Note 2026-12-25, over OH-645:** rebased onto 1e3f0e87; only context lines changed. The four test files above pass with the vendor files on disk (248 passed, 27 skipped). With `third_party/seeed-pcb` absent the two pindefs files pass (127 passed, 43 skipped), and a wrong EN name planted in XIAO-ESP32-C3-SMD.json fails there. The whole suite was not run again after this rebase.

**Note 2026-12-25, what it waits for:** OH-536, in progress, which claims tools/import_pindefs.py and tests/rules/test_import_pindefs.py. Nothing else: OH-645 is done. The change is written, tested and approved: local branch `oh-611-owner-r2`, commit 468c0db9, and the patch above. Files: those two, tests/rules/test_import_pindefs_captions.py, webui/boards/XIAO-ESP32-C3-SMD.json and webui/boards/XIAO-ESP32-C3-DIP-SMD.json. Leave it blocked until OH-536 is done.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tools/import_pindefs.py, OH-536 to stop claiming tests/rules/test_import_pindefs.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
