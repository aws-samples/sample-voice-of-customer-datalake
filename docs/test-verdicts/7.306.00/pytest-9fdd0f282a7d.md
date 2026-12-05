---
item: 7.306.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_logical_id_is_matched_exactly_never_by_its_start[FeedbackTable1A2B3C4DX-False]
digest: 384298d042b92596ea0cce417e4ce7b9c0b01136a73869dcb11a65aaeddb32b9
verdict: ACCEPT
evaluator: voc-eval/226
author: voc-mp-d/author
sha: 1af767042
tree: 18d7918d38b858299ac6e158f9285b1c31f65f2b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Slice 3h-M1b-2 of the migration into default: the dry run's families placed by every form the code writes (a sweep holds the forms to the writers), the deployment's quiet judged by every kind of work read from its own table and re-read before quiet is judged (each reading bounded by its cap, never quiet on an old zero), the schedules and state machines named as the stacks name them, the raw and import buckets' prefixes counted by their kinds, and the report a new file its operator alone can read.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_logical_id_is_matched_exactly_never_by_its_start[FeedbackTable1A2B3C4DX-False]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migrate_default.py` line 574, one condition changed: `return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is not None` becomes `return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is None`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -571,7 +571,7 @@
 def is_logical(found: object, logical: str) -> bool:
     """Whether a resource's logical id is ``logical``'s as CDK makes it for a construct on its stack: the construct's
     id and CloudFormation's eight-character hash, exactly (``FeedbackTable1A2B3C4D``; never ``FeedbackTableOld…``)."""
-    return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is not None
+    return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is None
 
 
 def _resource(resources: Iterable[Mapping[str, Any]], kind: str, logical: str) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py F         [100%]
voc-datalake/lambda/shared/test/test_migrate_default_script.py:209: in test_a_logical_id_is_matched_exactly_never_by_its_start
E   AssertionError: assert True is False
E    +  where True = <function is_logical at 0xee9e7e5a9fe0>('FeedbackTable1A2B3C4DX', 'FeedbackTable')
E    +    where <function is_logical at 0xee9e7e5a9fe0> = <module 'migrate_default' from '<scratch>/voc-datalake/scripts/workspaces/migrate_default.py'>.is_logical
FAILED voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_a_logical_id_is_matched_exactly_never_by_its_start[FeedbackTable1A2B3C4DX-False]
========================= 1 failed, 1 warning in 0.56s =========================
```

## Green

After `migrate_default.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_default_script.py .         [100%]
========================= 1 passed, 1 warning in 0.50s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A logical id is matched exactly never by its start.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migrate_default.py` line 574, one condition changed: `return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is not None` becomes `return re.fullmatch(rf'{re.escape(logical)}[0-9A-F]{{8}}', str(found)) is None`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.306.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
