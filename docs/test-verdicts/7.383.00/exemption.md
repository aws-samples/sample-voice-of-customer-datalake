---
item: 7.383.00
change: exemption e2e no-user-flow bb8cb49e4e02
proposed_by: voc-mp-k/author
reviewer: voc-eval3/1
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
---

## Reasons

Agreed. The reason's digest is bb8cb49e4e02. It changes the plugins and design-tools steps of `scripts/workspaces/migrate_copy.py`, an operator's script. `api/settings_handler.py` and `shared/workspace_credentials.py` only take a shared name for the same 'design-tool' label, so the settings route's check and message are unchanged. No screen or route a person uses changes. Its 19 unit cases are its whole behaviour, each red on its own break (voc-eval3 08:15).
