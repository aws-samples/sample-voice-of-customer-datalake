---
item: 7.200.00
test: voc-datalake/lambda/api/test/test_project_delete_threads.py::test_the_delete_removes_every_thread_and_the_series_registry_row
digest: b79aca1884967bb4a11b27b7974640a72065a1052abd2a89d0c22779c930ea89
verdict: ACCEPT
evaluator: voc-eval/103
author: voc-mp-d/author
sha: cccce378b
tree: bfe275fe48133fd9afabe0da794451e8b265cdc5
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's delete takes its documents' comment threads with it (TENETS.md D5, the owner's answer): after its review links, each series the project's documents name or the deployment's series registry lists is recorded once (`AUDIT#delete` kind `comment_series`, its ids and `threads_deleted`, no content), its comment partition deleted, then its registry row last. A deployment thread is put only in a transaction that checks the project has no delete begun, so no thread outlives its registry row (a conflict is tried again, up to 3 times). A one-off script sweeps what projects deleted before left: dry run by default, `--apply` in the delete's order, a project with no META fenced first and only with `--include-missing-meta`, every removal recorded once.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_threads.py::test_the_delete_removes_every_thread_and_the_series_registry_row
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The project's delete no longer deletes its series (the `delete_deployment_series` call dropped).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1527,8 +1527,6 @@
         record_delete_once(projects_table, kind='review_link', record_id=link.digest,
                            target=link.audit_target(project_id), actor=actor)
         document_share.delete_deployment_link(projects_table, project_id, link)
-    delete_deployment_series(projects_table, project_id,
-                             series_ids | deployment_series_ids(projects_table, project_id), actor=actor)
 
 
 #: The reason a finished delete's audit row says it was written late (7.199.00): its ``deleted_at`` is the delete's
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py F            [100%]
voc-datalake/lambda/api/test/test_project_delete_threads.py:86: in test_the_delete_removes_every_thread_and_the_series_registry_row
E   AssertionError: assert ([{'pk': 'DCO...cf66ac635c6']) == ([], [])
E     
E     At index 0 diff: [{'pk': 'DCOMMENTS#p1#ser_48ccef65df6cecf66ac635c6', 'sk': 'C#dc_00001796040000669500d23408', 'comment_id': 'dc_00001796040000669500d23408', 'project_id': 'p1', 'series_id': 'ser_48ccef65df6cecf66ac635c6', 'document_id': 'd1', 'version': Decimal('1'), 'author': {'kind': 'user', 'sub': 'owner-sub', 'name': 'Olive Owner'}, 'text': 'Owner note', 'anchor': None, 'status': 'open'
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/api/test/test_project_delete_threads.py::test_the_delete_removes_every_thread_and_the_series_registry_row
========================= 1 failed, 1 warning in 0.84s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_threads.py .            [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A project's delete removes every thread of its series and the series' registry row.
- **Real path.** The real `delete_project` over the suite's moto projects table (its S3 and voc-jobs sweeps stubbed, proven elsewhere), with threads made through the real review routes, the store edge.
- **Not a tautology.** The expected rows, counts, records and lines are literals of the test, not values the code under test computed.
- **Fails on the break.** With the series not deleted, its threads and registry row stay (line 86).
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
