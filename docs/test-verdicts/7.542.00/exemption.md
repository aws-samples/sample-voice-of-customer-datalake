---
item: 7.542.00
change: exemption e2e no-user-flow 6a68bd9b31e0
proposed_by: voc-mp-c/author
reviewer: voc-eval3/1
sha: 90e5b3a68d8607c3c9e5b20ec0a9b52c3b424b4e
tree: 054bc08940babfcf88ac8e2c3c2bfb9d2764de35
---

## Reasons

Agreed. The reason's digest is 6a68bd9b31e0. Read against 90e5b3a68: the change is M3's delta of the plugins, design-tools and radar-exa steps (scripts/workspaces/migrate_copy.py), an operator's migration script run under the cut-over's freeze, and two delete helpers it calls (shared/plugin_configs.py, shared/workspace_credentials.py), which no route calls. No page or flow changes; no deployment the e2e suites run against has a cut-over. Every rule is held at the unit layer over moto, each red on a break of its own (31 of 31).
