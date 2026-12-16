---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk
digest: 32d148ab3ce7a9555acd5633d86a9899505632451b9c9a28ecf67440cdb42250
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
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

Default's own whole-source erasure: a route past the move for erasing one of default's sources.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk
```

## Break

In `voc-datalake/lambda/jobs/retention/handler.py`, `REVERSE_REACH_FIELDS: Final = frozenset({'author', 'source_id', 'csv_row_id'})` became `REVERSE_REACH_FIELDS: Final = frozenset({'author', 'source_id', 'csv_row_id', 'source'})  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/handler.py b/voc-datalake/lambda/jobs/retention/handler.py
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -461,7 +461,7 @@
 #: The fields whose job naming the marked default runs as the deployment's scope (``_as_the_deployment``). Not a
 #: whole source (``SOURCE_FIELD``), though it stays the deployment's too: default's own whole-source job (7.475.00)
 #: keeps its own walk, default's lock alone and its own folders alone; nor an erasure by email.
-REVERSE_REACH_FIELDS: Final = frozenset({'author', 'source_id', 'csv_row_id'})
+REVERSE_REACH_FIELDS: Final = frozenset({'author', 'source_id', 'csv_row_id', 'source'})  # voc-eval3 break
 
 
 def _as_the_deployment(run: dict[str, Any], scope: WorkspaceScope, workspaces: Any) -> bool:
```

## Red

```
_______ test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk ________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:120: in test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk
    assert (f'SOURCE#{SOURCE}', 'FEEDBACK#deployments') in _items(aws)
E   AssertionError: assert ('SOURCE#web_trustpilot_example_air', 'FEEDBACK#deployments') in {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#tickets', 'FEEDBACK#other-source'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web_trustpilot_example_air', 'FEEDBACK#theirs')}
E    +  where {('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE#tickets', 'FEEDBACK#other-source'), ('WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9#SOURCE#web_trustpilot_example_air', 'FEEDBACK#theirs')} = _items({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk
============================== 1 failed in 0.51s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_past_the_mark_defaults_whole_source_job_keeps_its_own_walk
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.45s ===============================
```

```
============================== 1 passed in 0.46s ===============================
```

## Reasons

7.469.00's reverse reach runs a job naming the marked default as the deployment's scope for author, ``source_id`` and ``csv_row_id`` alone (``REVERSE_REACH_FIELDS``): a whole source keeps default's own walk, so the deployment's original of the source stays and the audit names no ``as_deployment_of`` (the flip would break both). Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (2 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.475.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's 09:11 split of train 65's records.
