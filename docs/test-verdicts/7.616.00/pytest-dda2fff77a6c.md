---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_session_that_never_falls_back_reports_none
digest: 5a358a2d5cca8a25f42db684fa6166ae320473a402d0b06e70fbb7f1a31e61b5
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: 956c28fc7
tree: 8e1f81c183e76440024dc8e7201293b674185a81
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_session_that_never_falls_back_reports_none
```



## Break

Every status report carries a model_fallback key.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/status.py b/voc-datalake/lambda/engineering/runtime/harness/status.py
--- a/voc-datalake/lambda/engineering/runtime/harness/status.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/status.py
@@ -57,7 +57,7 @@
     def write(self) -> None:
         os.makedirs(self._directory, mode=0o700, exist_ok=True)
         report: dict[str, object] = {'step': self.step, 'recent_tools': list(self.recent_tools), 'tokens': self.tokens}
-        if self.model_fallback is not None:
+        if True:  # voc-eval break
             report['model_fallback'] = self.model_fallback
         body = json.dumps(report)
         fd, staged = tempfile.mkstemp(dir=self._directory, prefix='.status-')
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py:102: in test_a_session_that_never_falls_back_reports_none
E   assert 'model_fallback' not in {'step': 'finished: fixed', 'recent_tools': ['finish'], 'tokens': {'global.anthropic.claude-fable-5-2': {'in': 100, 'out': 20}}, 'model_fallback': None}
E    +  where {'step': 'finished: fixed', 'recent_tools': ['finish'], 'tokens': {'global.anthropic.claude-fable-5-2': {'in': 100, 'out': 20}}, 'model_fallback': None} = <function loads at 0xfeeeb47f5d20>('{"step": "finished: fixed", "recent_tools": ["finish"], "tokens": {"global.anthropic.claude-fable-5-2": {"in": 100, "out": 20}}, "model_fallback": null}')
E    +    where <function loads at 0xfeeeb47f5d20> = json.loads
E    +    and   '{"step": "finished: fixed", "recent_tools": ["finish"], "tokens": {"global.anthropic.claude-fable-5-2": {"in": 100, "out": 20}}, "model_fallback": null}' = read_text()
E    +      where read_text = (((PosixPath('<tmp>/test_a_session_that_never_fall0') / 'home') / '.voc') / 'status.json').read_text
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py::test_a_session_that_never_falls_back_reports_none
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `status.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_model_fallback.py . [100%]
========================= 1 passed, 1 warning in 0.17s =========================
```

## Reasons

- **Tests the item.** A session that never falls back reports none.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (every status report carries a model_fallback key), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
- Recorded again by voc-eval/248 at 956c28fc7 for 7.625.00, on its own Break, with pytest's tmp_path cut from the Red (voc-lead 12-21 12:24).
