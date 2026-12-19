---
item: 7.616.00
test: voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_retention_fallbacks_long_detail_is_cut_at_300_so_its_fix_stays_in_the_line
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_retention_fallbacks_long_detail_is_cut_at_300_so_its_fix_stays_in_the_line
```



## Break

The retention detail is not cut.

```diff
diff --git a/voc-datalake/lambda/engineering/views_thread.py b/voc-datalake/lambda/engineering/views_thread.py
--- a/voc-datalake/lambda/engineering/views_thread.py
+++ b/voc-datalake/lambda/engineering/views_thread.py
@@ -117,7 +117,6 @@
           f'on {declined} again.')
     if event.get('why') == FALLBACK_RETENTION:
         detail = display(str(event.get('detail', '')))   # (redacted first: a cut never leaves part of a secret)
-        detail = detail if len(detail) <= MAX_FALLBACK_DETAIL else f'{detail[:MAX_FALLBACK_DETAIL - 1]}…'
         said = f'Bedrock refused {declined} at {at} for the account\'s data retention, {on}'
         return ' '.join(part for part in (said, detail, str(event.get('fix', ''))) if part)
     return f'{declined} declined this task at {at} (stop reason {event.get("stop_reason", "")}), {on}'
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py F              [100%]
voc-datalake/lambda/engineering/test/test_views_thread.py:160: in test_a_retention_fallbacks_long_detail_is_cut_at_300_so_its_fix_stays_in_the_line
E   AssertionError: assert 'Bedrock refu...ddddddddddddd' == 'Bedrock refu... full deploy.'
E     
E     Skipping 560 identical leading characters in diff, use -v to show
E     - dddddddddd… Run your usual full deploy.
E     + dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/test/test_views_thread.py::test_a_retention_fallbacks_long_detail_is_cut_at_300_so_its_fix_stays_in_the_line
========================= 1 failed, 1 warning in 0.33s =========================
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
========================= 1 passed, 1 warning in 0.29s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/test/test_views_thread.py .              [100%]
========================= 1 passed, 1 warning in 0.29s =========================
```

## Reasons

- **Tests the item.** A retention fallbacks long detail is cut at 300 so its fix stays in the line.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the retention detail is not cut), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 as 7.616.00's (pre-judged GO: voc-mp-e's five at 00:57, 393e9435e at 02:51; voc-mp-d's P3-1 at 22:28 and the document check at 01:56 and 02:23) at e25cf6149 with 7.616.00 in the tree.
