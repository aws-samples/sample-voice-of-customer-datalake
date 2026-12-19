---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_worst_answer_keeps_the_record_under_its_bound
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_worst_answer_keeps_the_record_under_its_bound
```



## Break

'failed' made 'voc-eval' (line 111).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -108,7 +108,7 @@
 QUOTED_MAX: Final = 40
 #: The record's statuses.
 READ: Final = 'read'
-FAILED: Final = 'failed'
+FAILED: Final = 'voc-eval'
 #: The clients' limits: a 3 s connect and a 10 s read, and botocore's standard retries, 2 tries in all
 #: (``total_max_attempts``), so a call takes at most ``WORST_CALL_SECONDS``: both tries timing out and the one backoff
 #: between them (at most 2 s, as fable_retention.py allows); a test holds the two to each other.
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:808: in test_the_worst_answer_keeps_the_record_under_its_bound
E   AssertionError: assert 'voc-eval' == 'failed'
E     
E     - failed
E     + voc-eval
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_worst_answer_keeps_the_record_under_its_bound
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

## Reasons

- **Tests the item.** The worst answer keeps the record under its bound.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('failed' made 'voc-eval' (line 111)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
