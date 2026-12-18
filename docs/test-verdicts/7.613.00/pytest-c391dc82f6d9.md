---
item: 7.613.00
test: voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
```



## Break

A call's worst case leaves the input margin out.

```diff
diff --git a/voc-datalake/lambda/engineering/benchmark/drive.py b/voc-datalake/lambda/engineering/benchmark/drive.py
--- a/voc-datalake/lambda/engineering/benchmark/drive.py
+++ b/voc-datalake/lambda/engineering/benchmark/drive.py
@@ -319,7 +319,7 @@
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
voc-datalake/lambda/engineering/benchmark/test/test_drive.py:316: in test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
E   AssertionError: assert Decimal('0.044296000000') == Decimal('0.064296000000')
E    +  where Decimal('0.044296000000') = <function worst_call_usd at 0xfc2248241bc0>(TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac... TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00'))}), 'global.anthropic.claude-sonnet-5-5', {'modelId': 'global.anthropic.clau
E    +    where <function worst_call_usd at 0xfc2248241bc0> = drive.worst_call_usd
E    +  and   Decimal('0.064296000000') = token_usd(TokenPrices(prices={'global.anthropic.claude-haiku-5-5': TokenPrice(input=Decimal('0.10'), output=Decimal('0.50'), cac... TokenPrice(input=Decimal('8.00'), output=Decimal('40.00'), cache_read=Decimal('0.20'), cache_write=Decimal('10.00'))}), 'global.anthropic.claude-sonnet-5-5', (2148 + 10000), 4000)
E    +    where 10000 = drive.INPUT_MARGIN_TOKENS
FAILED voc-datalake/lambda/engineering/benchmark/test/test_drive.py::test_a_calls_worst_case_is_its_request_bytes_and_its_own_output_cap
========================= 1 failed, 1 warning in 0.35s =========================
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
========================= 1 passed, 1 warning in 0.31s =========================
```

## Reasons

- **Tests the item.** A calls worst case is its request bytes and its own output cap.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a call's worst case leaves the input margin out), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of part E's driver (voc-mp-e's aff05e625 and 73ff62da2, pre-judged GO) at ab80989d4.
- **Judged again** by voc-eval/248 on voc-lead's train 7.614.00 (at 12f9613e8, tree 8fe7cd1c): train 7.614.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
