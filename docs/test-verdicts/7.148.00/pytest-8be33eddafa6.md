---
item: 7.148.00
test: voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
digest: 4b904d529182616cf1fcd638a978d18fe0f25bc4abc2f90c3e4c649cbd15d99e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) The project's delete no longer sweeps its review links (`_delete_project_review_links` not called).

```diff
diff --git a/voc-datalake/lambda/api/projects.py b/voc-datalake/lambda/api/projects.py
--- a/voc-datalake/lambda/api/projects.py
+++ b/voc-datalake/lambda/api/projects.py
@@ -1780,7 +1780,7 @@
     # The review links before any other sweep: a link outliving its project would still take a reviewer's reply into
     # the deleted series. Each link's audit row first, then its rows; then the series' comment threads (7.200.00),
     # before the documents that name a series go with the partition below.
-    _delete_project_review_links(project_id, project_key, actor, workspace=workspace)
+
     # Its links to lists and people in voc-participants (7.558.00): before ``deleted``, so a stopped delete's retry
     # reads them again.
     _delete_project_participant_links(participants, project_id, workspace=workspace)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py F       [100%]
voc-datalake/lambda/api/test/test_project_delete_review_links.py:116: in test_a_revoked_link_of_the_project_is_deleted_too
E   AssertionError: assert {'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META', 'share_id': 'shr_fb902ad7347986b786a207d0d8b004c1', 'project_id': 'p1', ...} is None
E    +  where {'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META', 'share_id': 'shr_fb902ad7347986b786a207d0d8b004c1', 'project_id': 'p1', ...} = <built-in method get of dict object at 0xf5a3b02538c0>('Item')
E    +    where <built-in method get of dict object at 0xf5a3b02538c0> = {'Item': {'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META', 'share_id': 'shr_fb902ad7347986b786a207...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}}.get
E    +      where {'Item': {'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META', 'share_id': 'shr_fb902ad7347986b786a207...t, 19 Dec 2026 12:00:00 GMT', 'content-type': 'application/x-amz-json-1.0', 'status': '200', ...}, 'RetryAttempts': 0}} = get_item(Key={'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META'}, ConsistentRead=True)
E    +        where get_item = dynamodb.Table(name='projects').get_item
E    +        and   {'pk': 'DOCSHARE#shr_fb902ad7347986b786a207d0d8b004c1', 'sk': 'META'} = review_link_key('shr_fb902ad7347986b786a207d0d8b004c1', workspace=None)
FAILED voc-datalake/lambda/api/test/test_project_delete_review_links.py::test_a_revoked_link_of_the_project_is_deleted_too
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `projects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.78s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.77s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_project_delete_review_links.py .       [100%]
========================= 1 passed, 1 warning in 0.76s =========================
```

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
- **Re-recorded** by voc-eval3/1: on the train at 3a35cad73: 7.324.00 (3h-S4 part 2, a project's delete in a workspace) and its landing fixes changed this test's file or a test module it imports, so its digest moved; its assertions are unchanged. Where the recorded break no longer applied as written (the code around it moved), the same change was made again on today's code, and the diff above is that one. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 48's freeze (6e6183324): its rewrites moved the entry's digest; replayed once at the sha, its Break's own changed lines refitted where only their context moved, red at its own assertion. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
