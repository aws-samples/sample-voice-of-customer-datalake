---
item: 7.612.00
test: voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_records_or_tombstones_it_cannot_read_are_named_by_their_type[RecordMissing]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_records_or_tombstones_it_cannot_read_are_named_by_their_type[RecordMissing]'
```



## Break

A count fault is reported as refused.

```diff
diff --git a/voc-datalake/scripts/workspaces/erase_gone_copies.py b/voc-datalake/scripts/workspaces/erase_gone_copies.py
--- a/voc-datalake/scripts/workspaces/erase_gone_copies.py
+++ b/voc-datalake/scripts/workspaces/erase_gone_copies.py
@@ -166,7 +166,7 @@
     except (ClientError, BotoCoreError) as error:
         return report(m1.ERROR, error_code=m1.s0.error_code(error), delta=delta)
     except (gone_copies.RecordMissing, gone_labels.TombstonesUnreadable, gone_labels.SourceRunsTooMany) as error:
-        return report(m1.ERROR, error_code=type(error).__name__, delta=delta)
+        return report(m1.REFUSED, error_code=type(error).__name__, delta=delta)  # voc-eval break
     try:
         store.invoke(function, {'mode': gone_copies.MODE, 'workspace_id': ws, 'delta': delta, 'job_id': job_id})
     except (ClientError, BotoCoreError) as error:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py F       [100%]
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py:185: in test_records_or_tombstones_it_cannot_read_are_named_by_their_type
E   AssertionError: assert ('refused', 'RecordMissing') == ('error', 'RecordMissing')
E     
E     At index 0 diff: 'refused' != 'error'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py::test_records_or_tombstones_it_cannot_read_are_named_by_their_type[RecordMissing]
========================= 1 failed, 1 warning in 0.47s =========================
```

## Green

After `erase_gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.44s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_erase_gone_copies_script.py .       [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

## Reasons

- **Tests the item.** Records or tombstones it cannot read are named by their type.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a count fault is reported as refused), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
