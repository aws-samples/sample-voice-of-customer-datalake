---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
```



## Break

A call's worst case leaves the input margin out.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -318,7 +318,7 @@
     """The most one send of ``request`` can cost: its bytes as input tokens with ``INPUT_MARGIN_TOKENS``, and its own
     output cap (``inferenceConfig.maxTokens``), at ``model``'s price; None without an output cap."""
     cap = _output_cap(request)
-    return None if cap is None else token_usd(prices, model, _size(request) + INPUT_MARGIN_TOKENS, cap)
+    return None if cap is None else token_usd(prices, model, _size(request), cap)  # voc-eval break
 
 
 def throttled(response: Any, caught_exception: BaseException | None) -> bool:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py F           [100%]
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:315: in test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
E   AssertionError: assert Decimal('0.044296000000') == Decimal('0.064296000000')
E    +  where Decimal('0.044296000000') = <function worst_call_usd at 0xe0f5ca63c9e0>(TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac...: TokenPrice(input=Decimal('4.00'), output=Decimal('20.00'), cache_read=Decimal('0.20'), cache_write=Decimal('5.00'))}), 'global.anthropic.claude-sonnet-5-5', {'modelId': 'global.anthropic.clau
E    +    where <function worst_call_usd at 0xe0f5ca63c9e0> = drive.worst_call_usd
E    +  and   Decimal('0.064296000000') = token_usd(TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac...: TokenPrice(input=Decimal('4.00'), output=Decimal('20.00'), cache_read=Decimal('0.20'), cache_write=Decimal('5.00'))}), 'global.anthropic.claude-sonnet-5-5', (2148 + 10000), 4000)
E    +    where 10000 = drive.INPUT_MARGIN_TOKENS
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
========================= 1 failed, 1 warning in 0.36s =========================
```

## Green

After `drive.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/benchmark/test/test_drive.py .           [100%]
========================= 1 passed, 1 warning in 0.31s =========================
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

- **Tests the item.** A calls worst case is its request bytes and its own output cap.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a call's worst case leaves the input margin out), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
