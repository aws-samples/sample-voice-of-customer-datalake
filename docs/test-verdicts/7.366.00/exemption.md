---
item: 7.366.00
change: exemption e2e no-user-flow 0bebae9e4d97
proposed_by: voc-mp-k/author
reviewer: voc-eval2/1
sha: f926448db
tree: 72706d64348afb92514d4d21b027380eda0b4823
---

## Reasons

Agreed. The reason's digest is 0bebae9e4d97. 7.360.00 is two operator steps of `scripts/workspaces/migrate_copy.py`
(`watermarks`, `plugins`), run from a checkout against a deployment: no route, no page, no user flow.
- Its one change in the Lambdas' shared code, `shared/workspace_plugin_settings.py` `enable_migration_plugin`, is called
  by the script alone. No handler imports it.
- No browser test can reach either step.
- Below the browser, its 17 registered pytest tests run the steps through the script's own wiring (`store_for`, the
  `STEP_RUNS` entries) against moto. Each is red at its own assertion on its rule's break:
  - **the watermarks' key, listing, order and refusal;** another workspace's row (four walls, broken together);
    the rerun; the dry run;
  - **the plugins' credentials, config list, empty values, longest-id namespaces and ceiling;** the deployment-only
    plugins; the overwrite refusal; the counts; the enable's `migrating` check.

Judged on voc-mp-k's staged tree 4d232362 (on 4cc8b5412), then fc4f716c with its three later edits (no behaviour change; the 7 watermark tests re-recorded there), not yet a commit: the sha above is the tree's base. These
records are restamped at the commit that carries it.

Again on voc-lead's train 9 as 7.366.00, frozen at f926448db (tree 72706d64): re-reviewed there; the 17 hold.
