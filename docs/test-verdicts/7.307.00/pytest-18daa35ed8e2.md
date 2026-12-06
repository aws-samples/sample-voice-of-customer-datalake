---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False]
digest: 1a695ef67090180435fcf8bffb7cf2fab57cbdf2cdee0bf7a5e25e7bb9fa42fb
verdict: ACCEPT
evaluator: voc-eval3/1
author: voc-mp-d/author
sha: f7af9095dcfea897c690ac27b7a7d72b712d6a08
tree: 6ec8e31ed274884e8345cae6bdb1d0e40d8efa92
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

In `migration_people.py` line 280, one condition changed: `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None and is_activ` becomes `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None or is_active`.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_people.py b/voc-datalake/scripts/workspaces/migration_people.py
--- a/voc-datalake/scripts/workspaces/migration_people.py
+++ b/voc-datalake/scripts/workspaces/migration_people.py
@@ -277,7 +277,7 @@
     """The deployment's own links (shared/review_share_audience.py ``routing_of``: a row naming no workspace) still
     live (``is_active``): each needs its route at M3."""
     epoch = int(now.timestamp())
-    return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None and is_active(own, epoch))
+    return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None or is_active(own, epoch))
 
 
 def form_rows(aggregates: Any, max_pages: int) -> list[tuple[str, bool]]:
```

## Red

The recorded break replayed on this tree; the test red at its own assertion:

```
__ test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False] ___
voc-datalake/lambda/shared/test/test_migration_people_script.py:490: in test_a_link_is_counted_only_when_the_deployments_own_and_live
    assert people.live_links([{'pk': f'DOCSHARE#{SHARE}', **row}], NOW) == int(live)
E   AssertionError: assert 1 == 0
E    +  where 1 = <function live_links at 0xfff1c4ba47d0>([{'pk': 'DOCSHARE#shr_0123456789abcdef0123456789abcdef', 'expires_at_epoch': 1796385600}], datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function live_links at 0xfff1c4ba47d0> = <module 'migration_people' from '<scratch>/voc-datalake/scripts/workspaces/migration_people.py'>.live_links
E    +  and   0 = int(False)
=========================== short test summary info ============================
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False]
============================== 1 failed in 0.37s ===============================
```

## Green

Three runs after restoring (`cmp` equal), one at a time.

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.32s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.33s ===============================
```

```
============================= test session starts ==============================
platform linux -- Python 3.15.2, pytest-9.2.0, pluggy-1.7.0
rootdir: <scratch>/voc-datalake
configfile: pytest.ini
plugins: hypothesis-6.135.0, time-machine-3.6.0, platformdirs-4.14.9, xdist-3.8.0, mock-3.17.0, cov-7.1.0
collected 1 item

voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]

============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** A link is counted only when the deployments own and live.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 280, one condition changed: `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None and is_activ` becomes `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None or is_active`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 7's frozen f7af9095d (voc-mp-g's S7 series, 7.351.00 to 7.359.00, and its landing fixes moved this test's digest): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
