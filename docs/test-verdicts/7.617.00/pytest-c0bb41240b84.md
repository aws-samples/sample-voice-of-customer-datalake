---
item: 7.617.00
test: voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_raised_cache_part_alone_passes_saying_the_caps_are_unchanged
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

A workspace's product agents run in it, each run reading its own workspace and acting as its owner, woken by a registry of the workspaces with an agent on. Fable 5.2's price is read from the AWS Pric…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_raised_cache_part_alone_passes_saying_the_caps_are_unchanged
```



## Break

A raised cache part alone warns.

```diff
diff --git a/voc-datalake/lambda/engineering/readiness.py b/voc-datalake/lambda/engineering/readiness.py
--- a/voc-datalake/lambda/engineering/readiness.py
+++ b/voc-datalake/lambda/engineering/readiness.py
@@ -1248,7 +1248,7 @@
                            for name, part_said in _PART_SAID if name in above)
         said = (f"Fable 5.2's Price List price in {read.region} (published {read.published}) is above the release's "
                 f'default, so the runtime prices Fable 5.2 at it: {raised} USD per million tokens.')
-        if not any(name in above for name in _COUNTED_PARTS):
+        if False:  # voc-eval break
             # (a cache part alone: the caps are unchanged, so it is said in the pass, never a warning: ruling 2)
             return Check('fable_price', 'pass', f'{said} {CACHE_ALONE_SAID}', '', MODELS_DOCS)
         return Check('fable_price', 'warn', f"{said} Runs on Fable 5.2 reach their cost cap, their flow's budget "
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py F     [100%]
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py:113: in test_a_raised_cache_part_alone_passes_saying_the_caps_are_unchanged
E   AssertionError: assert ('warn', 'Not... list price.') == ('pass', '')
E     
E     At index 0 diff: 'warn' != 'pass'
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_readiness_fable_price.py::test_a_raised_cache_part_alone_passes_saying_the_caps_are_unchanged
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `readiness.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_readiness_fable_price.py .     [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

## Reasons

- **Tests the item.** A raised cache part alone passes saying the caps are unchanged.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a raised cache part alone warns), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.617.00's (voc-mp-e's price-read follow-up, 12-19 21:24) at 243444ff4 with 7.617.00's tree.
