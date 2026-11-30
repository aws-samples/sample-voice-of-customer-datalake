---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
digest: 84d1ae45565fad3fb1642f225c8a9e1840433130650a6964193728e1f06f79e8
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

A privacy fix (P1, from a live check): a project's delete takes its review links with it (each recorded first, naming the project and a digest of the link, never the link's id), a reviewer's reply checks that the shared document still exists, and a link's create is refused once the project's delete has begun.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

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
voc-datalake/lambda/api/test/test_project_delete_review_links.py:206: in test_a_series_pointer_naming_another_link_is_kept
E   AssertionError: assert None == {'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE', 'share_id': 'shr_newer'}
E    +  where None = <built-in method get of dict object at 0xfe48991e7200>('Item')
E    +    where <built-in method get of dict object at 0xfe48991e7200> = {'ResponseMetadata': {'RequestId': 'vEEV7nzkqS66t8dLHp68cTGTODjdbdimsyILNj4n6W7Vf2qXA9FH', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'vEEV7nzkqS66t8dLHp68cTGTODjdbdimsyILNj4n6W7Vf2qXA9FH', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE'})
E    +        where get_item = dynamodb.Table(name='projects').get_item
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
========================= 1 failed, 1 warning in 0.76s =========================
```

## Green

After `document_share.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.71s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A series' pointer that names another link than the one being deleted must be kept.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the pointer deleted whatever link it names, it is gone (line 206).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
