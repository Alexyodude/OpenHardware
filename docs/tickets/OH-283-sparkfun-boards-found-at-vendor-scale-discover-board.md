---
id: OH-283
title: 'SparkFun boards found at vendor scale: discover_boards.py for an organisation
  with no PCB naming convention'
status: open
priority: P3
created: '2026-12-03'
---

Follow-up of OH-249. tools/discover_boards.py joins a vendor's PCB repositories to the BSP variants naming the same board, on the repository name and the boards.txt name as sorted words, and is pinned for Adafruit only, because Adafruit marks a PCB repository by 'PCB' in its name. SparkFun's repositories carry no such marker (tools/board_sources.py's row states how many there are), so a VENDORS row for it needs a different statement of which repositories are boards -- a board file in the tree (.brd/.kicad_pcb), read from each repository's tree as OH-249 already reads joined trees -- and its listing pinned the same way. DONE WHEN python tools/discover_boards.py sparkfun replays a pinned listing and a test holds the rule that says which repositories are PCB repositories.
