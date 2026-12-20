---
item: 7.401.00
test: voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
digest: c6575ca6e1619a89311be336bd3549fb804b9e6a92ef44ed75380ba6607cbb8e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: d127bfa7c
tree: b604a50a75e1d099a2d48661a789a48b64819aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Two follow-ups to 3h-S7, from train 7's review.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
```

## Break

Apply's allocation read in the deployment's scope. In my scratch tree at train 16's frozen sha (43aa2230c, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/prototype_versions.py b/voc-datalake/lambda/shared/prototype_versions.py
--- a/voc-datalake/lambda/shared/prototype_versions.py
+++ b/voc-datalake/lambda/shared/prototype_versions.py
@@ -158,7 +158,7 @@
     save; an applied draft: its base's steps, the draft's model HTML having none); ``[]`` none.
     """
     existing = get_versioned_document_by_allocation(store.table, project_id, PROTOTYPE_TYPE, allocation_id,
-                                                    workspace=store.workspace)
+                                                    workspace=None)
     if existing is not None:
         return existing
     base = series_base(dict(source))
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py F        [100%]
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:296: in test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py:151: in _applied_version_two
E   AssertionError: assert None == 2
E    +  where None = <built-in method get of dict object at 0xe6dcefad0600>('version')
E    +    where <built-in method get of dict object at 0xe6dcefad0600> = {}.get
E    +      where {} = <built-in method get of dict object at 0xe6dcf7035140>('Item', {})
E    +        where <built-in method get of dict object at 0xe6dcf7035140> = {'ResponseMetadata': {'RequestId': 'dwIIzvwixaB8HPTCs2pwZQXYRINZ6ZE6IiQeWAUsKqKWcgPXdhyS', 'HTTPStatusCode': 200, 'HTT...n, 20 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
FAILED voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py::test_an_apply_already_landed_in_another_scope_under_the_same_allocation_is_not_this_scopes
========================= 1 failed, 1 warning in 0.92s =========================
```

## Green

After `prototype_versions.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_prototype_drafts_workspace.py .        [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

## Reasons

3h-S7 follow-up (c): Apply's "already applied" read is its scope's. The deployment's project of A's project id holding a version under the same allocation (``apply:job_d``, as a deployment Apply of a draft of the same id would) is not A's: A's Apply still writes A's own version 2 (red with the allocation read in the deployment's scope, which would answer the deployment's version). Real path: the route or the job as deployed, over moto and the suite's fixtures; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures (another scope's rows and objects under the same ids), never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Plumbing behind its switch (off in every deployment): every isolation break of the slice was run against its registered tests, pre-judged on the author's commit and run again here (voc-eval3's lines in voc-lead.md).
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.401.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 20 (at 23b785e67) as 7.401.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.401.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.619.00 (at d127bfa7c, tree b604a50a): train 7.619.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
