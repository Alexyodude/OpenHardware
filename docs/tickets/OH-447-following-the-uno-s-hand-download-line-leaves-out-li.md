---
id: OH-447
title: Following the Uno's hand-download line leaves out License.txt, and the licence
  test then fails
status: in-progress
priority: P3
owner: batch-oh-447-worker
created: '2026-12-24'
touches:
- tools/board_sources.py
- tests/rules/test_board_sources.py
---

Found in OH-431's review and reproduced. The arduino-uno row reads its licence from License.txt, but Fetch.extract names only UNO-TH_Rev3e.brd and UNO-TH_Rev3e.sch, so a reader who follows the printed lines gets third_party/arduino-uno/ without it. test_a_licence_read_from_a_fetched_file_is_in_that_file in tests/rules/test_board_sources.py then fails, because the directory exists and lacks the file. This was so before OH-431 too. It is the only https-archive row with a licence file. All three files sit under A000066-cad-files/ inside the zip. Done when following the printed lines exactly leaves that test passing, and a test fails without the change.

**Note 2026-12-24:** arduino-uno's Fetch.extract now names License.txt. Checked against the real zip (303265 bytes, files under A000066-cad-files/): with the three printed files in third_party/arduino-uno/, the licence test passes the Uno and skips only for the other unfetched rows. tools/checkall.py: 12/12.
