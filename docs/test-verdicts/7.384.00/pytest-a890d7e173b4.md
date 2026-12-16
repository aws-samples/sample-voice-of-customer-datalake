---
item: 7.384.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
digest: 6a45f0d3072c41025e3128b52b37f62e01413a504c26c711ec86ba843e9c5b2d
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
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

The shared secret's keys are split over the ceiling and the deployment-only plugins only, not every plugin of the checkout, so a plugin that left the ceiling has its keys read as a shorter id's.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1348,7 +1348,7 @@
     # checkout, then only the workspace plugins kept: ``s3_import_<key>`` is never read as an ``s3`` plugin's
     # ``import_<key>``, nor a plugin's that left the ceiling as a shorter id's.
     secret = store.shared_secret()
-    every = plugin_namespaces(secret, [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])
+    every = plugin_namespaces(secret, [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()[:0]])  # voc-eval break
     settings = {plugin: values for plugin, values in every.items() if plugin in on}
     # every name the secret holds a value under: a recorded plugin with one is never cleared (out of the ceiling or of
     # the checkout, its source turned off, not its credentials cleared); a shorter id's prefix stops too, never deletes
```

## Red

```
____________ test_a_plugin_that_left_the_ceiling_keeps_its_own_keys ____________
<scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py:45: in test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
    assert saved == {'acme': {'key': 'example-key'}}
E   AssertionError: assert {'acme': {'ke...-feed-token'}} == {'acme': {'ke...example-key'}}
E     
E     Differing items:
E     {'acme': {'key': 'example-key', 'feed_token': 'example-feed-token'}} != {'acme': {'key': 'example-key'}}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
============================== 1 failed in 0.56s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_copy_plugin_keys.py::test_a_plugin_that_left_the_ceiling_keeps_its_own_keys
============================== 1 passed in 0.83s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

```
============================== 1 passed in 0.49s ===============================
```

## Reasons

What it asserts: ``acme_feed`` is in the checkout, not the ceiling: its ``acme_feed_token`` is never ``acme``'s ``feed_token``. Through the step's own code with its stores stubbed at their edge (an operator script), its expected reports and writes the test's own literals. Red on this break, at its own assertion: In `scripts/workspaces/migrate_copy.py`, `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()])` made `every = plugin_namespaces(store.shared_secret(), [*ceiling, *DEPLOYMENT_ONLY_PLUGINS, *store.known_plugins()[:0]])`. (Full evaluation, kind feature: each registered case red on a break of its own; voc-eval3's pre-judge in voc-lead.md, run again here.)
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.384.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.384.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.384.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its earlier verdict's Break no longer places on the code as it is now (break text found 0 times); the same rule broken at its current place is red at the test's own assertion. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
