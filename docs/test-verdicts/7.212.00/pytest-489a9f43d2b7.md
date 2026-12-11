---
item: 7.212.00
test: voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
digest: 4c648be4269807b21d02c8629eb75cb4730c70231b1da13e5cac7d8245ee2cb1
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A knowledge-pack version can be rejected, with a reason (the owner's 08:48): an administrator rejects a draft with 1-500 characters of reason; the version stays, marked rejected with who, when and why, with its content-free log row, in one transaction; it can no longer be approved (the store's and the docs' approval refuse it, the route with 409), only a draft is rejected, and the agents never read it. The route `POST …/versions/<version>/reject {reason}` answers 400 for any other body, 403 for anyone but an administrator acting for themselves, and 404 for an unknown version.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 560b1667f, the carry's base.

## Break

A rejection marks the version approved and moves the approved pointer to it (one whole-file break: either alone makes the agents' read fail before the test's assertion).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/store.py b/voc-datalake/lambda/engineering/knowledge/store.py
--- a/voc-datalake/lambda/engineering/knowledge/store.py
+++ b/voc-datalake/lambda/engineering/knowledge/store.py
@@ -344,12 +344,15 @@
                         'UpdateExpression': 'SET #s = :rejected, rejected_by = :by, rejected_at = :at, '
                                             'rejected_reason = :reason',
                         'ConditionExpression': '#s = :draft', 'ExpressionAttributeNames': {'#s': 'status'},
-                        'ExpressionAttributeValues': {':rejected': {'S': REJECTED}, ':draft': {'S': DRAFT},
+                        'ExpressionAttributeValues': {':rejected': {'S': APPROVED}, ':draft': {'S': DRAFT},
                                                       ':by': {'S': by.id}, ':at': {'S': at}, ':reason': {'S': text}}}},
             {'Put': {'TableName': self.table, 'ConditionExpression': 'attribute_not_exists(pk)', 'Item': {
                 **repo_key(ws, connection, f'KPACKLOG#{segment}#{version:06d}#rejected'),
                 'by': {'S': by.id}, 'at': {'S': at}, 'version': {'N': str(version)}, 'reason': {'S': text}}}},
         ]
+        items.append({'Update': {'TableName': self.table, 'Key': repo_key(ws, connection, f'KPACK#{segment}'),
+                              'UpdateExpression': 'SET approved_version = :v',
+                              'ExpressionAttributeValues': {':v': {'N': str(version)}}}})
         transact_or_refuse(self.client, items, PackConflict('the version changed meanwhile: read it again'))
         return self.version(ws, connection, package, version)
 
```

## Red

```
________________ test_the_agents_never_read_a_rejected_version _________________
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py:115: in test_the_agents_never_read_a_rejected_version
    assert read.version == first
E   AssertionError: assert 2 == 1
E    +  where 2 = AgentPack(version=2, text='<<<DATA knowledge-pack-architecture 33b88ad2a8e2b7ab>>>\n# Architecture: `packages/web`\n\n...ork: `packages/web`\n\nNothing is known about this yet.\n\n<<<END DATA knowledge-pack-how-we-work 33b88ad2a8e2b7ab>>>').version
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

## Reasons

- **Tests the item.** The agents keep reading the approved version after a later draft is rejected.
- **Real path.** The real `PackStore` (and `KnowledgeDocs` where named) over the suite's moto engineering table: the store edge.
- **Not a tautology.** The expected statuses, actors, reasons and codes are literals of the test, not values the code under test computed.
- **Fails on the break.** With the break (a rejection marks the version approved and moves the approved pointer to it (one whole-file break: either alone makes the agents' read fail before the test's assertion).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/113 on the carry of 7.177.00 as 7.212.00 (tree bf2cfac6, at 560b1667f), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.212.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
