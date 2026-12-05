---
item: 7.309.00
change: exemption e2e live-only 6202fe13bd2a
layer: e2e
approved: 2026-12-04T15:05:00Z
proposed_by: voc-eval/228
reviewer: voc-eval2/1
sha: 1af767042
tree: e2eee5b76591d860f3320340f8b4aec681da5d77
---

## Reasons

The owner, 2026-12-04 15:05 UTC (speed mode): "get this running faster, maybe we can pause some of the loops that make us go so long, and just run them once we finish all". The live checks are paused under it. This item's e2e layer is live-only: the web app's first run on a deployment born on workspaces, reached only with the projects' switch on, and no deployed stack is born on workspaces (b- is not), so no pre-landing live check could run it. Its states are pinned against the real gate by WorkspaceGate.firstRun.test.tsx (each registered case accepted, red at its own check on its rule's break). The live check runs with the paused loops: the first deploy of a stack created with -c workspacesNative=true; a mock e2e (the dev mock answering workspaces_required) is voc-mp-e's follow-up and would close the layer sooner.
