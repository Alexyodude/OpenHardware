---
id: OH-324
title: A mapped counter can be started, stopped and cleared by a board's TASKS words
status: open
priority: P2
created: '2026-12-03'
---

Found 2026-12-03 under OH-311. A map_counter counter runs from the moment it is mapped. An nRF52 RTC's COUNTER does not run until TASKS_START is written and stops at TASKS_STOP, and TASKS_CLEAR sets it to 0 (PS v1.7 §6.22.10); firmware that clears the RTC before arming a compare relies on that. With OH-311's map_compare, a compare set relative to a cleared counter fires at the wrong time. Done when: a counter can be bound to start, stop and clear trigger words, its value holds while stopped and restarts from 0 on clear, compares follow it, and a test drives each. Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py (plus tests/cortexm0/test_board_counter.py). No touches stated: those files are claimed by OH-311 until it lands, and a second open claim fails check_ticket_claims (rules/ticket-claims.md §2); take them with `tickets.py set --touch` once OH-311 is done.
