---
item: 7.435.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
digest: ae7b7bdffce6e61aef8c8b55f0905afa45c7dda5d4f0332171bfebdaed5e0f7c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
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

3h-M2, a blocker family's step: the Radar's reviews move into default (the Mac's 19:43; on voc-mp-c's 7.427.00, the radar step, which the lead carries first).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
```

## Break

In `voc-datalake/lambda/shared/retention.py`, `elif copy is not None and not reached and store == STORE_RADAR:` became `if copy is not None and store == STORE_RADAR:  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/lambda/shared/retention.py b/voc-datalake/lambda/shared/retention.py
index 3cd256ed3..2e7ee9c96 100644
--- a/voc-datalake/lambda/shared/retention.py
+++ b/voc-datalake/lambda/shared/retention.py
@@ -436,7 +436,7 @@
         items = _store_items(store, workspaces=reached)
         if copy is not None and not reached and store == STORE_FEEDBACK:
             items = items | (Attr('sk').begins_with(FEEDBACK_SK_PREFIX) & Attr('pk').begins_with(copy.prefix))
-        elif copy is not None and not reached and store == STORE_RADAR:
+        if copy is not None and store == STORE_RADAR:  # voc-eval3 break
             # M2's radar-reviews copy (scripts/workspaces/migration_radar_reviews.py): the migrating default's Radar
             # reviews are the deployment's, copied, so they go with the deployment's (its marker with each,
             # ``delete_radar_item``; its raw copy, the review's rewritten links).
```

## Red

```
_________ test_radars_filter_takes_defaults_copied_reviews_with_a_copy _________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:286: in test_radars_filter_takes_defaults_copied_reviews_with_a_copy
    assert retention.erase_filter('email', JANE, None, radar, None, COPY) == (
E   AssertionError: assert <boto3.dynamodb.conditions.And object at 0xe42bc6218cb0> == <boto3.dynamodb.conditions.And object at 0xe42bc61ede50>
E    +  where <boto3.dynamodb.conditions.And object at 0xe42bc6218cb0> = <function erase_filter at 0xe42bc72459b0>('email', 'jane@example.com', None, 'radar', None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where <function erase_filter at 0xe42bc72459b0> = retention.erase_filter
E    +  and   <boto3.dynamodb.conditions.And object at 0xe42bc61ede50> = <function erase_filter at 0xe42bc72459b0>('email', 'jane@example.com', None, 'radar')
E    +    where <function erase_filter at 0xe42bc72459b0> = retention.erase_filter
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
============================== 1 failed in 0.14s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.10s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

M2's radar-reviews step copies the deployment's Radar reviews into the migrating default: an erasure that stays the deployment's reaches them as it reaches the feedback items' copies; by email it walks every workspace already. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree baa4f181 at 4876bdbff (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's 09:11 split of train 65's records.
