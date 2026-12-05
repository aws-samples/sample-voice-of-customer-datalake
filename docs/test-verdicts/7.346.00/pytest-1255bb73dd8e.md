---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index]
digest: 0c690331685e1382f7b2fd42295110226a381e9e10472c984c235ab51331aaa6
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 4346cfeeda48c35478e65ac259bfc09d0c5d05ab
tree: 4034be6836e93bdde0a79e1838789f149f58a2bf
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

The three test files run on this break; this test's section, red at its own assertion:

```
_ test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index] _
voc-datalake/lambda/shared/test/test_migrate_copy_participants.py:112: in test_a_row_the_index_cannot_take_refuses_the_step
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', reason, 'participants')
E   AssertionError: assert ('ready', None, None) == ('refused', '...participants')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_participants.py::test_a_row_the_index_cannot_take_refuses_the_step[True-another-listing-index]
========================= 2 failed, 25 passed in 3.20s =========================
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

============================== 1 passed in 0.52s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_participants.py .      [100%]

============================== 1 passed in 0.55s ===============================
```

## Reasons

A row naming another listing index refuses the step, `--apply` writing nothing. Red when any index is taken.
