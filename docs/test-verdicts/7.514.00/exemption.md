---
item: 7.514.00
change: exemption e2e no-user-flow a360e154e403
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: 16f6402a9e84b40c4a311845fcc7de734bc03089
tree: dad8343324350f6ad87a1f957a6a2baf4dd2b221
---

## Reasons

Agreed. The reason's digest is a360e154e403. Read against its commit (e33dec15b): the board routes' answer to a call naming X-Board-Workspace (shared/feature_boards_access.py scope_in and _page_scope, workspace_routing's slug guard) and the engagement API's slug guard read. At this item's commit no page sent the header, so no browser flow reached it; 7.515.00, in the same train, adds the page and its Playwright test (boards-public-workspace.spec.ts, accepted here), which runs this code through the browser. Every rule is held at the unit layer over moto, each red on a break of its own.
