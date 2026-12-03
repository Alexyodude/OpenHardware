---
id: OH-347
title: nogui-probe packages git archive master, so the NOGUI build drops our patches
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- .github/workflows/nogui-probe.yml
---

nogui-probe.yml applies patches/ to the PICSimLab working tree with tools/apply_patches.sh, then builds with build_package_NOGUI.sh, which runs git archive master: an archive of the committed tree, without the working-tree changes the patches made. So the probe's 'patched' binary is upstream's. x86-board-probe.yml (OH-9) builds from the working tree and is unaffected. Fix: build from the working tree, or commit the applied patches on a local branch the script archives, and assert in the probe that ARCH_X86 / board x86 is present. The fix is in .github/workflows/nogui-probe.yml, unclaimed when this was filed.
