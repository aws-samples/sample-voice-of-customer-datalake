---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

Each link is deleted before its audit row is written, not after.

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1524,9 +1524,9 @@
     once, its comment partition, then its registry row last (shared/comment_series_delete.py)."""
     series_ids = _commented_series_ids(project_id, project_key)
     for link in document_share.deployment_project_links(projects_table, project_id, series_ids=series_ids):
+        document_share.delete_deployment_link(projects_table, project_id, link)
         record_delete_once(projects_table, kind='review_link', record_id=link.digest,
                            target=link.audit_target(project_id), actor=actor)
-        document_share.delete_deployment_link(projects_table, project_id, link)
     delete_deployment_series(projects_table, project_id,
                              series_ids | deployment_series_ids(projects_table, project_id), actor=actor)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:163: in test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
E   AssertionError: assert None is not None
E    +  where None = <built-in method get of dict object at 0xe848eb7dd780>('Item')
E    +    where <built-in method get of dict object at 0xe848eb7dd780> = {'ResponseMetadata': {'RequestId': 'mf5nR6JIGRRJE1rxSLEByfdA8yTJvt50VbviGDNB5dSQgKWFIOk6', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'ResponseMetadata': {'RequestId': 'mf5nR6JIGRRJE1rxSLEByfdA8yTJvt50VbviGDNB5dSQgKWFIOk6', 'HTTPStatusCode': 200, 'HTT...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_31c67728d8fea348d1b22e27114cca25', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_link_whose_record_cannot_be_written_is_kept_for_the_retry
========================= 1 failed, 1 warning in 0.89s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.84s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.83s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** When a link's audit row cannot be written, the delete must stop with the link still there, so a retry finds and records it.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the link deleted before its record is written, the link is gone with no record (line 155).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
