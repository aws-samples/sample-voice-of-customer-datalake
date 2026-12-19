---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_models_check_names_fables_agreement_when_bedrock_says_it_is_not_accepted[not-available]
digest: 5ee2de5aa3a876f012a6da5e47ba838f7af0922773222e19997a6324537bb4b4
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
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
========================= 1 failed, 1 warning in 0.21s =========================
```

## Green

After `model_choice.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.18s =========================
```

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

## Reasons

- **Tests the item.** The models check names fables agreement when bedrock says it is not accepted.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (fable runs at no recorded mode (aws_review misspelt)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
