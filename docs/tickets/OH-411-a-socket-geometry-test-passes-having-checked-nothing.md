---
id: OH-411
title: A socket-geometry test passes having checked nothing where no socket is built
status: in-progress
priority: P3
owner: batch-oh-407
created: '2026-12-24'
touches:
- tests/rules/test_compose_board_3d.py
---

tests/rules/test_compose_board_3d.py test_rounding_the_shell_did_not_move_the_part loops over model_from_datasheet.SOCKETS and continues past every one whose mesh or board file is absent, so in a checkout with nothing fetched it passes having asserted nothing. It should skip by name, naming the missing files, as test_the_usb_c_shell_is_an_obround_and_not_a_box does since OH-405. Seen while fixing OH-405.
