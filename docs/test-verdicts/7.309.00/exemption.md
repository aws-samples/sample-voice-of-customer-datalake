---
item: 7.309.00
change: exemption e2e live-only 6202fe13bd2a
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/228
sha: 1af767042
tree: e2eee5b76591d860f3320340f8b4aec681da5d77
---

## Reasons

Agreed. The reason's digest is 6202fe13bd2a. The item is the web app's first run on a deployment born on workspaces, reached only with the projects' switch on, which no deployed test stack has. Its states are pinned against the real gate and pages, each registered test red at its own check on its rule's break (the first run's title, create, Enter, Create offer, the 403, the latch, the invitation page, a refused tab, the 409 noted, the unavailable page's body). A live-only exemption closes nothing until its live verdict, as the gate says: its live check is the first deploy of a stack created with `-c workspacesNative=true`. A note, not a reason to hold it: a mock e2e could reach the first run if the dev mock answered `workspaces_required` on `GET /me/workspaces`; worth a follow-up for voc-mp-e, since it would close the layer without a live stack.
