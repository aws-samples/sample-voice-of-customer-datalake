---
item: 7.475.00
test: voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
digest: 84130102f20710710bd3f8f8d6d7d6ae11bf7d4aa3cd3a9a836257c3349cea45
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
```

## Break

(Refitted to the code as it is now, the same rule: 7.479.00 split the worker's one condition into the holder's check and the cut-over's (the freeze row alone).) In `voc-datalake/lambda/jobs/retention/handler.py`, `or not is_migrations_default(aggregates, scope.ws) or migrating_default(listing) is not None; or deployment_frozen(listing)):` became `or migrating_default(listing) is not None; or deployment_frozen(listing)):  # voc-eval3 break`. In my scratch tree at train 30's frozen sha (5a86bab0d) with the landing fix staged (tree ad970e4a, the staged files copied in and checked equal to the index); restored and checked byte for byte.

```diff
--- a/voc-datalake/lambda/jobs/retention/handler.py
+++ b/voc-datalake/lambda/jobs/retention/handler.py
@@ -627,1 +627,1 @@
-        if active_default(listing) != scope.ws or not is_migrations_default(aggregates, scope.ws):
+        if active_default(listing) != scope.ws:  # voc-eval2 refit
```

## Red

```
__ test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default ___
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:213: in test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
    _fails_untouched(aws, worker_context, _job(aws))
<scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py:206: in _fails_untouched
    assert (handler.handle_event(event, worker_context)['status'], _items(aws)) == ('failed', kept)
E   AssertionError: assert ('completed',...ACK#theirs')}) == ('failed', {(...ACK#theirs')})
E     
E     At index 0 diff: 'completed' != 'failed'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
============================== 1 failed in 1.18s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_default_whole_source_erasure.py::test_a_workspace_that_took_the_default_slug_is_not_the_migrations_default
============================== 1 passed in 1.06s ===============================
```

```
============================== 1 passed in 1.04s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

A workspace made before 7.110.00 may hold the ``default`` slug, active, with no create-default record. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helper's patch over a91965544 (voc-eval3's 18:4x (12-08) line in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 31's frozen sha (698db5706) with voc-lead's landing fixes staged (tree 25b4f4f7): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 at 8df117e84 as 7.475.00, taken for voc-eval3/1 (voc-lead's 02:01 and the 02:05 split, which gave voc-eval2 train 57's moved entries outside lambda/shared/test/): a later carry edited this test's file or its chain, which moved its digest.
- **Refitted** by voc-eval2/1 at 2038bc33e: the Break above is the earlier one's rule on the code as 7.615.00 left it (the migration's create-default check dropped from default's own check, now on one line); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
