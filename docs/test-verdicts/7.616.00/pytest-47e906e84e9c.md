---
item: 7.616.00
test: voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_model_fallback_is_one_harness_item_of_its_own_kind_with_its_why
digest: 768d88c0cfbc77e7a07b95fbf43d100a51d478a3e6f5a24dfdf196aba1a2c1aa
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_model_fallback_is_one_harness_item_of_its_own_kind_with_its_why
```



## Break

The thread shows no fallback item.

```diff
diff --git a/voc-datalake/lambda/engineering/views_thread.py b/voc-datalake/lambda/engineering/views_thread.py
--- a/voc-datalake/lambda/engineering/views_thread.py
+++ b/voc-datalake/lambda/engineering/views_thread.py
@@ -444,7 +444,7 @@
         if kind == 'end':
             return [thread_item(ref=ref, at=at, kind='end', sender=HARNESS, text=f'Session ended: {data.get("ending", "")}')]
         if kind == 'model_fallback':
-            return [thread_item(ref=ref, at=at, kind='fallback', sender=HARNESS, text=display(fallback_text(data)))]
+            return []  # voc-eval break
         if kind == 'steer':   # (the steering the harness rendered for the model: relayed by the orchestrator)
             return [thread_item(ref=ref, at=at, kind='steer', sender={'kind': 'conductor', 'id': str(data.get('by', ''))},
                                 text=display(str(data.get('text', ''))))]
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py F              [100%]
voc-datalake/lambda/engineering/test/test_views_thread.py:136: in test_a_model_fallback_is_one_harness_item_of_its_own_kind_with_its_why
E   AssertionError: assert [] == [('fallback',...arness'}, '')]
E     
E     Right contains 2 more items, first extra item: ('fallback', {'kind': 'system', 'id': 'harness'}, '')
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_model_fallback_is_one_harness_item_of_its_own_kind_with_its_why
========================= 1 failed, 1 warning in 0.32s =========================
```

## Green

After `views_thread.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py .              [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py .              [100%]
========================= 1 passed, 1 warning in 0.28s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py .              [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A model fallback is one harness item of its own kind with its why.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the thread shows no fallback item), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
