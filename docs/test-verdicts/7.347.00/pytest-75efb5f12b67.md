---
item: 7.347.00
test: voc-datalake/lambda/shared/test/test_source_profiles_workspace.py::test_what_a_workspace_profile_cannot_set[a-radar-brand]
digest: a2c30506f4b792ae8c2172a18918af99d18d557343ade39d1ddf060f83973f13
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's brand claims in a workspace, R3b, the last slice: a workspace's source profile's Radar refusal says what is true now, and a workspace job's Radar walk reads only its owner list's RADAR# rows.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_source_profiles_workspace.py::test_what_a_workspace_profile_cannot_set[a-radar-brand]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 4's tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4346cfeed, train 4's frozen tip.

## Break

A workspace profile's Radar brand is refused with the old reason (a workspace's Radar takes no reviews yet), not where to name the brand instead.

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -341,7 +341,7 @@
                 if kind == 'retention':
                     return (f"{what}: retention windows are the platform's retention defaults and apply to every "
                             f"workspace's items, so a workspace profile cannot set {field} (leave it empty)")
-                return (f"{what}: a workspace's source profiles name no Radar brand; name it on the scraper, app "
+                return (f"{what}: a workspace's Radar takes no reviews yet; name it on the scraper, app "
                         f"connector, review page or upload instead (one of the workspace's own Radar brands), so a "
                         f"workspace profile cannot set {field}")
     return None
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profiles_workspace.py F      [100%]
voc-datalake/lambda/shared/test/test_source_profiles_workspace.py:137: in test_what_a_workspace_profile_cannot_set
E   assert False
E    +  where False = <built-in method startswith of str object at 0xe00bbf8ef330>('Source "radar_example": a workspace\'s source profiles name no Radar brand; name it on the scraper')
E    +    where <built-in method startswith of str object at 0xe00bbf8ef330> = 'Source "radar_example": a workspace\'s Radar takes no reviews yet; name it on the scraper, app connector, review page or upload instead (one of the workspace\'s own Radar brands), so a workspace profile cannot set radar_brand'.startswith
FAILED voc-datalake/lambda/shared/test/test_source_profiles_workspace.py::test_what_a_workspace_profile_cannot_set[a-radar-brand]
========================= 1 failed, 1 warning in 0.39s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profiles_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profiles_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.36s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profiles_workspace.py .      [100%]
========================= 1 passed, 1 warning in 0.35s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** What a workspace profile cannot set.
- **Real path.** The real migration scripts (`scripts/workspaces/migrate_copy.py`, `migration_copy.py`, `migration_families.py`), `shared/migration_lock.py`, `shared/platform_workspaces.py` and voc-retention (`jobs/retention`) over moto tables, Cognito stubbed; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, keys and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (a workspace profile's Radar brand is refused with the old reason (a workspace's Radar takes no reviews yet), not where to name the brand instead), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/233 on voc-lead's train 4 as 7.347.00 (at 4346cfeed, tree 4034be68), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.347.00, as (A): train 47's carry of this entry was reverted with its support-change record (an audit pick could not be red at its own assertion without a test change), so the entry, whose digest M3-2's conftest moved, is replayed. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
