---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fix_says_the_mode_is_the_last_read_and_how_to_read_it_again
digest: e41c1dd4dd73b626a8ad75d3aef06fa9f94239b85438da966121e449a8d94270
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 12f9613e8
tree: 8fe7cd1c1358ea4b63c8234135815ab02b17785c
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The end-to-end pass on a test deployment, its bugs fixed: a workspace's export holds its own settings and Radar rows; the shared-data note names no projects once they are the workspace's own; the imp…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fix_says_the_mode_is_the_last_read_and_how_to_read_it_again
```



## Break

The fix's re-read drops the switch-off way.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
--- a/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/model_choice.py
@@ -93,7 +93,7 @@
 FABLE_NOT_OFFERED: Final = ('Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference '
                             'profile for it, so this deployment grants it to no role.')
 #: (7.614.00) What a fix says of the mode it names (readiness).
-RETENTION_REREAD: Final = "The mode shown is the one the deployment's retention resource read at the last deploy. " + REDEPLOY
+RETENTION_REREAD: Final = "The mode shown is the one the deployment's retention resource read. " + REDEPLOY  # voc-eval break
 
 
 def fable_retention(mode: str) -> str:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:402: in test_the_fix_says_the_mode_is_the_last_read_and_how_to_read_it_again
E   assert "The mode shown is the one the deployment's retention resource read at the last deploy. Changed since? Run your usual ...; with the switch on, inherit or default is set to aws_review; add -c engineeringFableRetention=false to only read it." in "Deploy with -c engineeringFableRetention=true (the default), which sets this account's Bedrock data retention in the ...; with the switch on, in
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_fix_says_the_mode_is_the_last_read_and_how_to_read_it_again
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

- **Tests the item.** The fix says the mode is the last read and how to read it again.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the fix's re-read drops the switch-off way), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
