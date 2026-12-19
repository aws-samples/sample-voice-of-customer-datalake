---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_no_fallback_the_session_could_not_have_made[forged0]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_no_fallback_the_session_could_not_have_made[forged0]'
```



## Break

A reported fallback of another pair than the session's own is kept.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/supervisor.py b/voc-datalake/lambda/engineering/runtime/supervisor.py
--- a/voc-datalake/lambda/engineering/runtime/supervisor.py
+++ b/voc-datalake/lambda/engineering/runtime/supervisor.py
@@ -148,8 +148,6 @@
     if fallback is None:
         return {}
     own = argv_model(session.harness)
-    if fallback.get('from') != own or fallback.get('to') != FALLBACK.get(own):
-        return {}
     if fallback.get('why') not in FALLBACK_WHYS:
         return {}
     return {'model_fallback': {**fallback, 'continuation': session.continuation}}
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py:129: in test_the_row_keeps_no_fallback_the_session_could_not_have_made
E   AssertionError: assert {'model_fallb...urn': 3, ...}} == {}
E     
E     Left contains 1 more item:
E     {'model_fallback': {'continuation': 0,
E                         'from': 'global.anthropic.claude-sonnet-5-5',
E                         'to': 'global.anthropic.claude-opus-5-5',
E                         'turn': 3,
E                         'why': 'refusal'}}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_row_keeps_no_fallback_the_session_could_not_have_made[forged0]
========================= 1 failed, 1 warning in 0.50s =========================
```

## Green

After `supervisor.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.49s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

## Reasons

- **Tests the item.** The row keeps no fallback the session could not have made.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a reported fallback of another pair than the session's own is kept), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
