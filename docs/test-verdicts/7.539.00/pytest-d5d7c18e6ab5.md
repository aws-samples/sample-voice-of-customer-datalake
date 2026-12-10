---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_write_refuses_a_saved_link_changed_since_its_read
digest: 0f1c417b2f3f5683e3160ff24931d9ba98e9668c4081a7e74111caa751a735da
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/m3
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_write_refuses_a_saved_link_changed_since_its_read
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the write's condition asks for a link that differs from the one read, so a link changed since its read is overwritten

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -151,7 +151,7 @@
         try:
             self._workspaces.update_item(
                 Key=dict(key), UpdateExpression='SET #link = :new',
-                ConditionExpression='attribute_exists(pk) AND #link = :old',
+                ConditionExpression='attribute_exists(pk) AND #link <> :old',
                 ExpressionAttributeNames={'#link': SAVED_LINK_ATTRIBUTE},
                 ExpressionAttributeValues={':new': dict(new), ':old': dict(old)})
         except ClientError as error:
```

## Red

```
__________ test_the_write_refuses_a_saved_link_changed_since_its_read __________
<scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py:253: in test_the_write_refuses_a_saved_link_changed_since_its_read
    assert eraser._write(key, stale, {'audience': {}}) is False
E   AssertionError: assert True is False
E    +  where True = _write({'pk': 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8', 'sk': 'MIGRATION#docshare#shr_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'}, {'pk': 'DOCSHARE#shr_aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', 'sk': 'META', 'project_id': 'p1', 'created_by_name': 'Someone else', ...}, {'audience': {}})
E    +    where _write = <jobs.retention.saved_links.SavedLinkEraser object at 0xf81f1de2de80>._write
FAILED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_write_refuses_a_saved_link_changed_since_its_read
============================== 1 failed in 0.43s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_the_write_refuses_a_saved_link_changed_since_its_read
============================== 1 passed in 0.41s ===============================
```

```
============================== 1 passed in 0.57s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

- **Tests the item.** The write refuses a saved link changed since its read.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the write's condition asks for a link that differs from the one read, so a link changed since its read is overwritten), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree ce6e7955 at 3fe4e1720 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 44 (at 3fe4e1720) as 7.539.00, taken for voc-eval/248 (voc-lead's 17:35 split: 7.539.00's moved test_saved_links.py entries): a later carry edited this test's file or its chain, which moved its digest.
