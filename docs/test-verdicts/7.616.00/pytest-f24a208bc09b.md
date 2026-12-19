---
item: 7.616.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_a_fallbacks_models_are_cut_and_scrubbed
digest: 81ee53ecbe77f51e5101030077768cd1fcde1abc9b882f2533c7b1b7beee0a79
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/author
sha: e25cf6149
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A deployment administrator can run the six judgement seats on Fable 5.2, off by default and only where the account's retention allows it; native Fable's follow-ups: the run and start dialogs grey Fab…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_a_fallbacks_models_are_cut_and_scrubbed
```



## Break

A fallback's model names are not scrubbed.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/unit_runner.py b/voc-datalake/lambda/engineering/runtime/unit_runner.py
--- a/voc-datalake/lambda/engineering/runtime/unit_runner.py
+++ b/voc-datalake/lambda/engineering/runtime/unit_runner.py
@@ -406,7 +406,7 @@
     if not (isinstance(declined, str) and declined and isinstance(to, str) and to and why in FALLBACK_WHYS
             and all(type(raw.get(key)) is int and 0 <= raw[key] < FALLBACK_LIMITS[key] for key in keys)):
         return None
-    return {'from': scrub_text(declined)[:MAX_MODEL_CHARACTERS], 'to': scrub_text(to)[:MAX_MODEL_CHARACTERS],
+    return {'from': declined[:MAX_MODEL_CHARACTERS], 'to': to[:MAX_MODEL_CHARACTERS],  # voc-eval break
             'why': why, **{key: raw[key] for key in keys}}
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py:94: in test_a_fallbacks_models_are_cut_and_scrubbed
E   AssertionError: assert 'AKIAZZZZZZZZZZZZZZZZ' not in 'model AKIAZZZZZZZZZZZZZZZZ'
E     
E     'AKIAZZZZZZZZZZZZZZZZ' is contained here:
E       model AKIAZZZZZZZZZZZZZZZZ
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py::test_a_fallbacks_models_are_cut_and_scrubbed
========================= 1 failed, 1 warning in 0.19s =========================
```

## Green

After `unit_runner.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.16s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_fallback_row.py . [100%]
========================= 1 passed, 1 warning in 0.15s =========================
```

## Reasons

- **Tests the item.** A fallbacks models are cut and scrubbed.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a fallback's model names are not scrubbed), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
