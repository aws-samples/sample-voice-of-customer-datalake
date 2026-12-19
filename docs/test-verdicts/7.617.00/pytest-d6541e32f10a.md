---
item: 7.617.00
test: voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_time_left_is_the_retention_resources[none]
digest: d0b7a9b2ee0516cfd608dd52357967f63d501cb4e4d5496fb1d1b6129a1274b1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e
sha: 243444ff4
tree: bdd6e0f86e8b77a439aa031a0ba17b4dc518d3d2
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item



## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_time_left_is_the_retention_resources[none]'
```



## Break

'inf' made 'voc-eval' (line 191).

```diff
diff --git a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
--- a/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
+++ b/voc-datalake/lambda/custom_resources/fable_price/fable_price.py
@@ -188,7 +188,7 @@
     """The seconds the run has left, read from the Lambda context each time; no context (a test, a local run): no
     limit."""
     clock: Callable[[], Any] | None = getattr(context, 'get_remaining_time_in_millis', None)
-    return (lambda: float(clock()) / 1000) if callable(clock) else (lambda: float('inf'))
+    return (lambda: float(clock()) / 1000) if callable(clock) else (lambda: float('voc-eval'))
 
 
 def fetch(client: Any, region: str, model_name: str, time_left: Callable[[], float] = lambda: float('inf')
```

## Red

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py F          [100%]
voc-datalake/lambda/custom_resources/test/test_fable_price.py:710: in test_the_time_left_is_the_retention_resources
E   AssertionError: assert 'ValueError' == inf
E    +  where 'ValueError' = _seconds(<function _time_left at 0xfa950e324300>, None)
E    +    where <function _time_left at 0xfa950e324300> = resource._time_left
E    +  and   inf = _seconds(<function _remaining at 0xfa950cbc66c0>, None)
E    +    where <function _remaining at 0xfa950cbc66c0> = <module 'custom_resources.fable_retention.fable_retention' from 'voc-datalake/lambda/custom_resources/fable_retention/fable_retention.py'>._remaining
FAILED voc-datalake/lambda/custom_resources/test/test_fable_price.py::test_the_time_left_is_the_retention_resources[none]
========================= 1 failed, 1 warning in 0.27s =========================
```

## Green

After `fable_price.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.23s =========================
```

```
collected 1 item
voc-datalake/lambda/custom_resources/test/test_fable_price.py .          [100%]
========================= 1 passed, 1 warning in 0.22s =========================
```

## Reasons

- **Tests the item.** The time left is the retention resources.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('inf' made 'voc-eval' (line 191)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
