---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cccce378b, the carry's base.

## Break

The project's delete no longer sweeps its review links (`_delete_project_review_links` not called).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1654,7 +1654,7 @@
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
     # before the documents that name a series go with the partition below.
-    _delete_project_review_links(project_id, project_key, actor)
+
 
     # Keep tombstoned META forever. Guarded writers either committed before the
     # fence (and are visible to these strongly consistent scans) or fail after
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:115: in test_a_revoked_link_of_the_project_is_deleted_too
E   AssertionError: assert {'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META', 'share_id': 'shr_5be50ea491282a5c5c6747295e4dc05b', 'project_id': 'p1', ...} is None
E    +  where {'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META', 'share_id': 'shr_5be50ea491282a5c5c6747295e4dc05b', 'project_id': 'p1', ...} = <built-in method get of dict object at 0xe6777a283800>('Item')
E    +    where <built-in method get of dict object at 0xe6777a283800> = {'Item': {'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META', 'share_id': 'shr_5be50ea491282a5c5c6747...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META', 'share_id': 'shr_5be50ea491282a5c5c6747...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
E    +        and   {'pk': 'DOCSHARE#shr_5be50ea491282a5c5c6747295e4dc05b', 'sk': 'META'} = review_link_key('shr_5be50ea491282a5c5c6747295e4dc05b', workspace=None)
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
========================= 1 failed, 1 warning in 0.88s =========================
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
========================= 1 passed, 1 warning in 1.54s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A revoked link of the project and its current one must both be gone after the delete, with no registry row.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the delete no longer sweeping the links, the revoked link's row is still there (line 115).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/102 on voc-lead's carry of 7.163.00 as 7.199.00 (tree cfad9b02, at 747e4d4af; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval/103 on voc-lead's carry of 7.166.00 as 7.200.00 (tree bfe275fe, at cccce378b; this release moved the test's digest, or carried it): the same behaviour break; the Break, Red and Green above are this run's.
