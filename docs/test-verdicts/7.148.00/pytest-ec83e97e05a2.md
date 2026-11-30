---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

Each link is deleted before its audit row is written, not after.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1520,9 +1520,9 @@
     written stops the delete while the link can still be found)."""
     series_ids = _commented_series_ids(project_id, project_key)
     for link in document_share.deployment_project_links(projects_table, project_id, series_ids=series_ids):
+        document_share.delete_deployment_link(projects_table, project_id, link)
         record_delete_once(projects_table, kind='review_link', record_id=link.digest,
                            target=link.audit_target(project_id), actor=actor)
-        document_share.delete_deployment_link(projects_table, project_id, link)
 
 
 @tracer.capture_method
```

## Red

```
_______ test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry _______
<scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py:155: in test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
    assert table.get_item(Key=key, ConsistentRead=True).get('Item') is not None
E   AssertionError: assert None is not None
E    +  where None = <built-in method get of dict object at 0xf275a8652780>('Item')
E    +    where <built-in method get of dict object at 0xf275a8652780> = {'ResponseMetadata': {'RequestId': 'EC9WkE5h8eztNH7RCw1XhXXvXa5ljdTurdIfsmDfqMnsSwxtw28Q', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'EC9WkE5h8eztNH7RCw1XhXXvXa5ljdTurdIfsmDfqMnsSwxtw28Q', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_4c639bcbc4dbc140caf426fb2fc602cc', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
============================== 1 failed in 0.77s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
============================== 1 passed in 0.80s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **Tests the item.** When a link's audit row cannot be written, the delete must stop with the link still there, so a retry finds and records it.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the link deleted before its record is written, the link is gone with no record (line 155).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
