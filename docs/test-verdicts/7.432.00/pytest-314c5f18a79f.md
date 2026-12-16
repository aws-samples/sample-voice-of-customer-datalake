---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
digest: 30b1f53361987f98f2874fbb0d1e74590ce366d2f5fed6df7d330e2fa17e3e23
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-k
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M1's refusal on Radar's settings rows other than its own names their sort keys.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
```

## Break

In `voc-datalake/scripts/workspaces/migrate_default.py`, `f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data{_sort_keys_shown(entry)})'` became `f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)'  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
index 2553a4f2e..470ce8bd6 100644
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -832,7 +832,7 @@
     placed = ('every row placed' if not unplaced else 'forms no family claims: ' + ', '.join(
         f"{name.split(':', 2)[1]} {name.split(':', 2)[2]} ({entry.rows} rows)" for name, entry in unplaced.items()))
     forms = ('none' if not blocked else 'rows of families with no workspace form or no M2 step yet: ' + ', '.join(
-        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data{_sort_keys_shown(entry)})'
+        f'{name} ({entry.rows} rows, {entry.personal} may hold a person\'s data)'  # voc-eval3 break
         for name, entry in blocked.items()))
     return [Check(0, 'families_placed', not unplaced, placed),
             Check(2, 'families_have_workspace_forms', not blocked, forms)]
```

## Red

```
___________________ test_the_refusal_names_a_plain_sort_key ____________________
<scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:37: in test_the_refusal_names_a_plain_sort_key
    assert check.detail.endswith("radar_settings_other (2 rows, 0 may hold a person's data; sort keys: legacy, "
E   assert False
E    +  where False = <built-in method endswith of str object at 0xff068e133870>("radar_settings_other (2 rows, 0 may hold a person's data; sort keys: legacy, legacy_2)")
E    +    where <built-in method endswith of str object at 0xff068e133870> = "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)".endswith
E    +      where "rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)" = Check(precondition=2, name='families_have_workspace_forms', passed=False, detail="rows of families with no workspace form or no M2 step yet: radar_settings_other (2 rows, 0 may hold a person's data)").detail
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
============================== 1 failed in 0.49s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_refusal_names_a_plain_sort_key
============================== 1 passed in 0.46s ===============================
```

```
============================== 1 passed in 0.68s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

`test_the_refusal_names_a_plain_sort_key`: as its name says. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (8 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
