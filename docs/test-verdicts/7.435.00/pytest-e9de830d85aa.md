---
item: 7.435.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
digest: 7bdb242f34684a11d21466e715505a13b4ae1cab902affed1250ce89b5eb097d
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 688a5a0a4dc7564504f96338befcc35e1d51dfd1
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
@@ -382,7 +382,7 @@ def erase_filter(field: str, value: str, source: str | None, store: str = STORE_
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

The recorded break replayed on this tree; the test red at its own assertion:

```
_________ test_radars_filter_takes_defaults_copied_reviews_with_a_copy _________
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:286: in test_radars_filter_takes_defaults_copied_reviews_with_a_copy
    assert retention.erase_filter('email', JANE, None, radar, None, COPY) == (
E   AssertionError: assert <boto3.dynamodb.conditions.And object at 0xf54e114899c0> == <boto3.dynamodb.conditions.And object at 0xf54e114748d0>
E    +  where <boto3.dynamodb.conditions.And object at 0xf54e114899c0> = <function erase_filter at 0xf54e124d6350>('email', 'jane@example.com', None, 'radar', None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where <function erase_filter at 0xf54e124d6350> = retention.erase_filter
E    +  and   <boto3.dynamodb.conditions.And object at 0xf54e114748d0> = <function erase_filter at 0xf54e124d6350>('email', 'jane@example.com', None, 'radar')
E    +    where <function erase_filter at 0xf54e124d6350> = retention.erase_filter
=========================== short test summary info ============================
FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
============================== 1 failed in 0.15s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.11s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py .  [100%]

============================== 1 passed in 0.12s ===============================
```

## Reasons

M2's radar-reviews step copies the deployment's Radar reviews into the migrating default: an erasure that stays the deployment's reaches them as it reaches the feedback items' copies; by email it walks every workspace already. Real path: voc-retention's erasure job (jobs/retention/handler.py and shared/retention.py's filter) over moto's tables; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 35's frozen sha (033a5de5f) with voc-lead's landing fix staged (tree 44e0391e): the entry moved with the train's edits to the files its test is in The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
