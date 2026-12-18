---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_counts_the_bytes_added_since_the_last_answer
digest: 555c4e14e4f11b4c6308cd94c5cc3c08fed3e331f7c18e78264b2f624fdffaaa
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: ab80989d4
tree: 739adfa8932896736a58025e101c269a2d8b668b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_counts_the_bytes_added_since_the_last_answer
```



## Break

The estimate leaves out the bytes added since the last answer.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -634,7 +634,7 @@
         size = _size(request)
         if self.last_input is None or request.get('modelId') != self.last_model or size < self.last_size:
             return size + INPUT_MARGIN_TOKENS
-        return self.last_input + (size - self.last_size) + INPUT_MARGIN_TOKENS
+        return self.last_input + INPUT_MARGIN_TOKENS  # voc-eval break
 
     def converse(self, **request: Any) -> dict[str, Any]:
         model = str(request.get('modelId', ''))
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:916: in test_the_estimate_counts_the_bytes_added_since_the_last_answer
E   AssertionError: assert 60000 == (((50000 + 5149) - 1000) + 10000)
E    +  where 60000 = input_estimate({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where input_estimate = Metered(client=<engineering.benchmark.test.test_drive.Counted object at 0xe81b3d941e80>, ledger=Ledger(path=PosixPath(...rottles=0, capped=False, errored='', last_size=1000, last_input=50000, last_model='global.anthropic.claude-sonnet-5-5').input_estimate
E    +  and   5149 = <function _size at 0xe81b3e540720>({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where <function _size at 0xe81b3e540720> = drive._size
E    +  and   10000 = drive.INPUT_MARGIN_TOKENS
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_counts_the_bytes_added_since_the_last_answer
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** The estimate counts the bytes added since the last answer.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the estimate leaves out the bytes added since the last answer), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
