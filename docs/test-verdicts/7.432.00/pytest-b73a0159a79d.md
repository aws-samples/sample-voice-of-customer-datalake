---
item: 7.432.00
test: voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_moving_sort_keys_are_the_ones_a_workspace_has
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_moving_sort_keys_are_the_ones_a_workspace_has
```

## Break

In `voc-datalake/scripts/workspaces/migration_families.py`, `return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)` became `return tuple(Form(table, key, family, kind, personal, sk, owner, False) for key in keys)  # voc-eval3 break`. In my scratch tree at train 26's frozen sha (296ec03c9, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
index 2def8c89a..b23d12a58 100644
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -94,7 +94,7 @@
 
 def _forms(table: str, kind: str, family: str, *keys: str, personal: bool = False, sk: str | None = None,
            owner: str | None = None, names_sort_key: bool = False) -> tuple[Form, ...]:
-    return tuple(Form(table, key, family, kind, personal, sk, owner, names_sort_key) for key in keys)
+    return tuple(Form(table, key, family, kind, personal, sk, owner, False) for key in keys)  # voc-eval3 break
 
 
 #: A sort key a report may show (``Form.names_sort_key``): shaped like a setting's name as the code writes one, lower
```

## Red

```
____________ test_the_moving_sort_keys_are_the_ones_a_workspace_has ____________
<scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py:72: in test_the_moving_sort_keys_are_the_ones_a_workspace_has
    assert [(form.table, form.key, form.sk, form.kind, form.names_sort_key) for form in other] == [
E   AssertionError: assert [('voc-radar'...cker', False)] == [('voc-radar'...ocker', True)]
E     
E     At index 0 diff: ('voc-radar', 'SETTINGS#radar', None, 'blocker', False) != ('voc-radar', 'SETTINGS#radar', None, 'blocker', True)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_moving_sort_keys_are_the_ones_a_workspace_has
============================== 1 failed in 0.42s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_radar_settings_other.py::test_the_moving_sort_keys_are_the_ones_a_workspace_has
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.41s ===============================
```

## Reasons

LOCKSTEP: M1 moves exactly the sort keys shared/radar_keys.py gives a workspace; any other is the blocker. Real path: M1's own script (scripts/workspaces/migrate_default.py, its families check and report block over migration_families.py's forms) on rows as voc-radar holds them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (9 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on the helpers' own commits and patches (voc-eval3's 21:52 (12-07), 00:36 and 01:25 (12-08) lines in voc-lead.md) and run again here.
- **Re-recorded** by voc-eval3/1: train 27's frozen sha (a38210c7d): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes (7.520.00's among them) moved the digest; the test and its Break unchanged. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
