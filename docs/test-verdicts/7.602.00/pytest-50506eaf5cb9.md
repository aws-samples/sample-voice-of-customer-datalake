---
item: 7.602.00
test: voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `scripts` and `CHANGELOG.md` were made equal to train 64's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 53ac56bdd.

## Break

a score stored as numeric text is passed on as text

```diff
diff --git a/voc-datalake/lambda/aggregator/handler.py b/voc-datalake/lambda/aggregator/handler.py
--- a/voc-datalake/lambda/aggregator/handler.py
+++ b/voc-datalake/lambda/aggregator/handler.py
@@ -1129,7 +1129,7 @@
     if is_app_feedback(item):
         return Decimal('0')
     score = item.get('sentiment_score', Decimal('0'))
-    if isinstance(score, str):
+    if False:  # voc-eval break
         try:
             parsed = Decimal(score.strip())
         except InvalidOperation:
```

## Red

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py F                 [100%]
voc-datalake/lambda/aggregator/test/test_text_score.py:116: in test_a_row_stored_with_a_text_score_reverses_as_it_arrived
E   AssertionError: assert ('ClientError', 'TypeError') == ({'status': '...': 'success'})
E     
E     At index 0 diff: 'ClientError' != {'status': 'success'}
E     Use -v to get more diff
FAILED voc-datalake/lambda/aggregator/test/test_text_score.py::test_a_row_stored_with_a_text_score_reverses_as_it_arrived
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.46s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/aggregator/test/test_text_score.py .                 [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A row stored with a text score reverses as it arrived.
- **Real path.** Drives the real aggregator (record_handler, _image_score, process_partial_response) on moto's DynamoDB tables, and the processor's real Powertools idempotency over a moto store, local cache off.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a score stored as numeric text is passed on as text), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 64 as 7.602.00 (at 53ac56bdd, tree 156bc207), the first record of this test. The Break, Red and Green above are this run's. From a user's report and patch.
