---
item: 7.625.00
test: voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_the_deadline_is_read_from_the_lambda_context[context0-120.0]
digest: 08eec917c55d179ab6b3b194ceafd4fcfa267e1378e9f7f99138e08bf33b863a
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d
sha: 70aceb5cd
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The agents read the model check too: a plan step and an engineering run start only on a model the deployment can call, falling within its family to one that passes, and are refused in the check's wor…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_the_deadline_is_read_from_the_lambda_context[context0-120.0]'
```



## Break

'get_remaining_time_in_millis' made 'voc-eval' (line 586).

```diff
diff --git a/voc-datalake/plugins/webscraper/ingestor/handler.py b/voc-datalake/plugins/webscraper/ingestor/handler.py
--- a/voc-datalake/plugins/webscraper/ingestor/handler.py
+++ b/voc-datalake/plugins/webscraper/ingestor/handler.py
@@ -624,7 +624,7 @@
 
 def deadline_of(context: Any) -> float | None:
     """When the invocation's time ends (``_clock``), from the Lambda context; ``None`` without one."""
-    remaining = getattr(context, 'get_remaining_time_in_millis', None)
+    remaining = getattr(context, 'voc-eval', None)
     millis = remaining() if callable(remaining) else None
     if isinstance(millis, bool) or not isinstance(millis, int | float):
         return None
```

## Red

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py F [100%]
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py:90: in test_the_deadline_is_read_from_the_lambda_context
E   AssertionError: assert None == 120.0
E    +  where None = <function deadline_of at 0xf5c50105f740>(namespace(get_remaining_time_in_millis=<function <lambda> at 0xf5c501bd3690>))
E    +    where <function deadline_of at 0xf5c50105f740> = <module 'webscraper.ingestor.handler' from 'voc-datalake/plugins/webscraper/ingestor/handler.py'>.deadline_of
FAILED voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py::test_the_deadline_is_read_from_the_lambda_context[context0-120.0]
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `handler.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/plugins/webscraper/ingestor/test_webscraper_time_limit.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

## Reasons

- **Tests the item.** The deadline is read from the lambda context.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break ('get_remaining_time_in_millis' made 'voc-eval' (line 586)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.625.00's (voc-mp-d's gaps part B; voc-lead 12-21 15:31) at 956c28fc7 with 7.625.00's working tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.626.00 (at 70aceb5cd, tree 69bf83bb): train 7.626.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
