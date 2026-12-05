---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
digest: f7cc98833fcaf5053423153132a1ef1a16280fe2ca6250cf91ea5646a5188fec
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

Slice 3h-M1b-3, M1's last part: the dry run reads the people (default's members to be from the pool's admins and users, refusing with no enabled admin or an account in neither group owning rows), the tokens and grants, the review links and forms (refusing on an enabled form the public routes cannot route), the webhook senders and the freeze's estimate, each reading not made refusing, and the report and output naming counts and ids only, never a sub.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_people.py` line 342, one condition changed: `return None if points is None else int(sum(float(point.get('Sum', 0)) for point in points)` becomes `return None if not points is None else int(sum(float(point.get('Sum', 0)) for point in poi`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -339,7 +339,7 @@
         Dimensions=[{'Name': 'service', 'Value': WEBHOOK_SERVICE.format(plugin=plugin)}],
         StartTime=now - timedelta(days=WEBHOOK_DAYS), EndTime=now, Period=DAY_SECONDS, Statistics=['Sum'])
     points = response.get('Datapoints')
-    return None if points is None else int(sum(float(point.get('Sum', 0)) for point in points))
+    return None if not points is None else int(sum(float(point.get('Sum', 0)) for point in points))
 
 
 def webhooks_verdict(found: Mapping[str, int | None]) -> tuple[bool, str]:
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:684: in test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
E   AssertionError: assert None == 7
E    +  where None = <function deliveries at 0xea503f0556f0>(<MagicMock id='257630376734944'>, 'github_issues', datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function deliveries at 0xea503f0556f0> = <module 'migration_people' from '<scratch>/voc-datalake/scripts/workspaces/migration_people.py'>.deliveries
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A plugins deliveries are its metric summed over thirty days.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 342, one condition changed: `return None if points is None else int(sum(float(point.get('Sum', 0)) for point in points)` becomes `return None if not points is None else int(sum(float(point.get('Sum', 0)) for point in poi`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
