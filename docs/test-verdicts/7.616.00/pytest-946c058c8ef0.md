---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_runner_drops_a_fallback_off_its_shape[None]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_runner_drops_a_fallback_off_its_shape[None]'
```



## Break

The runner's status keeps the key of a fallback it drops.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/unit_runner.py b/voc-datalake/lambda/engineering/runtime/unit_runner.py
--- a/voc-datalake/lambda/engineering/runtime/unit_runner.py
+++ b/voc-datalake/lambda/engineering/runtime/unit_runner.py
@@ -391,7 +391,7 @@
     fallback = bounded_fallback(report.get('model_fallback'))
     return {'step': scrub_text(str(report.get('step', '')))[:MAX_STEP_CHARACTERS],
             'recent_tools': [str(tool)[:64] for tool in tools[-MAX_RECENT_TOOLS:]],
-            'tokens': tokens, **({'model_fallback': fallback} if fallback is not None else {})}
+            'tokens': tokens, 'model_fallback': fallback}  # voc-eval break
 
 
 def bounded_fallback(raw: object, *, keys: tuple[str, ...] = ('turn',)) -> dict[str, Any] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py:85: in test_the_runner_drops_a_fallback_off_its_shape
E   AssertionError: assert 'model_fallback' not in {'step': 's', 'recent_tools': [], 'tokens': {}, 'model_fallback': None}
E    +  where {'step': 's', 'recent_tools': [], 'tokens': {}, 'model_fallback': None} = <function bounded_status at 0xe7517475f740>({'step': 's', 'model_fallback': None})
E    +    where <function bounded_status at 0xe7517475f740> = unit_runner.bounded_status
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_the_runner_drops_a_fallback_off_its_shape[None]
========================= 1 failed, 1 warning in 0.18s =========================
```

## Green

After `unit_runner.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

## Reasons

- **Tests the item.** The runner drops a fallback off its shape.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the runner's status keeps the key of a fallback it drops), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
