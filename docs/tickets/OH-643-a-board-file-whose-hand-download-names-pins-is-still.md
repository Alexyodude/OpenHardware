---
id: OH-643
title: A board file whose hand download names pins is still checked only where it
  was downloaded
status: in-progress
priority: P3
owner: moi/batch-oh-642
created: '2026-12-25'
touches:
- tests/rules/test_import_pindefs_captions.py
---

Found by OH-610. CI has no third_party/seeed-pcb/, so the committed-file tests in tests/rules/test_import_pindefs.py leave out every board that reads it. OH-610 covers XIAO-RP2350-SMD, whose download answers only a caption. Still left out: XIAO-ESP32-C5 DIP and SMD and XIAO-ESP32-C6 DIP and SMD (and so esp32c5.py's and esp32c6.py's HEADER), XIAO-MG24 DIP and SMD, XIAO-nRF54l15 DIP and SMD, XIAO-nRF54LM20A DIP and SMD. Their downloads answer pins, some of them HEADER rows (C5 and C6 MTDI, MTDO, MTMS, MTCK, BOOT), so standing in for them means CI trusting committed pin answers, held to the reader only where the download is present. That is the choice to make here. Also: test_the_committed_board_files_match_the_generator raises the compiler skip before the unfetched one, so on a runner with neither it names only the compiler's boards; that file is claimed by another ticket today.

**Note 2026-12-25:** Choice taken: CI trusts a pinned table of what each seeed-pcb file answers (tests/rules/test_import_pindefs_captions.py), held to the readers wherever the download is present and to the labels the registry asks for everywhere. An opus critic approved the choice and the change; its label-check finding is fixed. Mutation-checked: a consistent wrong C5 MTDI pin and an nRF54L15 SWDIO name pass the old suite and fail the new test. tests/rules: 1064 passed, 388 skipped, 1 xfailed before the label check was added. check_layering, check_board_contract and check_part_schemas skip here (no PICSimLab source). ralph's reviewer-approval and closeout records are missing, as for every MOI worker.
