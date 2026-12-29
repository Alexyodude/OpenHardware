---
id: OH-701
title: A board's step still in flight draws over whatever took the page meanwhile
status: open
priority: P3
created: '2026-12-30'
---

`stepLoadedBoard` in webui/static/emulator.js draws its answer without asking whose page it is by then. Two ways to see it, both reproduced in Chromium on 2026-12-30 in the review of OH-455, with the step's answer held back:

- Press Step on a loaded board, then the 8086 sample's Load. The answer redraws the board over the 8086, which takes the panes back from the machine that was just loaded.
- Press Step, then pick another board. The report line that says whose program is loaded (OH-620) becomes "...: stepped. pc ...", while Run and Step are off.

OH-455's `resetLoadedBoard` has both guards: it drops an answer that comes after a load or after the 8086 took the panes, and it leaves the report line when Run is off. A step also has to say why the board stopped, so where another board was picked its stop reason should still be shown.

A person has to be quicker than one instruction's answer, hence P3. webui/static/emulator.js is claimed by OH-697 and then OH-455 at the time of filing, so this ticket does not claim it yet. OH-700 changes the same function.

Done when page tests hold a step's answer back, load the 8086 sample or pick another board, release the answer, and find the 8086 still in the panes and the report line still naming the loaded board; both fail on the source above.
