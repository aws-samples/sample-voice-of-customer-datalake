---
item: 7.536.00
change: exemption e2e no-user-flow f2aa89d65c46
proposed_by: voc-mp-g/author
reviewer: voc-eval3/1
sha: b00a9ee685589fdf05ad165fd31be13e3a74c596
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
---

## Reasons

Agreed. The reason's digest is f2aa89d65c46. Read against b00a9ee68: the commit's code is the board routes' server-side default deny for a public board page (lambda/shared/feature_boards_access.py and the route modules' opt-in); its only frontend change is src/api/featureRequestsApi.test.ts. The dev mock the e2e suite runs on never loads those modules, and its own page scope (frontend/mock-boards.js publicPlace) already refuses every write from a public page and answers GET only, with no opt-in, so no browser flow can tell the rule apart. It is held at the unit layer: its three registered tests are accepted (voc-eval/248), each red on a break of its own.
