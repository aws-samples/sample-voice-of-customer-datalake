---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_a_fallback_of_the_sessions_own_model_and_its_fallback
digest: 81ee53ecbe77f51e5101030077768cd1fcde1abc9b882f2533c7b1b7beee0a79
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_a_fallback_of_the_sessions_own_model_and_its_fallback
```



## Break

The kept fallback does not say its continuation.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/supervisor.py b/voc-datalake/lambda/engineering/runtime/supervisor.py
--- a/voc-datalake/lambda/engineering/runtime/supervisor.py
+++ b/voc-datalake/lambda/engineering/runtime/supervisor.py
@@ -152,7 +152,7 @@
         return {}
     if fallback.get('why') not in FALLBACK_WHYS:
         return {}
-    return {'model_fallback': {**fallback, 'continuation': session.continuation}}
+    return {'model_fallback': dict(fallback)}  # voc-eval break
 
 
 class SessionCallFailed(RuntimeError):
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py:114: in test_the_row_keeps_a_fallback_of_the_sessions_own_model_and_its_fallback
E   AssertionError: assert {'model_fallb...', 'turn': 3}} == {'model_fallb...urn': 3, ...}}
E     
E     Differing items:
E     {'model_fallback': {'from': 'global.anthropic.claude-fable-5-2', 'to': 'global.anthropic.claude-opus-5-5', 'why': 'refusal', 'turn': 3}} != {'model_fallback': {'from': 'global.anthropic.claude-fable-5-2', 'to': 'global.anthropic.claude-opus-5-5', 'why': 'refusal', 'turn': 3, ...}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_a_fallback_of_the_sessions_own_model_and_its_fallback
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `supervisor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

## Reasons

- **Tests the item.** The row keeps a fallback of the sessions own model and its fallback.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the kept fallback does not say its continuation), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
