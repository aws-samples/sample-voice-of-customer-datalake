---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
digest: 4ce0517b2b4e7e09db84f061afb5d3b4cf448a493596426e62f2ce8fe76a95e0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-k/author
sha: 296ec03c9
tree: 61b26226a97ab64bf130423aa71082431de16b50
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's plugins step, the last of the review notes of 7.366.00 and 7.367.00: the shared secret's keys are given to their plugins over every plugin the checkout has, so a plugin the deployment's ceili…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
```

## Break

In `scripts/workspaces/migrate_copy.py`, `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])` made `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()[:0]])`. In my scratch tree at train 13's frozen sha (93eddc019, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -741,7 +741,7 @@
     # Each key given to its plugin over the whole ceiling, the deployment-only plugins and every plugin of the
     # checkout, then only the workspace plugins kept: ``s3_import_<key>`` is never read as an ``s3`` plugin's
     # ``import_<key>``, nor a plugin's that left the ceiling as a shorter id's.
-    every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])
+    every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()[:0]])
     settings = {plugin: values for plugin, values in every.items() if plugin in on}
     refused = sorted(plugin for plugin, values in settings.items() if _refused_settings(plugin, values))
     if refused:  # before anything is written, the dry run too
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:45: in test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
E   AssertionError: assert {'acme': {'ke...-feed-token'}} == {'acme': {'ke...example-key'}}
E     
E     Differing items:
E     {'acme': {'key': 'example-key', 'feed_token': 'example-feed-token'}} != {'acme': {'key': 'example-key'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
========================= 1 failed, 1 warning in 0.54s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py .       [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

What it asserts: ``acme_feed`` is in the checkout, not the ceiling: its ``acme_feed_token`` is never ``acme``'s ``feed_token``. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])` made `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()[:0]])`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
