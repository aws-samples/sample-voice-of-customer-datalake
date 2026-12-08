---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
digest: 77a20fd34287eeb3bf33c4f9d5071240d73d8ba0013a749fb7adfa102f65cde0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-c/author
sha: 296ec03c9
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
@@ -1985,6 +1985,7 @@
                            names, objects=ROW_OBJECT_STEPS.get(step, frozenset()), delta=bool(store.delta))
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
E     {('WS#ws_01M9ARCS51AEZ5T1RZYGF1EKP6#METRIC#meta', 'earliest_date'): {'date': '2000-01-01',
E                                                                          'pk': 'WS#ws_01M9ARCS51AEZ5T1RZYGF1EKP6#METRIC#meta',
E                                                                          'sk': 'earliest_date',
E                                                                          'updated_at': '2026-12-08T12:00:00.740466+00:00'}}
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py::test_a_rerun_of_a_finished_copy_writes_nothing
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.92s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_objectives.py .        [100%]
========================= 1 passed, 1 warning in 0.85s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

A rerun of a finished copy answers `copied` and writes nothing. Red when the finished copy is walked again.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 8's frozen 884cb3681 (7.365.01, voc-mp-c's no-sub test, edited this file and moved its digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved this test's digest and the lines its recorded break changed): the break remade on today's code, the same change, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3): a later carry moved this test's digest, and the earlier wall (a finished copy walked again) now ends in a refusal before the test's assertion, so the same rule (a finished copy's rerun writes nothing) is broken keeping its answer. The Red and Green are this run's; the Item, Command and Reasons are the earlier verdict's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry rewrote the lines the earlier verdict's break edited, so the Break is that same bug refitted to the code as it is now. The Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
