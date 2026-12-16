---
item: 7.346.00
test: voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
digest: fc2ee2431b9a122c42ff8ede0c2d4798e781541478d4b7d58ded45c78e79585f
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

3h-M2 #5 and #6: the migration's copy into default of a person's objectives (`USERCTX#{sub}` / `config` only; their preferences stay the deployment's) and of the participants (people, address guards, lists and memberships, their listing index rewritten), each partition listed in its store's own index before its rows (the listing-row hook), and a row the index cannot take refusing the step before any write; a project's links are left for the projects' copy.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]'
```

## Break

A person's preferences move with their objectives: `Form.matches` in `migration_families.py` ignores the sort key for the `user_contexts` form, which then outranks `person_preferences` on every `USERCTX#` row, as if the form had no `sk='config'`. In my scratch tree at train 4's frozen sha (4346cfeed, voc-mp-work's HEAD); restored and checked byte for byte. (Made in the code that reads the forms, not in the `*_forms(...)` line itself: the gate's diff reader takes a line starting with `*` for a comment line and refused that break as comments only.)

```diff
diff --git a/voc-datalake/scripts/workspaces/migration_families.py b/voc-datalake/scripts/workspaces/migration_families.py
--- a/voc-datalake/scripts/workspaces/migration_families.py
+++ b/voc-datalake/scripts/workspaces/migration_families.py
@@ -83,7 +83,7 @@
     names_sort_key: bool = False
 
     def matches(self, pk: str, sk: str = '') -> bool:
-        return _matches(self.key, pk) and (self.sk is None or _matches(self.sk, sk))
+        return _matches(self.key, pk) and (self.sk is None or self.family == 'user_contexts' or _matches(self.sk, sk))
 
     def specificity(self) -> tuple[int, bool]:
         """The longest partition form first, then one that names its sort key (two sort key forms of one partition
```

## Red

```
_ test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept] _
<scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py:89: in test_only_a_persons_objectives_move_their_preferences_stay
    assert (form.family, form.kind) == (family, kind)
E   AssertionError: assert ('user_contexts', 'moves') == ('person_preferences', 'kept')
E     
E     At index 0 diff: 'user_contexts' != 'person_preferences'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_copy_listings.py::test_only_a_persons_objectives_move_their_preferences_stay[onboarding-person_preferences-kept]
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.62s ===============================
```

## Reasons

The families' map keeps a person's onboarding preferences (`person_preferences`, kept). Red when the objectives form takes every sort key.
- **Re-recorded** by voc-eval3/1: Re-recorded at train 14's frozen 98abe1c11 (voc-mp-d's M2g1 fix moved the shared migration test helpers, so this test's digest moved): the verdict's own break replayed on today's code, red at its assertion, restored and compared, green 3/3. The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 18 (at a2c912d05) as 7.346.00, for its own evaluator (voc-eval3), at our second split of its moved entries: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 25 (at f260f3b6c) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval/248 on voc-lead's train 26 (at 296ec03c9) as 7.346.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.346.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree 25d6973d at dd2bfd2a0 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold. The earlier verdict was voc-eval/248's; judged again on voc-lead's split of train 62's records (12-15 22:32), which gave voc-eval2 the entries train 62 alone moved.
