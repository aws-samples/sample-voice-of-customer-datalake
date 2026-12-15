---
item: 7.602.00
test: voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_that_is_not_a_finite_number_is_returned_unchanged[n/a]
digest: a7b9df7ab98a02f0c4db72382a83e2b4063ebc2f84fcfefaeeac5ff9b6e90c80
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-g/author
sha: 53ac56bdd
tree: 156bc207b8307b5dcab8925d7a012e1310d7d884
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The aggregator failed every record of a re-imported CSV (from a user's report and patch; the owner's yes, 12-15): the Dashboard stayed empty while enrichment succeeded.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_that_is_not_a_finite_number_is_returned_unchanged[n/a]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

non-numeric text is read as 0, not left to fail alone

```diff
diff --git a/voc-datalake/lambda/aggregator/handler.py b/voc-datalake/lambda/aggregator/handler.py
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -1133,7 +1133,7 @@
         try:
             parsed = Decimal(score.strip())
         except InvalidOperation:
-            return cast('Decimal', score)
+            return Decimal('0')  # voc-eval break
         if parsed.is_finite():
             return parsed
     return cast('Decimal', score)
```

## Red

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py F                 [100%]
voc-datalake/lambda/aggregator/test/test_text_score.py:125: in test_text_that_is_not_a_finite_number_is_returned_unchanged
E   AssertionError: assert Decimal('0') == 'n/a'
E    +  where Decimal('0') = <function _image_score at 0xe3ed8750efb0>({'sentiment_score': 'n/a'})
E    +    where <function _image_score at 0xe3ed8750efb0> = <module 'aggregator.handler' from 'voc-datalake/lambda/aggregator/handler.py'>._image_score
FAILED voc-datalake/lambda/aggregator/test/test_text_score.py::test_text_that_is_not_a_finite_number_is_returned_unchanged[n/a]
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Text that is not a finite number is returned unchanged.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (non-numeric text is read as 0, not left to fail alone), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
