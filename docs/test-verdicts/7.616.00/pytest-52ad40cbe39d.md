---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_fables_agreement_is_named_only_where_the_record_reads_aws_review
digest: 8599f02b1fac23bf65c2825adc8e424532bedbb1cfb17f8d01e60d648af0da2e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_fables_agreement_is_named_only_where_the_record_reads_aws_review
```



## Break

The agreement is named whatever the record reads.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1038,7 +1038,7 @@
     gave: neither '' nor ``AVAILABLE``) and the record reads aws_review (``retention_set``: where the retention
     resource accepts it, as ``AGREEMENT_FIX`` says); '' for any other model, status, agreement (an entitlement, say) or
     record."""
-    if status != 'not_subscribed' or not needs_retention(model) or not retention_set(ctx.settings.fable_retention):
+    if status != 'not_subscribed' or not needs_retention(model):  # voc-eval break
         return ''
     agreement = ctx.ports.model_agreement(model)
     return '' if agreement == AGREEMENT_AVAILABLE else agreement
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:487: in test_fables_agreement_is_named_only_where_the_record_reads_aws_review
E   assert ('fail', 'Not...hat it did).') == ('fail', 'Not... and region.')
E     
E     At index 1 diff: "Not available: global.anthropic.claude-fable-5-2 (not_subscribed, for hunter: Fable 5.2's model agreement is NOT_AVAILABLE)." != 'Not available: global.anthropic.claude-fable-5-2 (not_subscribed, for hunter).'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_fables_agreement_is_named_only_where_the_record_reads_aws_review
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

- **Tests the item.** Fables agreement is named only where the record reads aws review.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the agreement is named whatever the record reads), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
