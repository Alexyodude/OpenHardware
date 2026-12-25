---
id: OH-545
title: docs/esp-idf-reference.md leaves out the ESP32-H2 headers, so its reset check
  skips for anyone following it
status: done
priority: P3
owner: worker/batch-oh-537
created: '2026-12-25'
touches:
- docs/esp-idf-reference.md
- tests/rules/test_import_svd.py
---

The sparse checkout in docs/esp-idf-reference.md names components/soc/esp32c3, esp32c5 and esp32c6 and not components/soc/esp32h2. tools/import_svd.py and its tests hold each generated ESP32-H2 reset value to ESP-IDF's own headers, and look for components/soc/esp32h2/register/soc. A checkout made by that page does not have it, so the check skips, and 'import_svd.py --write' refuses to write.

Found in OH-535. Add the path to the command, a table row for the register headers HEADERS in tools/import_svd.py lists, and correct the words 'five paths'. Done when a checkout made by the page's own commands lets tests/rules/test_import_svd.py run its header tests with ESP_IDF_ROOT set to it.

**Note 2026-12-25:** Landing came back once: after the rebase onto a newer master the built libraries were older than core/avr/cpu.cc, so tests/rules/test_build_core.py failed (OH-264). Rebuilt with tools/build_core.py and landed; 14828581 is the change.
