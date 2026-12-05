---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False]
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

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py F        [100%]
voc-datalake/lambda/shared/test/test_migration_people_script.py:490: in test_a_link_is_counted_only_when_the_deployments_own_and_live
E   AssertionError: assert 1 == 0
E    +  where 1 = <function live_links at 0xec1dd86f5220>([{'pk': 'DOCSHARE#shr_0123456789abcdef0123456789abcdef', 'expires_at_epoch': 1796385600}], datetime.datetime(2026, 12, 4, 12, 0, tzinfo=datetime.timezone.utc))
E    +    where <function live_links at 0xec1dd86f5220> = <module 'migration_people' from '<scratch>/voc-datalake/scripts/workspaces/migration_people.py'>.live_links
E    +  and   0 = int(False)
FAILED voc-datalake/lambda/shared/test/test_migration_people_script.py::test_a_link_is_counted_only_when_the_deployments_own_and_live[row1-False]
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `migration_people.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migration_people_script.py .        [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A link is counted only when the deployments own and live.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (in `migration_people.py` line 280, one condition changed: `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None and is_activ` becomes `return sum(1 for row in rows if (own := routing_of(dict(row))[0]) is not None or is_active`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
