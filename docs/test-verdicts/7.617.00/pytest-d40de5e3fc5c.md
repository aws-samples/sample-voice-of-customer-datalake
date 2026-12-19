---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_no_record_passes_saying_no_role_runs_fable_and_eu_says_not_offered
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_no_record_passes_saying_no_role_runs_fable_and_eu_says_not_offered
```



## Break

Under eu readiness reads a price anyway.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1158,7 +1158,7 @@
     settings, model = ctx.settings, BEDROCK_MODELS['fable']
     record = settings.fable_price
     if settings.inference_scope == 'eu':
-        return Check('fable_price', 'pass', f'{FABLE_NOT_OFFERED} No price is read for it.', '', MODELS_DOCS)
+        pass  # voc-eval break
     if code := unreadable_code(record):
         return Check('fable_price', 'warn', f'The Agents API could not read the Fable 5.2 price record ({code}). The '
                      'runtime prices Fable 5.2 from its own copy, taken at its last deploy (or at the '
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:324: in test_no_record_passes_saying_no_role_runs_fable_and_eu_says_not_offered
E   assert ('pass', 'Fab...ot above it.') == ('pass', 'Fab...read for it.')
E     
E     At index 1 diff: "Fable 5.2 is priced at the release's default (input 8, output 40, cache read 0.2, cache write 10 USD per million tokens): its Price List price in us-west-2 (published 2026-12-18T21:30:14Z) is not above it." != 'Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference profile for it, so this deployment grants it to no role. No price is read fo
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_no_record_passes_saying_no_role_runs_fable_and_eu_says_not_offered
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** No record passes saying no role runs fable and eu says not offered.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (under eu readiness reads a price anyway), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
