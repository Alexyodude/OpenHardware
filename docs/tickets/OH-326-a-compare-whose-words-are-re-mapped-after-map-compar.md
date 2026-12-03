---
id: OH-326
title: A compare whose words are re-mapped after map_compare loses its event without
  a word
status: open
priority: P3
created: '2026-12-03'
---

Found 2026-12-03 by OH-311's architect review. map_compare refuses compare, event and enable words that are not plain map_register words, but checks only at attach time. A board that later re-maps one of them (say the event word as a map_mirror) keeps the compare attached; tick_compares (core/cortexm0/cpu.cc) still writes 1 into that entry's own value, but a mirror answers a read from its source word, so firmware never sees the event and nothing reports it. That takes a board's own misuse, so nothing is wrong today. Done when: either re-mapping a word a compare uses drops or refuses the compare, or tick_compares re-checks is_plain_word and skips; a test shows which. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.
