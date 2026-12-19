---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted[not-available]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted[not-available]'
```



## Break

Fable runs at no recorded mode (aws_review misspelt).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -83,7 +83,7 @@
 
 def retention_set(record: str) -> bool:
     """(7.614.00) Whether Fable may run: the record is exactly ``aws_review`` (one rule for every reader)."""
-    return record == RETENTION_MODE
+    return record == 'aws-review'  # voc-eval break
 
 
 def recorded_mode(record: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:476: in test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted
E   assert ('fail', 'Fab...ad it.', True) == ('fail', 'Not... did).', True)
E     
E     At index 1 diff: 'Fable 5.2: data retention is aws_review, needs aws_review (for hunter).' != "Not available: global.anthropic.claude-fable-5-2 (not_subscribed, for hunter: Fable 5.2's model agreement is NOT_AVAILABLE)."
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted[not-available]
========================= 1 failed, 1 warning in 0.20s =========================
```

## Green

After `model_choice.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

- **Tests the item.** The models check names fables agreement when bedrock says it is not accepted.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (fable runs at no recorded mode (aws_review misspelt)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
