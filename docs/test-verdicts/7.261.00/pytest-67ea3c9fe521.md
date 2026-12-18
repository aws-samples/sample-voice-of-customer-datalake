---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4bd8925fe, the carry's base.

## Break

The repository files are listed without the CI files first (a full listing can hide them).

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
--- a/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
+++ b/voc-datalake/lambda/engineering/runtime/harness/role_tools.py
@@ -352,7 +352,7 @@
     breadth first, walked ``MAX_REPOSITORY_DEPTH`` deep and through at most ``MAX_REPOSITORY_FOLDERS`` folders, at most
     ``MAX_REPOSITORY_FILES`` (``listing``: a directory's entries, folders with a trailing ``/``, links with ``@``,
     never followed)."""
-    found = ci_files(listing)
+    found: list[str] = []
     pending: deque[tuple[str, int]] = deque([('', 0)])
     visited = 0
     while pending and visited < MAX_REPOSITORY_FOLDERS and len(found) < MAX_REPOSITORY_FILES:
```

## Red

```
________________ test_the_ci_file_is_found_past_a_full_listing _________________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py:153: in test_the_ci_file_is_found_past_a_full_listing
    assert WORKFLOW in opening(w.session)
E   AssertionError: assert '.github/workflows/test.yml' in 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 01815aaf1e2ae29c>>>...2.cfg\na53.cfg\na54.cfg\na55.cfg\na56.cfg\na57.cfg\na58.cfg\na59.cfg\n<<<END DATA repository-files 01815aaf1e2ae29c>>>'
E    +  where 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 01815aaf1e2ae29c>>>...2.cfg\na53.cfg\na54.cfg\na55.cfg\na56.cfg\na57.cfg\na58.cfg\na59.cfg\n<<<END DATA repository-files 01815aaf1e2ae29c>>>' = opening(AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='map...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None))
E    +    where AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='map...d_for='', handed=[], seen_since_save=[], heard=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...ci_file_is_found_past0/repo', home='<tmp>/test_the_ci_file_is_found_past0/home').session
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
============================== 1 failed in 0.66s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.64s ===============================
```

```
============================== 1 passed in 0.66s ===============================
```

## Reasons

- **Tests the item.** The ci file is found past a full listing.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (the repository files are listed without the CI files first (a full listing can hide them)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.261.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
