---
item: 7.212.00
test: voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
digest: ec3e3c5e3a71eb01f27a7080da277d3fe33a4cd10c2a47e5e5ce72e72bb3fbd3
verdict: ACCEPT
evaluator: voc-eval/113
author: voc-mp-b/author
sha: 560b1667f
tree: bf2cfac68a91825b81f8aa8fc9428b2e2ae67161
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
@@ -320,12 +320,15 @@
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
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py F     [100%]
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py:115: in test_the_agents_never_read_a_rejected_version
E   AssertionError: assert 2 == 1
E    +  where 2 = AgentPack(version=2, text='<<<DATA knowledge-pack-architecture 08f88fe2ab7d92d0>>>\n# Architecture: `packages/web`\n\n...ork: `packages/web`\n\nNothing is known about this yet.\n\n<<<END DATA knowledge-pack-how-we-work 08f88fe2ab7d92d0>>>').version
FAILED voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_agents_never_read_a_rejected_version
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The agents keep reading the approved version after a later draft is rejected.
- **Real path.** The real `PackStore` (and `KnowledgeDocs` where named) over the suite's moto engineering table: the store edge.
- **Not a tautology.** The expected statuses, actors, reasons and codes are literals of the test, not values the code under test computed.
- **Fails on the break.** With the break (a rejection marks the version approved and moves the approved pointer to it (one whole-file break: either alone makes the agents' read fail before the test's assertion).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/113 on the carry of 7.177.00 as 7.212.00 (tree bf2cfac6, at 560b1667f), the first record of this test: the Break, Red and Green above are this run's.
