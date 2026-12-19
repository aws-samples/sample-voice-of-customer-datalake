---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fallback_is_on_the_status_report_at_once
digest: 5a358a2d5cca8a25f42db684fa6166ae320473a402d0b06e70fbb7f1a31e61b5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fallback_is_on_the_status_report_at_once
```



## Break

The fallback is not put on the status report.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
--- a/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/converse_loop.py
@@ -275,7 +275,6 @@
         if session.context.transcript is not None:
             session.context.transcript.record('model_fallback', model=declined, to=self._model_id, turn=turn, **why)
         # (7.616.00) and on the status report, which the supervisor keeps on the session row for the run page
-        session.context.status.fell_back(declined, self._model_id, why['why'], turn)
         # (7.614.00) a retention refusal: the model is told only that it goes on (the record keeps the whole text)
         reason = ('cannot run in this account here' if why.get('why') == FALLBACK_RETENTION
                   else 'declined to go on with this task')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:93: in test_a_fallback_is_on_the_status_report_at_once
E   AssertionError: assert [None, None] == [None, {'from...', 'turn': 0}]
E     
E     At index 1 diff: None != {'from': 'global.anthropic.claude-fable-5-2', 'to': 'global.anthropic.claude-opus-5-5', 'why': 'refusal', 'turn': 0}
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_fallback_is_on_the_status_report_at_once
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `converse_loop.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

## Reasons

- **Tests the item.** A fallback is on the status report at once.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the fallback is not put on the status report), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
