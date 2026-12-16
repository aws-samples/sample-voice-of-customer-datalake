---
item: 7.430.00
test: voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
digest: f7d10d54c5543805b7e3e403f15f7273c4cd3bba87f11375dbb6edaedfd59a0e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-c/author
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

3h-M2's three new copy steps (7.427.00-7.429.00) held to voc-eval3's reading (2026-12-07 20:09) and to their first full validate: the board refuses a row whose project default does not hold, the agen…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
```

## Break

(Refitted to the code as it is now, the same rule: the break's own changed lines alone, on the code as this train left it (only their context moved).) In `voc-datalake/scripts/workspaces/migration_copy.py`, `if not cls.of:` became `if False:  # voc-eval3 break`. In my scratch tree at train 25's frozen sha (f260f3b6c, voc-mp-work's HEAD, nothing staged); restored and checked byte for byte.

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_copy.py b/voc-datalake/scripts/workspaces/migration_copy.py
index 10436ed05..a76698a6b 100644
--- a/voc-datalake/scripts/workspaces/migration_copy.py
+++ b/voc-datalake/scripts/workspaces/migration_copy.py
@@ -372,7 +372,7 @@
 
     def __init_subclass__(cls, **kwargs: Any) -> None:
         super().__init_subclass__(**kwargs)
-        if not cls.of:
+        if False:  # voc-eval3 break
             raise TypeError(f'{cls.__qualname__} names no family (of)')
 
     def __init__(self, reason: str, row: Mapping[str, str] | None = None) -> None:
```

## Red

```
_ test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition _
<scratch>/voc-datalake/lambda/shared/test/test_migration_copy.py:277: in test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
    with pytest.raises(TypeError, match='names no family'):
         ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   Failed: DID NOT RAISE TypeError
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
============================== 1 failed in 1.01s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy.py::test_a_familys_refusal_names_its_family_and_reason_and_one_naming_none_fails_at_its_definition
============================== 1 passed in 1.57s ===============================
```

```
============================== 1 passed in 0.42s ===============================
```

```
============================== 1 passed in 0.95s ===============================
```

## Reasons

``FamilyRefused``: a rules module's ``Refused`` gives its reason only, the family from ``of``; a subclass that forgets ``of`` is a TypeError where it is defined, never a refusal of the family ``''``. Real path: the migration's own script (scripts/workspaces/migrate_copy.py, its step and guard) over moto's tables and buckets, the deployment's rows and objects seeded as the stores write them; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Pre-judged on voc-mp-c's own commits (voc-eval3's 20:47 and 21:52 lines in voc-lead.md, 12-07) and run again here.
- **Re-recorded** by voc-eval3/1: train 26's frozen sha (296ec03c9): the entry moved with the train's edits to the copy engine, M1's families and the files its test reads; the verdict's own break replayed The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 38's freeze (ecf475a6b, voc-lead's CodeQL fix staged: tree 4bba21ee): train 38's test changes moved the digest; the test unchanged, its Break refitted (the same changed lines; their context moved). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval3/1's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
