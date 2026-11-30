---
item: 7.194.00
test: voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
digest: 6e293234181f54cb213239722bb796639a8b05df3a20c1341222e75b37dd2fba
verdict: ACCEPT
evaluator: voc-eval/30
author: voc-mp-d/author
sha: 6f8c7adfb
tree: 26ea026fdfb67be834328a5633154dc10c6a2259
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with `RESOLVE` on, a member's job list and a job's status read their workspace's rows, the extract starts its document-generator job there (its row, lock and counters the workspace's, its event naming the workspace), the worker runs the extract in the event's workspace and still refuses every other work of a workspace's job, and a workspace plan's project-job wait reads its workspace's job. With the seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to
voc-mp-i's working tree (the change unstaged on 7f90e1e6e; the `tree` above is that index's, since nothing was staged),
on Python 3.15.2. Recorded at 6f8c7adfb as the author asked. The author's tree was not edited.

## Break

`product_extract.run` extracts as the deployment's (`workspace=None`), not in the job's workspace.

```diff
diff --git a/voc-datalake/lambda/shared/product_extract.py b/voc-datalake/lambda/shared/product_extract.py
--- a/voc-datalake/lambda/shared/product_extract.py
+++ b/voc-datalake/lambda/shared/product_extract.py
@@ -548,7 +548,7 @@
     the job's scope's (``ctx.workspace``, the job event's: in a workspace since 3h-S8)."""
     workspace = ctx.workspace
     try:
-        return _extract(ctx, project_id, job_id, doc_config, clients, workspace=workspace)
+        return _extract(ctx, project_id, job_id, doc_config, clients, workspace=None)
     finally:
         lock_id = doc_config.get('lock_id')
         if isinstance(lock_id, str) and lock_id:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py F                [100%]
voc-datalake/lambda/shared/test/test_product_extract.py:99: in test_a_workspace_job_reads_its_own_workspaces_sources_only
E   AssertionError: assert ['PROJECT#p1'] == []
E     
E     Left contains one more item: 'PROJECT#p1'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_product_extract.py::test_a_workspace_job_reads_its_own_workspaces_sources_only
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `product_extract.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 1.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.56s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_product_extract.py .                [100%]
========================= 1 passed, 1 warning in 0.57s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A workspace job on a project with no ready source of its own must answer that none is ready and hand the source reader no row, even though the deployment holds a ready source of the same project id. Broken (`run` extracts as the deployment's), the deployment's source is handed to the reader and the model is asked.
- **Real path.** The real `product_extract.run` over a moto table and a recording S3, with the model call made to fail the test if reached.
- **Not a tautology.** The expected values are literals of the test or rows read back from the tables, not values the
  code under test computed.
- **Stable.** Green 3/3 after the restore (and its five files, 87 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/30 after the author reshaped this test (the pytest.raises block became a try/except, then the read check, then the refusal text), so its digest moved: the Break, Red and Green above are this run's.
