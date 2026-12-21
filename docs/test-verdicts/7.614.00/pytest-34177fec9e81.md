---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_fable_is_said_not_offered_never_the_retention
digest: 3379986323bd28f728fad595b70e41ba4e5a91d2580c00748cb047c6174edb5d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_fable_is_said_not_offered_never_the_retention
```



## Break

The refusal takes every scope as granting Fable.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness_switch.py b/voc-datalake/lambda/engineering/runtime/harness_switch.py
--- a/voc-datalake/lambda/engineering/runtime/harness_switch.py
+++ b/voc-datalake/lambda/engineering/runtime/harness_switch.py
@@ -101,7 +101,7 @@
         held = model in granted_and_priced(env)
     except RuntimeRefused:
         held = True   # (a price setting off its shape: the retention, as before, is what is said)
-    return not_enabled(model, granted=inference_scope(env) != 'eu',
+    return not_enabled(model, granted=True,  # voc-eval break
                        mode=recorded_mode(env.get(FABLE_RETENTION_ENV, '')), held=held)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:182: in test_under_the_eu_scope_fable_is_said_not_offered_never_the_retention
E   AssertionError: assert 'global.anthr...ployment.md).' == 'Fable 5.2 is...t to no role.'
E     
E     - Fable 5.2 is not offered under -c inferenceScope=eu: Amazon Bedrock has no eu. inference profile for it, so this deployment grants it to no role.
E     + global.anthropic.claude-fable-5-2 isn't enabled in this deployment. An admin adds it with -c engineeringModelPrices (docs/deployment.md).
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_under_the_eu_scope_fable_is_said_not_offered_never_the_retention
========================= 1 failed, 1 warning in 0.43s =========================
```

## Green

After `harness_switch.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** Under the eu scope fable is said not offered never the retention.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the refusal takes every scope as granting Fable), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.625.00 (at 956c28fc7, tree 8e1f81c1): train 7.625.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
