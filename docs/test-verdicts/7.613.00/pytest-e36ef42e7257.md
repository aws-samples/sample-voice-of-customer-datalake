---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_counts_the_bytes_added_since_the_last_answer
digest: 0b58994f847bf304541b8c486ffbc3a8e1d2ce7a412f4c68866ba18d1351aa5a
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
@@ -636,7 +636,7 @@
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
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:918: in test_the_estimate_counts_the_bytes_added_since_the_last_answer
E   AssertionError: assert 60000 == (((50000 + 5149) - 1000) + 10000)
E    +  where 60000 = input_estimate({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where input_estimate = Metered(client=<engineering.benchmark.test.test_drive.Counted object at 0xf18b42c09d30>, ledger=Ledger(path=PosixPath(...rottles=0, capped=False, errored='', last_size=1000, last_input=50000, last_model='global.anthropic.claude-sonnet-5-5').input_estimate
E    +  and   5149 = <function _size at 0xf18b437e5900>({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where <function _size at 0xf18b437e5900> = drive._size
E    +  and   10000 = drive.INPUT_MARGIN_TOKENS
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_counts_the_bytes_added_since_the_last_answer
========================= 1 failed, 1 warning in 0.35s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** The estimate counts the bytes added since the last answer.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the estimate leaves out the bytes added since the last answer), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
