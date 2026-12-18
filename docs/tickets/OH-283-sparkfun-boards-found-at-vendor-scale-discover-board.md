---
id: OH-283
title: 'SparkFun boards found at vendor scale: discover_boards.py for an organisation
  with no PCB naming convention'
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/discover_boards.py
- tests/rules/test_discover_boards.py
---

Follow-up of OH-249. tools/discover_boards.py joins a vendor's PCB repositories to the BSP variants naming the same board, on the repository name and the boards.txt name as sorted words, and is pinned for Adafruit only, because Adafruit marks a PCB repository by 'PCB' in its name. SparkFun's repositories carry no such marker (tools/board_sources.py's row states how many there are), so a VENDORS row for it needs a different statement of which repositories are boards -- a board file in the tree (.brd/.kicad_pcb), read from each repository's tree as OH-249 already reads joined trees -- and its listing pinned the same way. DONE WHEN python tools/discover_boards.py sparkfun replays a pinned listing and a test holds the rule that says which repositories are PCB repositories.

**Note 2026-12-18:** Done 2026-12-18 (8c74c60). A vendor row now states how it marks a PCB repository: Adafruit's `marker` is "name" (its CAD words, unchanged), and the new sparkfun row's is "tree": a repository SparkFun owns, not a fork, whose own tree holds a `.brd` or `.kicad_pcb` at any depth. A schematic alone or an EAGLE `.lbr` is not one, and a repository whose tree the listing does not hold is never one. So a SparkFun fetch reads the tree of every repository it owns (candidates()), not only the joined. read_tree now returns a tree with no commit and no paths for a repository nobody has pushed to: sparkfun/pxt-gator-faker has no HEAD and ended the whole fetch. Tests in tests/rules/test_discover_boards.py, which fail to collect on the old code: test_sparkfun_marks_a_pcb_repository_by_a_board_file_in_its_tree (the rule), test_adafruit_still_marks_a_pcb_repository_by_its_name, test_an_unknown_pcb_mark_is_refused_by_name, test_a_sparkfun_fetch_reads_every_tree_it_owns_and_joins_on_the_board_files, test_an_empty_repository_reads_as_a_tree_with_no_commit_and_no_file.

The pinned listing (sha256 fc72c1a0..., 4.5 MB, git-ignored like Adafruit's) was read 2026-12-18 in a cloud session where GitHub's org endpoint is refused, so its repositories came from the search API (org:sparkfun fork:true, split by creation year, 1,503 = the search total, none incomplete) through fetch() with list_repositories replaced, and every tree by the tool's own read_tree. `python tools/discover_boards.py sparkfun` then replays it: 1,503 repositories, 1,440 its own, 863 with a board file; 15 joined (ESP32 Thing, Thing Plus, MicroMod ESP32, ESP32-S2/S3/C5/C6 Thing Plus, IoT RedBoard ESP32 and RP2350, Thing Plus and Pro Micro RP2040/RP2350, Pro Micro ESP32-C3, IoT Node LoRaWAN), 4 ambiguous and printed so (the IoT RedBoard ESP32-P4's WiFi and PoE boards share one repository; the XRP Controller's repository holds its beta's board too), 846 CAD with no variant, 4 variants with no CAD (LoRa Gateway 1-Channel, MicroMod RP2040, ESP32-C6 Qwiic Pocket, ESP32 Thing Plus C). A machine without that file runs `--fetch`, which reads the org endpoint, and gets a `.json.new` with its own pin to set if SparkFun has changed since.
