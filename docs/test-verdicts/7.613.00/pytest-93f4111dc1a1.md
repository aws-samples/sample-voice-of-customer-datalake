---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_is_the_bytes_once_the_conversation_shrank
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_is_the_bytes_once_the_conversation_shrank
```



## Break

The estimate ignores a shrunk conversation.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -634,7 +634,7 @@
         request's bytes and the margin before any answer, or once the model or the conversation changed (a fallback's
         new conversation, its own tokenizer)."""
         size = _size(request)
-        if self.last_input is None or request.get('modelId') != self.last_model or size < self.last_size:
+        if self.last_input is None or request.get('modelId') != self.last_model:  # voc-eval break
             return size + INPUT_MARGIN_TOKENS
         return self.last_input + (size - self.last_size) + INPUT_MARGIN_TOKENS
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:896: in test_the_estimate_is_the_bytes_once_the_conversation_shrank
E   AssertionError: assert -194851 == (5149 + 10000)
E    +  where -194851 = input_estimate({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where input_estimate = Metered(client=<engineering.benchmark.test.test_drive.Counted object at 0xee99e2575d30>, ledger=Ledger(path=PosixPath(...tles=0, capped=False, errored='', last_size=400000, last_input=190000, last_model='global.anthropic.claude-sonnet-5-5').input_estimate
E    +  and   5149 = <function _size at 0xee99e3155900>({'modelId': 'global.anthropic.claude-sonnet-5-5', 'messages': [{'role': 'user', 'content': [{'text': 'xxxxxxxxxxxxxxxx...xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx'}]}], 'inferenceConfig': {'maxTokens': 32000}})
E    +    where <function _size at 0xee99e3155900> = drive._size
E    +  and   10000 = drive.INPUT_MARGIN_TOKENS
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_the_estimate_is_the_bytes_once_the_conversation_shrank
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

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

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

## Reasons

- **Tests the item.** The estimate is the bytes once the conversation shrank.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the estimate ignores a shrunk conversation), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
