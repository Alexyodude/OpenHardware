---
id: OH-421
title: Five board-catalogue tests fail without saying why in a checkout whose cores
  are not built
status: done
priority: P3
owner: batch-oh-421
created: '2026-12-24'
touches:
- tests/webui/test_board_catalogue.py
---

Found while running checkall for OH-409, on 2026-12-24. In a new worktree with no build/ directory, tests/webui/test_board_catalogue.py fails five tests: test_a_board_is_runnable_only_when_its_core_is_built_and_it_is_described, test_a_built_core_without_a_board_description_is_not_runnable, test_the_cortexm0_row_left_the_backlog_when_the_samd21_was_described, test_running_firmware_is_a_separate_claim_from_being_runnable and test_the_rp2350_runs_on_its_hazard3_half_and_says_its_m33_half_does_not. The messages say only that core_built is False or that a core is still in the backlog. After python tools/build_core.py all of them pass. Both were run in a clone of master at 18d10caa.

In a full pytest run it is harder to see: the same five fail once, and the next run passes, because the first one leaves the cores built in build/. So it reads as a flaky test, or as the change under test breaking something.

The change: these five ask for the cores to be built first, or skip and name tools/build_core.py, as tests/i8086/conftest.py does for its core.

Done when: in a clone with no build/ directory, pytest tests/webui/test_board_catalogue.py either passes or skips those five by name with the command to run, and with the cores built all five still run.

**Note 2026-12-24:** Fixed: the five build any absent core, or skip naming tools/build_core.py. The session-lock listing test takes the same fixture: it starts the server, which loads a core, and failed where cmake was absent.
