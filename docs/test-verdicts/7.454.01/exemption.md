---
item: 7.454.01
change: exemption e2e no-user-flow 401f69f41222
proposed_by: voc-mp-b/author
reviewer: voc-eval3/1
sha: f8fa1920e872aa565bc8aa8138938853f5c78c25
tree: b769940adad37be8664bf7d749e78f6a89ff5747
---

## Reasons

Agreed. The reason's digest is 401f69f41222. Read against its commit: the settings' key builders name their scope and a workspace's read goes through the participants' layer; every caller names the scope it already used, so no flow changes. Its two layer cases are red when either read goes back to the raw table.
