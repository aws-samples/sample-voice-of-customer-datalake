---
item: 7.381.00
change: kind feature -> plumbing
proposed_by: voc-mp-l/author
reviewer: voc-eval3/1
sha: 93eddc019eb3b5179905b27654f821126bf0c583
tree: 1bc27940d7beb3d6dd85c7f3e75e6fc4b8fba003
---

## Reasons

Plumbing behind the projects seam (shared/project_request_scope.py RESOLVE), off on every deployment until the flip: with it off every engineering route ignores X-Workspace-Id and reads and writes the deployment's rows byte for byte as before (pinned by test_with_the_seam_off_the_header_changes_nothing and test_the_deployments_settings_keys_are_byte_for_byte_as_before), and no frontend change. With it on (tests only until the flip) the hard cap and the setup guide are a workspace's own and every other engineering route answers 409 not_per_workspace_yet in a workspace; the registered unit tests pin the isolation. Nothing a person can do on a deployed stack reaches the new paths, so no e2e test would see a change.
