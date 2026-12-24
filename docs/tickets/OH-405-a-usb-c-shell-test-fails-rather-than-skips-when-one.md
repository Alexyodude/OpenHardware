---
id: OH-405
title: A USB-C shell test fails rather than skips when one socket's board file is
  not fetched
status: in-progress
priority: P3
owner: batch-oh-405-worktree
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
- docs/tickets/OH-405-*
---

`test_the_usb_c_shell_is_an_obround_and_not_a_box` in `tests/rules/test_compose_board_3d.py` passes over a socket in `model_from_datasheet.SOCKETS` whose mesh is not built or whose board file is not fetched, skips when that is all of them, and otherwise asserts that three were checked. So a checkout with two sockets built and `XIAO STM32C5.kicad_pcb` not fetched fails with '2 sockets are built, and there are three' and names nothing. Seen on 2026-12-24 while reviewing OH-402: USB2.0-TYPE-C_short had neither its board file nor its mesh in that checkout. Done when that state skips, naming the missing file, and a socket the list gains or loses still fails where everything is present.
