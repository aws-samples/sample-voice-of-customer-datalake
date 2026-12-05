---
item: 7.335.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to the train's landing-fixes commit (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 3a35cad73, the train with its landing fixes.

## Break

A family with no digest on the page gets no record (a redone page's earlier record is left).

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -226,7 +226,7 @@
     base = checkpoint_key(ws, table, step)
     return [{'pk': base['pk'], 'sk': f"{base['sk']}#digests#{page:06}#{name}", 'family': name,
              'count': len(counts.digests), 'digests': b''.join(bytes.fromhex(digest) for digest in counts.digests)}
-            for name, counts in families.items()]
+            for name, counts in families.items() if counts.digests]
 
 
 def unpacked(record: Mapping[str, Any]) -> list[str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py F                 [100%]
voc-datalake/lambda/shared/test/test_migration_copy.py:206: in test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
E   AssertionError: assert [('MIGRATION#...circuits', 1)] == [('MIGRATION#...ort_runs', 0)]
E     
E     Right contains one more item: ('MIGRATION#voc-aggregates#runs#digests#000007#import_runs', 0)
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_pages_digest_records_are_one_per_family_packed_and_fit_one_item
========================= 1 failed, 1 warning in 0.38s =========================
```

## Green

After `migration_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_copy.py .                 [100%]
========================= 1 passed, 1 warning in 0.34s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A pages digest records are one per family packed and fit one item.
- **Real path.** The real copy engine (`scripts/workspaces/migration_copy.py`) and its runs step over moto DynamoDB and KMS; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a family with no digest on the page gets no record (a redone page's earlier record is left)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/231 on voc-lead's train as 7.335.00 (at 3a35cad73, tree 6d50bd37), the first record of this test: the Break, Red and Green above are this run's.
