---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice
digest: 76030b50b403f8be48e38522d37514d62b361590465d7a0280655cbe924d0de7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: e47b74861
tree: aa1cb7fd51fd98c0428bf6f0d1922a75d80aa24d
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A privacy fix (P1, from a live check): a project's delete takes its review links with it (each recorded first, naming the project and a digest of the link, never the link's id), a reviewer's reply checks that the shared document still exists, and a link's create is refused once the project's delete has begun.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

Each link's delete record is written by `record_delete` (a new row each attempt) instead of `record_delete_once` (one row per link however often the delete is retried).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1520,8 +1520,8 @@
     written stops the delete while the link can still be found)."""
     series_ids = _commented_series_ids(project_id, project_key)
     for link in document_share.deployment_project_links(projects_table, project_id, series_ids=series_ids):
-        record_delete_once(projects_table, kind='review_link', record_id=link.digest,
-                           target=link.audit_target(project_id), actor=actor)
+        record_delete(projects_table, kind='review_link',
+                      target=link.audit_target(project_id), actor=actor)
         document_share.delete_deployment_link(projects_table, project_id, link)
 
 
```

## Red

```
____ test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice ____
<scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py:267: in test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice
    assert [row['target']['link_digest'] for row in audits] == [_digest(share['share_id'])]
E   AssertionError: assert ['0f90f78b307...d6e8c027ea5d'] == ['0f90f78b307cd6e8c027ea5d']
E     
E     Left contains one more item: '0f90f78b307cd6e8c027ea5d'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_delete_run_twice_removes_nothing_more_and_records_no_link_twice
============================== 1 passed in 0.77s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

## Reasons

- **Tests the item.** A delete stopped between a link's record and its rows, then run twice more, must leave exactly one review_link record naming the link's digest, and the link gone.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With each attempt writing its own record (`record_delete` instead of `record_delete_once`), the retries write a second row (line 267).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
