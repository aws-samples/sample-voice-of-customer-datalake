---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
digest: 662a14924cbfd2c0e1a6da64232d9b71ade9fa836c6d650555623543f9d2c8ce
verdict: ACCEPT
evaluator: voc-eval/39
author: voc-mp-d/author
sha: d2d85fd36
tree: 680b683dfa58daefbd92f47f16b3fa6227e7a86d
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

The series' pointer is deleted whatever link it names (its condition dropped).

```diff
diff --git a/voc-datalake/lambda/shared/document_share.py b/voc-datalake/lambda/shared/document_share.py
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -308,8 +308,7 @@
 def _delete_pointer(table: Any, project_id: str, link: ProjectLink) -> None:
     """The series' ``SHARE`` pointer, only while it names this link (a revoked link's series may point elsewhere)."""
     try:
-        table.delete_item(Key=_index_key(project_id, link.series_id, None), ConditionExpression='share_id = :id',
-                          ExpressionAttributeValues={':id': link.share_id})
+        table.delete_item(Key=_index_key(project_id, link.series_id, None))
     except ClientError as error:
         if not is_conditional_check_failure(error):
             raise
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:198: in test_a_series_pointer_naming_another_link_is_kept
E   AssertionError: assert None == {'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE', 'share_id': 'shr_newer'}
E    +  where None = <built-in method get of dict object at 0xea44709663c0>('Item')
E    +    where <built-in method get of dict object at 0xea44709663c0> = {'ResponseMetadata': {'RequestId': 'tNLfDVxARSO0IefyFVsijS9JxGVsnLIR2wkzckkNjEtE4EeYowq8', 'HTTPStatusCode': 200, 'HTT...n, 29 Nov 2026 12:00:01 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'tNLfDVxARSO0IefyFVsijS9JxGVsnLIR2wkzckkNjEtE4EeYowq8', 'HTTPStatusCode': 200, 'HTT...n, 29 Nov 2026 12:00:01 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE'})
E    +        where get_item = dynamodb.Table(name='projects').get_item
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
========================= 1 failed, 1 warning in 1.32s =========================
```

## Green

After `document_share.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.93s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.80s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 1.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A series' pointer that names another link than the one being deleted must be kept.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the pointer deleted whatever link it names, it is gone (line 198).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval/39 after the author fixed two other cases of this file (its digest moved), and document_share.py's cancellation read moved to shared/aws.py: the Break, Red and Green above are this run's, the same break as before.
