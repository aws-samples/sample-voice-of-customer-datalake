---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's working tree (voc-mp-m on d2d85fd36, the change unstaged and frozen; the `tree` above is that index's, since nothing was staged), on Python 3.15.2. The author's tree was not edited. Recorded at d2d85fd36, as the author asked.

## Break

The project's delete no longer sweeps its review links (`_delete_project_review_links` not called).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1548,7 +1548,7 @@
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; the series' comment threads stay (an erasure
     # by email finds them, shared/project_keys.py ``deployment_series_registry_key``).
-    _delete_project_review_links(project_id, project_key, actor)
+
 
     # Keep tombstoned META forever. Guarded writers either committed before the
     # fence (and are visible to these strongly consistent scans) or fail after
```

## Red

```
______________ test_a_revoked_link_of_the_project_is_deleted_too _______________
<scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py:115: in test_a_revoked_link_of_the_project_is_deleted_too
    assert table.get_item(Key=review_link_key(share['share_id'], workspace=None),
E   AssertionError: assert {'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META', 'share_id': 'shr_da1290189b980f7f17c71e375096d0c4', 'project_id': 'p1', ...} is None
E    +  where {'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META', 'share_id': 'shr_da1290189b980f7f17c71e375096d0c4', 'project_id': 'p1', ...} = <built-in method get of dict object at 0xe5276b036000>('Item')
E    +    where <built-in method get of dict object at 0xe5276b036000> = {'Item': {'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META', 'share_id': 'shr_da1290189b980f7f17c71e...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META', 'share_id': 'shr_da1290189b980f7f17c71e...n, 30 Nov 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
E    +        and   {'pk': 'DOCSHARE#shr_da1290189b980f7f17c71e375096d0c4', 'sk': 'META'} = review_link_key('shr_da1290189b980f7f17c71e375096d0c4', workspace=None)
FAILED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
============================== 1 failed in 0.76s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.74s ===============================
```

```
============================== 1 passed in 0.73s ===============================
```

## Reasons

- **Tests the item.** A revoked link of the project and its current one must both be gone after the delete, with no registry row.
- **Real path.** The projects API (`projects.delete_project`) and the reviewer routes run over the suite's moto table, the store edge; only the delete's S3 and voc-jobs sweeps are stubbed.
- **Not a tautology.** The expected statuses, answers and keys are literals of the test or rows read back from the table, not values the code under test computed.
- **Fails on the break.** With the delete no longer sweeping the links, the revoked link's row is still there (line 115).
- **Stable.** Green 3/3 after the restore (and its file, 17 passed, before the breaks); no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree aa1cb7fd at e47b74861 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
