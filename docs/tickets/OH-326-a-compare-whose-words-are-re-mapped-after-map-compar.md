---
id: OH-326
title: A compare whose words are re-mapped after map_compare loses its event without
  a word
status: done
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/cortexm0/test_board_counter.py
---

Found 2026-12-03 by OH-311's architect review. map_compare refuses compare, event and enable words that are not plain map_register words, but checks only at attach time. A board that later re-maps one of them (say the event word as a map_mirror) keeps the compare attached; tick_compares (core/cortexm0/cpu.cc) still writes 1 into that entry's own value, but a mirror answers a read from its source word, so firmware never sees the event and nothing reports it. That takes a board's own misuse, so nothing is wrong today. Done when: either re-mapping a word a compare uses drops or refuses the compare, or tick_compares re-checks is_plain_word and skips; a test shows which. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.

**Note 2026-12-14:** Landed in 05a7320, the skip option. Cpu::compare_serves holds a compare's compare, event and gate words to map_compare's plain-word rule (is_plain_word) while it runs; tick_compares asks it only once the count moved, and OH-325's pend_gated_compares asks it too, so a mapped-over gate pends nothing on a write either. Skipped rather than dropped at the remap, so a compare follows the map as it already follows its counter: a plain word mapped back serves again, and the test shows both halves. Red then green: test_a_compare_whose_word_is_mapped_over_does_nothing_until_it_is_plain and test_a_gate_mapped_over_neither_pends_at_a_match_nor_on_a_write both failed against bc4db89 (the line pended) and pass. No new ABI number: it rides 22, whose abi.py comment now names OH-326. OH-324's rebase meets compare_serves beside compares_ in cpu.h and one guard in tick_compares; no Counter field changed.
