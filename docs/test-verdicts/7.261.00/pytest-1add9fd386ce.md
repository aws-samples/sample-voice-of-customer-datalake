---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_another_roles_opening_lists_none
digest: 41f5d6616b4e9dcf9f1783df3edbef9f478017bc1e2f297cabee643ee3784440
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A mapper's claim that the repository has no CI file is checked against the repository (its top-level CI files and CI folders, listed by themselves past a full listing; the walk never following a link or `.git`), and refused while it holds one unless the note cites it or speaks of its shard; a path under a top-level dot-folder such as `.github/` is repository-level evidence a mapper is shown and the run's end keeps as the citing package's; a mapper's sparse checkout holds the top-level CI folders beside its shard (within the sparse-paths bound), and the supervisor boots it so.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_another_roles_opening_lists_none
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4bd8925fe, the carry's base.

## Break

Every role's opening lists the repository-level files, not only a mapper's.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -419,8 +419,6 @@
 def mapper_parts(context: Built) -> list[str]:
     """(the Mac's b- check of 7.229.00) A mapper's opening names the repository-level files its shard does not hold, so
     a claim that something does not exist can be checked against the repository, not one shard (``absence_problems``)."""
-    if context.role != 'mapper':
-        return []
     files = repository_files(context.workspace.list)
     return ['', ("The repository's own files (CI, tooling, build: shared by every package; read one if a claim needs "
                  "it; a claim that something does not exist says 'in this shard' unless this list shows the repository has "
```

## Red

```
____________________ test_another_roles_opening_lists_none _____________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py:126: in test_another_roles_opening_lists_none
    assert WORKFLOW not in opening(w.session)
E   AssertionError: assert '.github/workflows/test.yml' not in 'Task task-1...6edb562f8>>>'
E     
E     '.github/workflows/test.yml' is contained here:
E       b562f8>>>
E       .github/workflows/test.yml
E       pyproject.toml
E       <<<END DATA repository-files c4a904c6edb562f8>>>
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_another_roles_opening_lists_none
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_another_roles_opening_lists_none
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

## Reasons

- **Tests the item.** Another roles opening lists none.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (every role's opening lists the repository-level files, not only a mapper's), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.261.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
