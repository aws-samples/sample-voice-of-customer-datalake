---
item: 7.493.00
test: voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_malformed_workspace_is_refused_and_changes_nothing[malformed]
digest: 0dddcfc7b60ed9cc0fff4b0787464243b3c826272918fa2fd370f3b87994497c
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h, the feedback boards' workspace form, B2b-2 (voc-mp-g's design, voc-lead.md 21:15; on B2b-1, 7.492.00): a workspace's requests are enriched in that workspace.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_malformed_workspace_is_refused_and_changes_nothing[malformed]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 33's frozen tip (the `tree` above) with its staged landing fix (tree 1dfa6384) overlaid, on Python 3.15.2. The author's tree was not edited. Recorded at 418943abe.

## Break

the refusal of message_scope is dropped: a malformed workspace_id runs deployment-wide (status done, the deployment's row enriched)

```diff
diff --git a/voc-datalake/lambda/shared/feature_requests_enrich.py b/voc-datalake/lambda/shared/feature_requests_enrich.py
--- a/voc-datalake/lambda/shared/feature_requests_enrich.py
+++ b/voc-datalake/lambda/shared/feature_requests_enrich.py
@@ -386,7 +386,7 @@
     """One enrichment job: each listed request in turn, the rest handed on when time runs low. In the place its
     message names (shared/ws_repo.py ``message_scope``: a workspace's, or the deployment's when it names none; a
     malformed ``workspace_id`` is refused, never run deployment-wide; its Bedrock calls are counted to that place)."""
-    refused, workspace = message_scope(event)
+    refused, workspace = False, message_scope(event)[1]  # voc-eval break
     if refused:
         logger.warning('Enrichment job naming no valid workspace refused')
         return {'status': 'refused'}
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py F [100%]
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py:91: in test_a_job_naming_a_malformed_workspace_is_refused_and_changes_nothing
E   AssertionError: assert 'done' == 'refused'
E     
E     - refused
E     + done
FAILED voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py::test_a_job_naming_a_malformed_workspace_is_refused_and_changes_nothing[malformed]
========================= 1 failed, 1 warning in 0.88s =========================
```

## Green

After `feature_requests_enrich.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_feature_request_enrichment_workspace.py . [100%]
========================= 1 passed, 1 warning in 0.79s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A job naming a malformed workspace is refused and changes nothing.
- **Real path.** The real feature-request enrichment job and routes (lambda/shared/feature_requests_enrich.py, feature_requests_store.py, feature_requests_insights_routes.py) against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the refusal of message_scope is dropped: a malformed workspace_id runs deployment-wide (status done, the deployment's row enriched)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 33 as 7.493.00 (at 418943abe, tree f3ee30ba), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.493.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.493.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
