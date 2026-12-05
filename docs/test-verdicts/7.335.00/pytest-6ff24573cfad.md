---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint
digest: 7c5ce49f800e3b49a9683ee9c0065846561822ef8692885a7392cb379fa774e4
verdict: ACCEPT
evaluator: voc-eval/231
author: voc-mp-d/author
sha: 3a35cad73
tree: 6d50bd377617f86a683cd066d7f8637b37b34377
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M2d of the migration into default: the copy's engine and its first family copy: each row under default's keys (voc-aggregates' `pk` and `metric_type`), a different item at default's key stopping its family, a page's keyed digests written before its checkpoint, a walk cut by its page cap resuming there.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

In `migration_copy.py` line 193, one condition changed: `'pages': pages, 'release': release, 'at': at, 'done': cursor is None,` becomes `'pages': pages, 'release': release, 'at': at, 'done': cursor is not None,`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -190,7 +190,7 @@
     ended: then ``done``), the release, when. No operator: who ran it is in the deployment's run record
     (``MIGRATION#runs``), never on default's rows. Secret (the cursor holds item keys)."""
     return {**checkpoint_key(ws, table, step), 'families': {name: counts.as_row() for name, counts in families.items()},
-            'pages': pages, 'release': release, 'at': at, 'done': cursor is None,
+            'pages': pages, 'release': release, 'at': at, 'done': cursor is not None,
             **({'cursor': dict(cursor)} if cursor else {})}
 
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py F              [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py:134: in test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint
E   assert 2 > 2
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_runs.py::test_a_walk_cut_by_its_page_cap_resumes_from_its_checkpoint
========================= 1 failed, 1 warning in 0.83s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.90s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.93s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_runs.py .              [100%]
========================= 1 passed, 1 warning in 0.88s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A walk cut by its page cap resumes from its checkpoint.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_copy.py` line 193, one condition changed: `'pages': pages, 'release': release, 'at': at, 'done': cursor is None,` becomes `'pages': pages, 'release': release, 'at': at, 'done': cursor is not None,`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
