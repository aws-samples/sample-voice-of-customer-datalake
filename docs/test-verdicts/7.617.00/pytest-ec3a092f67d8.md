---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_readiness_route_reads_the_price_record_at_request_time
digest: a1074c2b2cbc6ec9600e84361fce3431453f8d4c632746e121ae2122a39998d2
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_readiness_route_reads_the_price_record_at_request_time
```



## Break

The readiness route does not read the price record.

```diff
diff --git a/voc-datalake/lambda/engineering/model_choices.py b/voc-datalake/lambda/engineering/model_choices.py
--- a/voc-datalake/lambda/engineering/model_choices.py
+++ b/voc-datalake/lambda/engineering/model_choices.py
@@ -81,7 +81,7 @@
 def readiness_env() -> dict[str, str]:
     """(7.617.00) ``request_env`` with the Fable price record read too (``ENGINEERING_MODEL_PRICE_READ``, from the
     parameter ``ENGINEERING_FABLE_PRICE_PARAMETER`` names, cached): only readiness reads it (its ``fable_price``)."""
-    return PRICE_RECORDS.env_with_record(request_env())
+    return request_env()  # voc-eval break
 
 
 def on_kiro(env: Mapping[str, str]) -> frozenset[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:427: in test_the_readiness_route_reads_the_price_record_at_request_time
E   assert None == '{"status": "read", "why": "", "lasting": false, "region": "us-west-2", "published": "2026-12-18T21:30:14Z", "prices": {"global.anthropic.claude-fable-5-2": {"input": "8", "output": "40", "cacheRead": "0.2", "cacheWrite": "10"}}}'
E    +  where None = <built-in method get of dict object at 0xe215e7a82600>('ENGINEERING_MODEL_PRICE_READ')
E    +    where <built-in method get of dict object at 0xe215e7a82600> = {'CHROMEDRIVER': '/usr/bin/chromedriver', 'SHELL': '/bin/bash', 'COREPACK_ENABLE_AUTO_PIN': '0', 'CLAUDE_CODE_3P_SEEDED_OPUS_DEFAULT': 'us.anthropic.claude-opus-5-5', ...}.get
E    +  and   '{"status": "read", "why": "", "lasting": false, "region": "us-west-2", "published": "2026-12-18T21:30:14Z", "prices": {"global.anthropic.claude-fable-5-2": {"input": "8", "output": "40", "cacheRead": "0.2", "cacheWrite": "10"}}}' = _record()
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_the_readiness_route_reads_the_price_record_at_request_time
========================= 1 failed, 1 warning in 0.30s =========================
```

## Green

After `model_choices.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.27s =========================
```

## Reasons

- **Tests the item.** The readiness route reads the price record at request time.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the readiness route does not read the price record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's Fable price read, pre-judged GO at 14:34) at 243444ff4 with 7.617.00's tree.
- **Judged again** by voc-eval/248 on voc-lead's train 7.617.00 (at 243444ff4, tree bdd6e0f8): train 7.617.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
