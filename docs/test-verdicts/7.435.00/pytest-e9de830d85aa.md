---
item: 7.435.00
test: voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
digest: e58d5b6adad248d1e4e58849e03d3abe365bff21faaf4455f96727e997878ea4
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-g/author
sha: 296ec03c9d7ac5845da076f26c9b5b21cc3de85a
tree: 61b26226a97ab64bf130423aa71082431de16b50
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

The test file run on this break; its section, red at its own assertion:

```
_________ test_radars_filter_takes_defaults_copied_reviews_with_a_copy _________
voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py:286: in test_radars_filter_takes_defaults_copied_reviews_with_a_copy
    assert retention.erase_filter('email', JANE, None, radar, None, COPY) == (
E   AssertionError: assert <boto3.dynamodb.conditions.And object at 0xeb54213ff980> == <boto3.dynamodb.conditions.And object at 0xeb54213fcdc0>
E    +  where <boto3.dynamodb.conditions.And object at 0xeb54213ff980> = <function erase_filter at 0xeb54276989e0>('email', 'jane@example.com', None, 'radar', None, WorkspaceScope(ws='ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D9'))
E    +    where <function erase_filter at 0xeb54276989e0> = retention.erase_filter
E    +  and   <boto3.dynamodb.conditions.And object at 0xeb54213fcdc0> = <function erase_filter at 0xeb54276989e0>('email', 'jane@example.com', None, 'radar')
E    +    where <function erase_filter at 0xeb54276989e0> = retention.erase_filter

FAILED voc-datalake/lambda/jobs/retention/test/test_migration_item_copies.py::test_radars_filter_takes_defaults_copied_reviews_with_a_copy
========================= 1 failed, 28 passed in 6.03s =========================
```

## Green

Three runs of the command above after restoring the file (`cmp` equal to the evaluated copy), one at a time.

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
