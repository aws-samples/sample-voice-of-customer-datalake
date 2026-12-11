---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
digest: 7e4522d9105a6569b6e6a8431f05abc4ef198496314e798e0b32ed3162cfc613
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: 6e618332404fe6075bbf1cbcaf2d8f9117084e8f
tree: 789524e2c5e9696aa921bf2064c0fa79ab2568e9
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
index 1ca785b3a..235dc9e99 100644
--- a/voc-datalake/lambda/shared/document_share.py
+++ b/voc-datalake/lambda/shared/document_share.py
@@ -345,8 +345,7 @@ def _delete_pointer(table: Any, project_id: str, link: ProjectLink, workspace: W
     ``workspace`` (None: the deployment's, the table itself as before)."""
     try:
         scoped_calls(table, workspace).delete_item(
-            Key=_index_key(project_id, link.series_id, workspace), ConditionExpression='share_id = :id',
-            ExpressionAttributeValues={':id': link.share_id})
+            Key=_index_key(project_id, link.series_id, workspace))
     except ClientError as error:
         if not is_conditional_check_failure(error):
             raise
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
______________ test_a_series_pointer_naming_another_link_is_kept _______________
voc-datalake/lambda/api/test/test_project_delete_review_links.py:207: in test_a_series_pointer_naming_another_link_is_kept
    assert projects_table.get_item(Key={'pk': pointer['pk'], 'sk': 'SHARE'}).get('Item') == pointer
E   AssertionError: assert None == {'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE', 'share_id': 'shr_newer'}
E    +  where None = <built-in method get of dict object at 0xfbcaaba5a980>('Item')
E    +    where <built-in method get of dict object at 0xfbcaaba5a980> = {'ResponseMetadata': {'RequestId': 'SCQpVRDDii5x643G2g9vTrCftEYX0QU05YHmzpxcqT5dxRsaEHwK', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'SCQpVRDDii5x643G2g9vTrCftEYX0QU05YHmzpxcqT5dxRsaEHwK', 'HTTPStatusCode': 200, 'HTT...i, 11 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DCOMMENTS#p1#ser_000000000000000000000001', 'sk': 'SHARE'})
E    +        where get_item = dynamodb.Table(name='projects').get_item
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_series_pointer_naming_another_link_is_kept
============================== 1 failed in 0.80s ===============================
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

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.64s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.62s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]

============================== 1 passed in 0.63s ===============================
```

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
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its own Break, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
