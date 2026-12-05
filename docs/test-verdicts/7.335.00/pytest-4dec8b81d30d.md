---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_the_tables_partition_attributes_move_under_defaults_prefix_and_nothing_else
digest: 96f8fb51a453d7165adeb2961456854ea768df00526050b21d7234deb8802123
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy.py::test_the_tables_partition_attributes_move_under_defaults_prefix_and_nothing_else
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

voc-aggregates' `metric_type` (its index's partition key) is copied as it is, not under default's prefix.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -49,7 +49,7 @@
 #: Each walked table's partition attributes, the ones the copy rewrites (shared/ws_repo.py ``PARTITION_ATTRIBUTES``
 #: holds every table's at once: ``source`` is voc-watermarks' key and voc-aggregates' data). A table not listed is
 #: not copied yet (its slice lists it).
-TABLE_PARTITION_ATTRIBUTES: Final[Mapping[str, tuple[str, ...]]] = {'voc-aggregates': ('pk', 'metric_type')}
+TABLE_PARTITION_ATTRIBUTES: Final[Mapping[str, tuple[str, ...]]] = {'voc-aggregates': ('pk',)}
 #: The checkpoint row's sort key in default's control partition: ``MIGRATION#{table}#{step}``.
 CHECKPOINT_PREFIX: Final = 'MIGRATION#'
 #: The items one Scan page reads at most (``Limit``), so one page's digests of a family fit one record: 5,000 x 32
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_copy.py:43: in test_the_tables_partition_attributes_move_under_defaults_prefix_and_nothing_else
E   AssertionError: assert ('WS#ws_01JC3...N#2026-12-01') == ('WS#ws_01JC3...N#2026-12-01')
E     
E     At index 1 diff: 'runs' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#runs'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_copy.py::test_the_tables_partition_attributes_move_under_defaults_prefix_and_nothing_else
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The tables partition attributes move under defaults prefix and nothing else.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (voc-aggregates' `metric_type` (its index's partition key) is copied as it is, not under default's prefix), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
