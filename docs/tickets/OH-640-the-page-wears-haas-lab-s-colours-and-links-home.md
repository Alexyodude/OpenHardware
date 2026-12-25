---
id: OH-640
title: The page wears haas-lab's colours and mark, and links back to haas-lab.com
status: in-progress
priority: P2
owner: chat/oh-640
created: '2026-12-25'
touches:
- webui/static/emulator.css
- webui/static/emulator.html
- webui/static/inpage/inpage.css
- tools/build_site.py
- tests/webui/test_site_build.py
- LICENSE
- tests/webui/test_editor.py
---

The owner, 2026-12-25: "openhardware to stylishly integrate with haas-lab". The
simulator lives at sim.haas-lab.com and nothing on it says so: its colours are its
own and there is no way back to haas-lab.com.

1. The page takes haas-lab's palette: cream paper and green in light, near-black
   and lime in dark, orange kept for the wordmark's full stop and for what needs
   attention. Only the values of the existing tokens change, so what reads them
   (the board view, the pin table, the panels) follows. Text contrast stays at
   4.5:1 or more in both themes.
2. The bar opens with the haas-lab mark and wordmark, a link to
   https://haas-lab.com/. The page's own title stays OpenHardware. The browser tab
   carries the mark.
3. The published site's 404 page is drawn in the same colours with the same link.
4. LICENSE says the haas-lab name, wordmark and mark are not part of the MIT grant.

No font, script or image is requested from another host: the mark is inline, and
the site's content security policy does not change.

**Note 2026-12-25:** Taken by the chat session that filed it, in the worktree
`sim-redesign`, so please do not hand it out.
