---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_deleted_meanwhile_is_skipped
digest: 0f1c417b2f3f5683e3160ff24931d9ba98e9668c4081a7e74111caa751a735da
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_deleted_meanwhile_is_skipped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a saved row deleted meanwhile hands the page back for another step instead of being skipped

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -104,8 +104,8 @@
         for share in (str(row.get('sk', '')) for row in rows):
             if is_share_id(share):   # the registry's own other rows (a backfill's marker) name no link
                 row = self._saved({'pk': f'WS#{default}', 'sk': f'{SAVED_LINK_SK_PREFIX}{share}'})
-                if row is not None:
-                    self._erase(row)
+                if row is not None and self._erase(row) is False:
+                    return {'ws': default, 'after': here.get('after')}  # voc-eval break
         return {'ws': default, 'after': after} if after else None
 
     def _saved(self, key: Mapping[str, str]) -> dict[str, Any] | None:
@@ -125,7 +125,7 @@
         current: Mapping[str, Any] | None = row
         for _try in range(MAX_TRIES):
             if not current:
-                return   # deleted meanwhile (step 7, or the rollback)
+                return False  # voc-eval break
             link = current.get(SAVED_LINK_ATTRIBUTE)
             if not isinstance(link, Mapping):
                 return
```

## Red

```
___________________ test_a_row_deleted_meanwhile_is_skipped ____________________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:182: in test_a_row_deleted_meanwhile_is_skipped
    assert saved_links.SavedLinkEraser(_run(), tables, JANE).step(None) is None
E   AssertionError: assert {'ws': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'after': None} is None
E    +  where {'ws': 'ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'after': None} = step(None)
E    +    where step = <jobs.retention.saved_links.SavedLinkEraser object at 0xe285f42b2120>.step
E    +      where <jobs.retention.saved_links.SavedLinkEraser object at 0xe285f42b2120> = <class 'jobs.retention.saved_links.SavedLinkEraser'>({'mode': 'erase', 'run_id': '2860975ac477', 'started_at': '2026-12-10T12:00:00.049068+00:00', 'generation': 0, ...}, {'workspace_members': <MagicMock id='249064954991280'>, 'aggregates': <MagicMock id='249064954993296'>, 'projects': <MagicMock id='249064954993632'>}, 'jane@example.com')
E    +        where <class 'jobs.retention.saved_links.SavedLinkEraser'> = saved_links.SavedLinkEraser
E    +        and   {'mode': 'erase', 'run_id': '2860975ac477', 'started_at': '2026-12-10T12:00:00.049068+00:00', 'generation': 0, ...} = _run()
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_deleted_meanwhile_is_skipped
============================== 1 failed in 0.15s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_row_deleted_meanwhile_is_skipped
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

```
============================== 1 passed in 0.11s ===============================
```

## Reasons

- **Tests the item.** A row deleted meanwhile is skipped.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a saved row deleted meanwhile hands the page back for another step instead of being skipped), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
