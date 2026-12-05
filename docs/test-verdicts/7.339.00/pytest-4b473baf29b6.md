---
item: 7.339.00
test: voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]
digest: 3240a201a03ae1015f44ff39d70a15e7e9d3b975c692b90785ce3d17ba8d4f05
verdict: ACCEPT
evaluator: voc-eval/232
author: voc-mp-h
sha: dcf96b117
tree: 3986cfb25db4fa73eae6325aef677a866bc1f566
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims R3a: in a workspace, a scraper, an app connector or review page, or a CSV/JSON upload may name a Radar brand only from the workspace's own brand list (`check_radar_brand`); any other key, another workspace's, the deployment's or one listed nowhere, is one 400; deployment-wide nothing is read. Also: a workspace job's carried Radar cursor with a null `sk` fails the job.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 2's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at dcf96b117, train 2 with its landing fixes.

## Break

A carried cursor whose `sk` is null resumes its partition's start (the base's rule) instead of failing.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/radar_walk.py b/voc-datalake/lambda/jobs/retention/radar_walk.py
--- a/voc-datalake/lambda/jobs/retention/radar_walk.py
+++ b/voc-datalake/lambda/jobs/retention/radar_walk.py
@@ -71,9 +71,9 @@
     partition = cursor.get('pk')
     if not isinstance(partition, str) or not is_workspace_review_partition(scope, partition):
         raise ValueError("a Radar cursor outside the workspace's review partitions")
-    if set(cursor) == {'pk'}:
+    sort_key = cursor.get('sk')
+    if sort_key is None:
         return partition, None
-    sort_key = cursor.get('sk')
     if not isinstance(sort_key, str) or set(cursor) != {'pk', 'sk'}:
         raise ValueError('a malformed Radar cursor')
     return partition, {'pk': partition, 'sk': sort_key}
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py:276: in test_a_carried_cursor_outside_the_workspaces_review_partitions_fails
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py::test_a_carried_cursor_outside_the_workspaces_review_partitions_fails[cursor4]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `radar_walk.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_radar_workspace_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A carried cursor outside the workspaces review partitions fails.
- **Real path.** The real scrapers, integrations and manual import routes through the workspace layer (`shared/workspace_request.py`), each workspace's brand list in a moto voc-radar, and voc-retention's Radar walk; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, answers, keys and calls are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a carried cursor whose `sk` is null resumes its partition's start (the base's rule) instead of failing), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/232 on voc-lead's train 2 as 7.339.00 (at dcf96b117, tree 3986cfb2), the first record of this test: the Break, Red and Green above are this run's.
