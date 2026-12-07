---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
digest: ce0237c5c24ba553ce6330ae11dad942c911918690df350c539c8d0d53011c4f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: a2c912d05
tree: 2886c3530112abc8f493d8595f39cf73cf6d4630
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
```

## Break

A finished copy's rerun answers `copied` but writes on the way: default's earliest date is lowered again, a row outside the migration's own.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -1838,6 +1838,7 @@
                            objects=ROW_OBJECT_STEPS.get(step, frozenset()))
     families, cursor, pages = state.families, state.cursor, state.pages
     if state.done:
+        store.lower_earliest_date(ws, '2000-01-01')
         return report(m1.READY, outcome=COPIED, workspace_id=ws, families=_shown(families), pages=pages)
     lock = LockState()
     inline: list[str] = []  # the feedback step's objects copied now (``_object_ready``): this run's, stops included
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py:109: in test_a_rerun_of_a_finished_copy_writes_nothing
E   AssertionError: assert {('USERCTX#su...rsion']}, ...} == {('USERCTX#su...rsion']}, ...}
E     
E     Omitting 9 identical items, use -vv to show
E     Left contains 1 more item:
E     {('WS#ws_01M986020ZAGMA14AW0QYF34N7#METRIC#meta', 'earliest_date'): {'date': '2000-01-01',
E                                                                          'pk': 'WS#ws_01M986020ZAGMA14AW0QYF34N7#METRIC#meta',
E                                                                          'sk': 'earliest_date',
E                                                                          'updated_at': '2026-12-07T12:00:00.602113+00:00'}}
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A rerun of a finished copy answers `copied` and writes nothing. Red when the finished copy is walked again.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3): a later carry moved this test's digest, and the earlier wall (a finished copy walked again) now ends in a refusal before the test's assertion, so the same rule (a finished copy's rerun writes nothing) is broken keeping its answer. The Red and Green are this run's; the Item, Command and Reasons are the earlier verdict's.
