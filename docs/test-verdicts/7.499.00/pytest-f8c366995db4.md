---
item: 7.499.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
digest: 08df678443f0b9578b8c8d55ca5feaaa344a03aedc2283607c0c434d5eeba88b
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-i/author
sha: 740b2ee67
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The D5 bug rows, part 3 (the owner's decision of 2026-12-08, option C): an erasure by email de-identifies the ended engineering runs the person started or acted on, the person's id only.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 34's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 740b2ee67.

## Break

the child's META is cleared before its runs-list row: a stop between them leaves the list row for good (the rerun reads META's marker and never matches)

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_actors.py b/voc-datalake/lambda/jobs/retention/engineering_actors.py
--- a/voc-datalake/lambda/jobs/retention/engineering_actors.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_actors.py
@@ -205,8 +205,8 @@
         # the other way, a rerun would read the META's marker and never match the list row again.
         list_row = {'pk': runlist_partition(walked, part['month']), 'sk': listed,
                     PARENT: {'by': _value_at(meta, _PARENT_BY)}}
-        _clear(run, view, list_row, (_PARENT_BY,), people, started)
-        _clear(run, view, meta, META_PATHS, people, started)
+        _clear(run, view, meta, META_PATHS, people, started)  # voc-eval break
+        _clear(run, view, list_row, (_PARENT_BY,), people, started)  # voc-eval break
         return {**part, 'stage': 1, 'at': None}
     rows, following = query_page(view, partition, part['at'], ConsistentRead=True, Limit=PAGE,
                                  **merged(sort_key(SK_BEGINS, {':sk': ROW_PREFIXES[stage - 1]}), _ROW_READ))
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py:91: in test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
E   AssertionError: assert ('erased:pers...7d5e1f0a3b9c') == ('erased:pers...rased:person')
E     
E     At index 1 diff: 'b6a3e0c2-4f1d-4b8e-9c2a-7d5e1f0a3b9c' != 'erased:person'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py::test_a_stop_between_the_child_s_two_updates_is_finished_by_the_rerun
========================= 1 failed, 1 warning in 0.79s =========================
```

## Green

After `engineering_actors.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py . [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py . [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_actors_child_order.py . [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stop between the child s two updates is finished by the rerun.
- **Real path.** The real retention worker's erasure by email (lambda/jobs/retention/person_walks.py, person_fields.py, engineering_actors.py) against moto through its own job rows; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the child's META is cleared before its runs-list row: a stop between them leaves the list row for good (the rerun reads META's marker and never matches)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 34 as 7.499.00 (at 740b2ee67, tree 1b6b4f4f), the first record of this test. The Break, Red and Green above are this run's.
