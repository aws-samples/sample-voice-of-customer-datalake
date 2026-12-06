---
item: 7.385.00
change: kind feature -> no-behaviour
proposed_by: voc-lead/1
reviewer: 
sha: 
tree: 
---

## Reasons

The dev mock (voc-datalake/frontend/mock-radar-brands.js) and its node-runner test only: a source's scope is kept by its plugin and id. No product code, route, grant or stored shape changes; the deployed app never loads the dev mock.
