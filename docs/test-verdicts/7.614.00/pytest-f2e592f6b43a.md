---
item: 7.614.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_registry_shows_fable_held_by_the_retention_with_the_sentence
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_registry_shows_fable_held_by_the_retention_with_the_sentence
```



## Break

The Registry lists no model held back by the retention (the verdict's break, placed again on the code 7.625.00 moved: refused_models now builds its held models beside the ones the check fails).

```diff
diff --git a/voc-datalake/lambda/engineering/model_choices.py b/voc-datalake/lambda/engineering/model_choices.py
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -128,7 +128,7 @@
     now (``check_refusal``)."""
     try:
         mode = recorded_mode(env.get(FABLE_RETENTION_ENV, ''))
-        held = {model: not_enabled(model, mode=mode) for model in retention_held(env)}
+        held = {}  # voc-eval break
         failing = {model: check_refusal(model) for model in native_models(env) & failing_now() if model not in held}
         return dict(sorted({**held, **failing}.items()))
     except RuntimeRefused:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py:199: in test_the_registry_shows_fable_held_by_the_retention_with_the_sentence
E   assert {} == {'global.anth...nly read it.'}
E     
E     Right contains 1 more item:
E     {'global.anthropic.claude-fable-5-2': "Fable needs this account's Bedrock data "
E                                           'retention set to aws_review (Agent '
E                                           'orchestration → Automations → Set up or '
E                                           'Change setup… → Before it can run), or '
E                                           'choose another model; recorded as '...
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py::test_the_registry_shows_fable_held_by_the_retention_with_the_sentence
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `model_choices.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fable_native.py . [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

## Reasons

- **Tests the item.** The registry shows fable held by the retention with the sentence.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the Registry lists no greyed model), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.614.00's (voc-mp-e's 2713e4530, pre-judged GO at 10:27; its 4c50d1068 at 07:55) at 12f9613e8 with 2713e4530 and 5a324920c in the tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.615.00 (at 2038bc33e, tree 94c6cc19): train 7.615.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f): train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- Recorded again by voc-eval/248 at 956c28fc7 for 7.625.00 (S3 moved this test's digest), its verdict's break placed again on the moved lines.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
