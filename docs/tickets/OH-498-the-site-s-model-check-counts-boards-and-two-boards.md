---
id: OH-498
title: The site's model check counts boards, and two boards share one model
status: done
priority: P1
owner: sim-haas-lab
created: '2026-12-25'
touches:
- tests/webui/test_site_browser.py
---

Pages run 51598999857 on b0dfb4f failed in 'Check the built site': test_the_site_carries_every_model_it_may wanted as many boards in the index as there are model files, 15 against 14. The build was right. XIAO-ESP32-S3-SMD and -SMD_PAD draw one file since OH-425, whose own tests did not include a built site with models. The check now compares the set of files the boards name with the set that may ship. Tried on the built models' index: 15 boards, 14 files, equal; with the Uno's row removed, unequal. It would not notice SMD_PAD's row missing alone while SMD's is there: the index leaves a row out by its file, so the two go together.
