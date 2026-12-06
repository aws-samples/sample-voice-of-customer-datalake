---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
digest: b1fc7d6498db7c9dd75904af8c1da91ddd6a6d69bc5e1bf66f1325da4aaaf39a
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-c/author
sha: 884cb36817ca2b9c88c1f4166c42ad2fdb9ecfd0
tree: c84fd4a8e0ce9c159a9bdcd1b715ac2c80ef8355
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M2's copy of a person's own objectives and of the participants (#5 and #6 of the M2 split), with the listing-row hook the stores' indexes need.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]'
```

## Break

The objectives copy no longer refuses a `USERCTX#` partition with no sub: `objectives_item`'s refusal condition made `… and False` in `scripts/workspaces/migrate_copy.py`, so the row would be copied with a listing that has no sort key. In my scratch tree at train 8's frozen sha (884cb3681, voc-mp-work's HEAD); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
index 83ff28128..31c9e0fc7 100644
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -535,7 +535,7 @@ def participants_item(item: dict[str, Any]) -> dict[str, Any]:
 def objectives_item(item: dict[str, Any]) -> dict[str, Any]:
     """A person's objectives as they are, but a ``USERCTX#`` with no sub (no listing key) refuses
     (``unlisted_partition``)."""
-    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#'):
+    if not str(item[copier.MIGRATED_FROM]['pk']).removeprefix('USERCTX#') and False:
         raise copier.ItemRefused('user_contexts', UNLISTED_PARTITION)
     return item
 
```

## Red

The test file run on this break (both parameters red); this test's section, red at its own assertion:

```
_ test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False] _
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:139: in test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written
    assert (report['status'], report.get('reason'), report.get('family')) == ('refused', 'unlisted_partition',
E   AssertionError: assert ('ready', None, None) == ('refused', '...ser_contexts')
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff

FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_persons_objectives_with_no_sub_refuse_the_step_and_nothing_is_written[False]
========================= 2 failed, 7 passed in 1.79s ==========================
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

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.63s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]

============================== 1 passed in 0.94s ===============================
```

## Reasons

The gap I named in train 4 (7.346.00: objectives' no-sub refusal untested), filled by voc-mp-c's 7.365.01. A `USERCTX#` / `config` row names no person, so its listing would have no sort key. The copy's dry run (`apply` False) must refuse the step as `unlisted_partition` of `user_contexts` and write nothing outside the migration's own records. It runs through the real migrate_copy script over moto's tables, and its expected status, reason, family and rows are the test's own. Red at its first assertion on this break: the step is not refused. The `[True]` case is not the one registered: on this break it crashes in the product before its assertion (DynamoDB's empty key on the apply's write, my 18:22 pre-judge), so `register --replace` put `[False]` in its place.
