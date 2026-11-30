---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
digest: 4917f55168c9c5ee4889771bd74398d56c6e25816fdbc523863a1cf83e6a68ec
verdict: ACCEPT
evaluator: voc-eval/102
author: voc-mp-d/author
sha: 747e4d4af
tree: cfad9b02cbae661eae4c82d54ae160e63d4ab803
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete writes its one `AUDIT#delete` row (`project#<id>`, `record_delete_once`) at the decision, right after the fence and before any sweep, so a delete that cannot write it deletes nothing and one that stops later keeps the first actor. A deployment admin's retry of a finished delete with no row writes only that row, labelled late (`deleted_at` the META's in UTC, `recorded_at` the retry's, the retrying admin the actor); with the row there it writes nothing and the route answers 404. An older `<iso>#<uuid>` row is found in a window around the META's `deleted_at`. No other route, nor the owner, reaches a finished delete.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 747e4d4af, the carry's base.

## Break

A resumed delete's row says nothing of who resumed it (no reason).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1643,7 +1643,7 @@
     resumed = PROJECT_DELETION_ATTRIBUTE in meta
     began = _finish_time(meta, PROJECT_DELETION_ATTRIBUTE) if resumed else None
     record_delete_once(projects_table, kind='project', record_id=project_id, target={'project_id': project_id},
-                       actor=actor, reason=RESUMED_DELETE_RECORD_REASON if resumed else None,
+                       actor=actor, reason=None,
                        deleted_at=(now_iso(began) if began else UNKNOWN_DELETE_TIME) if resumed else None)
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; the series' comment threads stay (an erasure
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py F          [100%]
voc-datalake/lambda/api/test/test_project_delete_audit_row.py:155: in test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
E   AssertionError: assert [({'sub': 'su...00:00', True)] == [({'sub': 'su...00:00', True)]
E     
E     At index 0 diff: ({'sub': 'sub-dan', 'kind': 'admin'}, None, '2026-11-20T10:00:00+00:00', True) != ({'sub': 'sub-dan', 'kind': 'admin'}, 'recorded when a stopped delete was resumed without its record; the actor is who resumed it, not necessarily who decided it (unknown)', '2026-11-20T10:00:00+00:00', True)
E     Use -v to get more diff
FAILED voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
========================= 1 failed, 1 warning in 0.77s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.73s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stopped delete with no row, resumed, gets a row saying its actor is who resumed it.
- **Real path.** The real `delete_project` over the suite's moto projects table, the store edge; only a write is made to fail where the test says.
- **Not a tautology.** The expected rows, actors, reasons, statuses and answers are literals of the test, not values the code under test computed.
- **Fails on the break.** With no reason, the row's reason is None (line 155).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** (voc-eval/62, tree 5782bd2e: an imported test suite changed, so the digest moved): the same break (voc-datalake/lambda/api/projects.py) red at line 155, green 3/3 (0.83, 0.81, 0.84 s).
- **Judged again** by voc-eval/62 on tree 5782bd2e (the test file or a suite it imports changed, so its digest moved): the Break, Red and Green above are that run's, made in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
