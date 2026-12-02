---
id: OH-284
title: discover_boards.py reads a third vendor-stated name, the board file's own title,
  so a board whose repository is named differently from its boards.txt entry is joined
  and cites it
status: open
priority: P3
created: '2026-12-03'
---

Follow-up of OH-249. A join there rests on the repository name and the boards.txt name only. The replay of the pinned Adafruit listing prints, under variant with no CAD, a board this repository already holds a hand-picked row for: boards.txt 'Adafruit ESP32 Feather' (arduino-esp32/variants/feather_esp32) is tools/board_sources.py's adafruit-huzzah32, whose repository name carries HUZZAH32 and whose words therefore differ. The board file's own name in the tree (already read into the listing for joined repositories) and the README title are the vendor's other statements of which board it is; reading them would join such a board while still citing what matched, and printing an ambiguity rather than choosing where two names disagree. DONE WHEN a test holds a join made on a board-file title, and the replay names which of the names each join matched.
