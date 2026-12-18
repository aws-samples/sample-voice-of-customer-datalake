---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_point_key_the_model_wrote_in_a_tools_input_is_sent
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_point_key_the_model_wrote_in_a_tools_input_is_sent
```



## Break

A cache point key anywhere in a request is read as Converse's.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -269,7 +269,7 @@
     blocks = [*(block for message in _list(request.get('messages')) if isinstance(message, Mapping)
                 for block in _list(message.get('content'))),
               *_list(request.get('system')), *_list(tools.get('tools') if isinstance(tools, Mapping) else None)]
-    return any(isinstance(block, Mapping) and 'cachePoint' in block for block in blocks)
+    return 'cachePoint' in json.dumps(request, default=str)  # voc-eval break
 
 
 def _unpriced_fields(request: Mapping[str, Any]) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:985: in test_a_cache_point_key_the_model_wrote_in_a_tools_input_is_sent
E   AssertionError: assert ['cachePoint'] == []
E     
E     Left contains one more item: 'cachePoint'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_cache_point_key_the_model_wrote_in_a_tools_input_is_sent
========================= 1 failed, 1 warning in 0.35s =========================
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
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A cache point key the model wrote in a tools input is sent.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a cache point key anywhere in a request is read as Converse's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
