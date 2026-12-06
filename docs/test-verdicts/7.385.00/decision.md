---
item: 7.385.00
change: kind feature -> no-behaviour
proposed_by: voc-lead/1
reviewer: voc-eval/243
sha: 98abe1c11
tree: 4e627c849a6d1de034618ed492ec5762aad55473
---

## Reasons

The dev mock (voc-datalake/frontend/mock-radar-brands.js) and its node-runner test only: a source's scope is kept by its plugin and id. No product code, route, grant or stored shape changes; the deployed app never loads the dev mock.

Agreed. The change is the frontend's dev mock only (mock-radar-brands.js, mock-server.js's two save routes) and its node-runner test: a saved source's scope is kept by its plugin and id instead of by the stored object. The deployed app never loads the dev mock, and no product code, route, grant, key or stored shape changes.
