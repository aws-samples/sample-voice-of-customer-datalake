---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_runs_refusal_writes_nothing_at_all
digest: eb3edc721c41447974949dcc17363c839891044d50cc0778733018cc5b6a576f
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_runs_refusal_writes_nothing_at_all
```



## Break

The opening names a standing freeze no_default.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -122,7 +122,7 @@
     frozen = store.frozen()
     ws = None if frozen else store.default_holder()
     status = (store.meta(ws) or {}).get('status') if ws is not None else None
-    reason = (FROZEN if frozen else NO_DEFAULT if ws is None
+    reason = (NO_DEFAULT if frozen else NO_DEFAULT if ws is None  # voc-eval break
               else None if status == 'migrating' else DEFAULT_NOT_MIGRATING)
     return {'reason': reason or NO_DEFAULT} if reason is not None or ws is None else ws
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:177: in test_a_dry_runs_refusal_writes_nothing_at_all
E   AssertionError: assert ('refused', '...ault', [], []) == ('refused', 'frozen', [], [])
E     
E     At index 1 diff: 'no_default' != 'frozen'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_a_dry_runs_refusal_writes_nothing_at_all
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

## Reasons

- **Tests the item.** A dry runs refusal writes nothing at all.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the opening names a standing freeze no_default), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
