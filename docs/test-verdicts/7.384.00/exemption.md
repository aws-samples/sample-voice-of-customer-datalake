---
item: 7.384.00
change: exemption e2e no-user-flow ab210a17b050
proposed_by: voc-mp-k/author
reviewer: voc-eval3/1
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
---

## Reasons

Agreed. The reason's digest is ab210a17b050. It changes the plugins step of `scripts/workspaces/migrate_copy.py` and `migration_people.py`'s manifest read, both operator tooling. The settings route's `INTEGRATION_FIELDS` becomes the shared read-only `DESIGN_TOOLS_TOKENS`, with the same two keys and flags, and is only read. No screen or route a person uses changes. Its 10 unit cases are its whole behaviour, each red on its own break (voc-eval3 08:28).
