---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index]
digest: 3cc52486d4f43cd3dd82818e6bf45ac380a92b56eeaf041ba346760e47a2eee9
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 98abe1c1168fd71cfcd6df4c9f2e7b138fbace20
tree: 4e627c849a6d1de034618ed492ec5762aad55473
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index]'
```

## Break

Any listing index is taken: the participants rule's `unknown_listing_index` check made never true. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. The operator's migration code under voc-datalake/scripts/workspaces/.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 8ee0b0409..2a82eeb0f 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -524,7 +524,7 @@ def participants_item(item: dict[str, Any]) -> dict[str, Any]:
     the people's or the lists' listing index (``PARTICIPANT_LISTING_INDEXES``, under default's prefix) refuses
     (``unknown_listing_index``), and so does a row whose partition the index cannot name (``unlisted_partition``)."""
     index = item.get('gsi1pk')
-    if index is not None and str(index).split('#', 2)[-1] not in PARTICIPANT_LISTING_INDEXES:
+    if index is not None and str(index).split('#', 2)[-1] not in PARTICIPANT_LISTING_INDEXES and False:
         raise copier.ItemRefused('participants', UNKNOWN_LISTING_INDEX)
     _listed_or_refused('voc-participants', 'participants', item)
     return item
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
_ test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index] _
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py:112: in test_a_row_the_index_cannot_take_refuses_the_step
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'participants')
E   AssertionError: assert ('ready', None, None) == ('refused', '...participants')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
---------------------------- Captured stdout setup -----------------------------
{"level":"INFO","location":"create_default:191","message":"Default created for the migration","timestamp":"2026-12-06 12:00:00,499+0000","service":"test-shared","workspace_id":"ws_01M95KKAZFSH8EHSVB3R52WP1V"}
------------------------------ Captured log setup ------------------------------
INFO     test-shared:platform_workspaces.py:191 Default created for the migration
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index]
============================== 1 failed in 0.67s ===============================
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

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.66s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.58s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.57s ===============================
```

## Reasons

A row naming another listing index refuses the step, `--apply` writing nothing. Red when any index is taken.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
