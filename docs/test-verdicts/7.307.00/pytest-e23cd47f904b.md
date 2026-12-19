---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
digest: ed161ca45ccb021ee47338db3b3dba9246169878f27b58ad1d6d615b07b0b76e
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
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
@@ -396,7 +396,7 @@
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
voc-datalake/lambda/shared/test/test_migration_people_script.py:688: in test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
E   AssertionError: assert None == 7
E    +  where None = <function deliveries at 0xfb36ec193ed0>(<MagicMock id='276213307690016'>, 'github_issues', datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function deliveries at 0xfb36ec193ed0> = <module 'migration_people' from 'voc-datalake/scripts/workspaces/migration_people.py'>.deliveries
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_plugins_deliveries_are_its_metric_summed_over_thirty_days
========================= 1 failed, 1 warning in 0.42s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.37s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

## Reasons

- **Tests the item.** A plugins deliveries are its metric summed over thirty days.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 342, one condition changed: `return None if points is None else int(sum(float(point.get('Sum', 0)) for point in points)` becomes `return None if not points is None else int(sum(float(point.get('Sum', 0)) for point in poi`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: train 19's frozen sha (c9289346d): the entry moved with 7.418.01's or 7.419.00's edits to its test file; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 7.616.00 (at e25cf6149, tree c3c8540f), for its own evaluator, voc-eval3: train 7.616.00 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own change (with only the context that places it once in today's file); the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
