---
item: 7.212.00
test: voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_only_an_administrator_rejects[who0]
digest: 4c648be4269807b21d02c8629eb75cb4730c70231b1da13e5cac7d8245ee2cb1
verdict: ACCEPT
evaluator: voc-eval/248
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_only_an_administrator_rejects[who0]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 560b1667f, the carry's base.

## Break

Anyone may reject (the store's administrator check off).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/store.py b/voc-datalake/lambda/engineering/knowledge/store.py
--- a/voc-datalake/lambda/engineering/knowledge/store.py
+++ b/voc-datalake/lambda/engineering/knowledge/store.py
@@ -330,7 +330,7 @@
         """An administrator's rejection of a draft, with its reason (the owner's 08:48): the version stays (D1),
         marked ``rejected`` with who, when and why, and its ``KPACKLOG#…#rejected`` row (never content), in one
         transaction; it can no longer be approved, and the agents never read it (they read the approved version)."""
-        if not (by.kind == 'person' and by.admin):
+        if False:
             raise PackForbidden('only an administrator rejects a knowledge pack')
         text = ' '.join(str(reason or '').split())
         if not text or len(text) > MAX_REJECT_REASON:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py F     [100%]
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py:65: in test_only_an_administrator_rejects
E   Failed: DID NOT RAISE PackForbidden
FAILED voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py::test_only_an_administrator_rejects[who0]
========================= 1 failed, 1 warning in 0.60s =========================
```

## Green

After `store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.54s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_pack_reject.py .     [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Only an administrator rejects.
- **Real path.** The real `PackStore` (and `KnowledgeDocs` where named) over the suite's moto engineering table: the store edge.
- **Not a tautology.** The expected statuses, actors, reasons and codes are literals of the test, not values the code under test computed.
- **Fails on the break.** With the break (anyone may reject (the store's administrator check off).), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/113 on the carry of 7.177.00 as 7.212.00 (tree bf2cfac6, at 560b1667f), the first record of this test: the Break, Red and Green above are this run's.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.212.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
