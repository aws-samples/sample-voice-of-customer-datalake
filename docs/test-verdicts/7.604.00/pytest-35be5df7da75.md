---
item: 7.604.00
test: voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_workspaces_job_when_the_deployments_has_none
digest: dfdff8b49912479d0755c88c5daf2186c4e0adf94d2d7ff870bce05900da09ba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 4876bdbff
tree: baa4f181afd385e9101c7b935c30beb9b0f2d54b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's (d) (12-15 18:05 "yes to (d)"; 18:21 "(2) yes: refuse messages queued before the erasure; after it, refuse only for a person's or item's erasure request, not a whole-source erase or reten…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_workspaces_job_when_the_deployments_has_none
```



## Break

An old tombstone reads only the deployment's job partition, never its workspace's.

```diff
diff --git a/voc-datalake/lambda/shared/erased_items.py b/voc-datalake/lambda/shared/erased_items.py
--- a/voc-datalake/lambda/shared/erased_items.py
+++ b/voc-datalake/lambda/shared/erased_items.py
@@ -108,7 +108,7 @@
         return KIND_RETENTION if tombstone.get('mode') == MODE_RETENTION else None
     ws = tombstone.get('workspace_id')
     # a workspace's job partition (ws_repo ``erasure_job_pk``'s key; a scope is built only in the layer)
-    partitions = [ERASURE_JOB_PK, *([f'WS#{ws}#{ERASURE_JOB_PK}'] if isinstance(ws, str) and ws else [])]
+    partitions = [ERASURE_JOB_PK]  # voc-eval break
     for partition in partitions:
         job = read({'pk': partition, 'sk': job_id}, JOB_ATTRIBUTES)
         if job is not None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py F                   [100%]
voc-datalake/lambda/shared/test/test_erased_items.py:73: in test_an_old_workspace_tombstone_reads_its_workspaces_job_when_the_deployments_has_none
E   AssertionError: assert Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') is None
E    +  where Refusal(kind=None, deleted_at='2026-12-15T12:00:00+00:00') = refusal(<shared.test.test_erased_items.Rows object at 0xe89f95bb1fd0>, 'web', 'f1', 'ws_01M98602E47SBH5HYT2TQGZP8M', datetime.datetime(2026, 12, 15, 12, 5, tzinfo=datetime.timezone.utc))
FAILED voc-datalake/lambda/shared/test/test_erased_items.py::test_an_old_workspace_tombstone_reads_its_workspaces_job_when_the_deployments_has_none
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `erased_items.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erased_items.py .                   [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

## Reasons

- **Tests the item.** An old workspace tombstone reads its workspaces job when the deployments has none.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (an old tombstone reads only the deployment's job partition, never its workspace's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's train 65 (7.604.00 at 4876bdbff, voc-mp-d's 7.627.00 renumbered). The break is one of the product breaks this test was pre-judged on at 3b1e6fb28 or 27f27ac7a (GO), placed in today's file.
