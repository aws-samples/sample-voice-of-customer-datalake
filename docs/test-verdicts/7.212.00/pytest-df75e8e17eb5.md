---
item: 7.212.00
test: voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_rejection_is_logged_without_content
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_rejection_is_logged_without_content
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 560b1667f, the carry's base.

## Break

The rejection's log row carries content beside who, when, version and why.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/store.py b/voc-datalake/lambda/engineering/knowledge/store.py
--- a/voc-datalake/lambda/engineering/knowledge/store.py
+++ b/voc-datalake/lambda/engineering/knowledge/store.py
@@ -324,7 +324,8 @@
                                                       ':by': {'S': by.id}, ':at': {'S': at}, ':reason': {'S': text}}}},
             {'Put': {'TableName': self.table, 'ConditionExpression': 'attribute_not_exists(pk)', 'Item': {
                 **repo_key(ws, connection, f'KPACKLOG#{segment}#{version:06d}#rejected'),
-                'by': {'S': by.id}, 'at': {'S': at}, 'version': {'N': str(version)}, 'reason': {'S': text}}}},
+                'by': {'S': by.id}, 'at': {'S': at}, 'version': {'N': str(version)}, 'reason': {'S': text},
+                'documents': {'S': 'the pack'}}}},
         ]
         transact_or_refuse(self.client, items, PackConflict('the version changed meanwhile: read it again'))
         return self.version(ws, connection, package, version)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py F     [100%]
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py:39: in test_the_rejection_is_logged_without_content
E   AssertionError: assert {'by': {'S': ...outes.'}, ...} == {'by': {'S': ...the routes.'}}
E     
E     Omitting 4 identical items, use -vv to show
E     Left contains 1 more item:
E     {'documents': {'S': 'the pack'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_the_rejection_is_logged_without_content
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The rejection writes its `KPACKLOG#…#rejected` row with who, when and why, and no pack content.
- **Real path.** The real `PackStore` (and `KnowledgeDocs` where named) over the suite's moto engineering table: the store edge.
- **Not a tautology.** The expected statuses, actors, reasons and codes are literals of the test, not values the code under test computed.
- **Fails on the break.** With the break (the rejection's log row is written under another key (`…#refused`, not `…#rejected`).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/113 on the carry of 7.177.00 as 7.212.00 (tree bf2cfac6, at 560b1667f), the first record of this test: the Break, Red and Green above are this run's.
