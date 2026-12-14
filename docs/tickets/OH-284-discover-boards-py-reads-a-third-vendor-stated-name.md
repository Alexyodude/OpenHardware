---
id: OH-284
title: discover_boards.py reads a third vendor-stated name, the board file's own title,
  so a board whose repository is named differently from its boards.txt entry is joined
  and cites it
status: done
priority: P3
created: '2026-12-03'
touches:
- tools/discover_boards.py
- tests/rules/test_discover_boards.py
---

Follow-up of OH-249. A join there rests on the repository name and the boards.txt name only. The replay of the pinned Adafruit listing prints, under variant with no CAD, a board this repository already holds a hand-picked row for: boards.txt 'Adafruit ESP32 Feather' (arduino-esp32/variants/feather_esp32) is tools/board_sources.py's adafruit-huzzah32, whose repository name carries HUZZAH32 and whose words therefore differ. The board file's own name in the tree (already read into the listing for joined repositories) and the README title are the vendor's other statements of which board it is; reading them would join such a board while still citing what matched, and printing an ambiguity rather than choosing where two names disagree. DONE WHEN a test holds a join made on a board-file title, and the replay names which of the names each join matched.

**Note 2026-12-14:** DONE: tools/discover_boards.py joins on a third vendor-stated name, each board file's title (its name less its suffix) read from the repository's tree beside the repository name, and the matched line names which of them a join matched, with a not-matched line for the rest (0bb8880). A repository whose name and a board file's title read two different boards is ambiguous, printed with both names, and neither join is made. test_a_board_is_joined_on_its_board_file_title_and_cites_it holds a join made on a title alone; test_main_replays_the_pinned_listing_offline holds that the replay names the matched names; both, with the disagreement and fetch tests, failed on the earlier tool (5 failed, 20 passed) and pass now (25 passed). A fetch now reads the tree of every PCB repository, not only those the name joins, since a title is read before the join: the next Adafruit fetch is a different listing and a re-pin. NOT DONE: (1) the README title is not read -- a blobless clone holds no file contents, so the listing has none to read. (2) The replay of the pinned third_party/listings/adafruit.json was not run: that file is not on disk in this checkout, and GitHub's org listing endpoint is refused from here, so it cannot be re-fetched. (3) The motivating board does not join on its title either: 'Adafruit HUZZAH32 ESP32 Feather.brd' (board_sources.py's own cell) reads '32 32 esp feather huzzah', and boards.txt featheresp32 'Adafruit ESP32 Feather' reads '32 esp feather'; a near miss is still not joined.
