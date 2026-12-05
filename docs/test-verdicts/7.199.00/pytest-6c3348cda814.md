---
item: 7.199.00
test: voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
digest: a6c191fabda7a6eb0d93ec06e2e2fbd2bcb9304cdbf6a1624cd9975172d28932
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 3a35cad73b128a20ffa7b746ada12ae80d8581e5
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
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
index 9b6802930..aee3c25ed 100644
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1728,7 +1728,7 @@ def delete_project(project_id: str, *, workspace: WorkspaceScope | None,
     began = finish_time(meta, PROJECT_DELETION_ATTRIBUTE) if resumed else None
     record_delete_once(projects_table, kind='project', record_id=project_record_id(project_id, workspace=workspace),
                        target=delete_target(workspace, project_id=project_id),
-                       actor=actor, reason=RESUMED_DELETE_RECORD_REASON if resumed else None,
+                       actor=actor, reason=None,
                        deleted_at=(now_iso(began) if began else UNKNOWN_DELETE_TIME) if resumed else None)
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______ test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it _______
voc-datalake/lambda/api/test/test_project_delete_audit_row.py:155: in test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
    assert _resumed_rows(table, {'status': 'deleting'}) == [
E   AssertionError: assert [({'sub': 'su...00:00', True)] == [({'sub': 'su...00:00', True)]
E     
E     At index 0 diff: ({'sub': 'sub-dan', 'kind': 'admin'}, None, '2026-11-20T10:00:00+00:00', True) != ({'sub': 'sub-dan', 'kind': 'admin'}, 'recorded when a stopped delete was resumed without its record; the actor is who resumed it, not necessarily who decided it (unknown)', '2026-11-20T10:00:00+00:00', True)
E     Use -v to get more diff
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_audit_row.py::test_a_stopped_delete_resumed_without_its_row_says_who_resumed_it
============================== 1 failed in 0.74s ===============================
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

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.71s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.69s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_audit_row.py .          [100%]

============================== 1 passed in 0.70s ===============================
```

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
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
