---
item: 7.307.00
test: voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects
digest: 4409a86e4b35264f0744657f7dc1a6a07f9f6f379bed09a27d722864e9b738be
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
sha: f55325f6b
tree: dae0178fbcc7b4c3f49eac9b22cf5d94697199da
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `docs` were made equal to the carry's tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1af767042, the carry's HEAD.

## Break

The report's members block names the members to be (their subs).

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_default.py b/voc-datalake/scripts/workspaces/migrate_default.py
--- a/voc-datalake/scripts/workspaces/migrate_default.py
+++ b/voc-datalake/scripts/workspaces/migrate_default.py
@@ -370,7 +370,7 @@
                + (f' (invite them before the cut-over), the first: {", ".join(naming[:FIRST_IDS])}' if naming else ''))
     return Check(0, 'members', passed, detail), members, {
         **counts, 'projects': len(projects), 'projects_naming_non_members': len(naming),
-        'first_projects': naming[:FIRST_IDS]}
+        'first_projects': naming[:FIRST_IDS], 'members': sorted(members)}
 
 
 def tokens_check(readers: Readers, max_pages: int, members: frozenset[str] | None, now: datetime
```

## Red

```
_ test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py:356: in test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects
    assert all(sub not in written for sub in subs)
E   assert False
E    +  where False = all(<generator object test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects.<locals>.<genexpr> at 0xf5c52aa3b5a0>)
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects
============================== 1 failed in 0.44s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_default_script.py::test_no_sub_reaches_the_report_or_the_summary_whatever_the_people_tokens_and_projects
============================== 1 passed in 0.40s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **Tests the item.** No sub reaches the report or the summary whatever the people tokens and projects.
- **Real path.** The real dry run (`scripts/workspaces/migrate_default.py`) and its readers (`migration_families.py`, `migration_quiet.py`, `migration_people.py`) called directly, over moto tables, stubbed clients and the repository's own files; nothing of the rule under test mocked.
- **Not a tautology.** The expected verdicts, counts, kinds and texts are the test's literals and the design's, not values computed by the code under test.
- **Fails on the break.** With the break (the report's members block names the members to be (their subs)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/226 on voc-lead's carry of voc-mp-d's M1b-2 and M1b-3 as 7.307.00 (at 1af767042, tree 18d7918d), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree dae0178f at f55325f6b (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
