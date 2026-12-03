---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
digest: d00d47ae219de21d790a57c36f84d5a8cb554c304b7f7cc3334a6a846c7299b9
verdict: ACCEPT
evaluator: voc-eval/175
author: voc-mp-b/author
sha: 4bd8925fe
tree: 8a8b46dfeaef91850b573945cf65b1765488a7c7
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
@@ -292,7 +292,7 @@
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py:153: in test_the_ci_file_is_found_past_a_full_listing
E   AssertionError: assert '.github/workflows/test.yml' in 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 fce655e7feebf899>>>...2.cfg\na53.cfg\na54.cfg\na55.cfg\na56.cfg\na57.cfg\na58.cfg\na59.cfg\n<<<END DATA repository-files fce655e7feebf899>>>'
E    +  where 'Task task-1: Fix the failing parser test\n\nMake tests/test_parse.py pass.\n\n<<<DATA knowledge:1 fce655e7feebf899>>>...2.cfg\na53.cfg\na54.cfg\na55.cfg\na56.cfg\na57.cfg\na58.cfg\na59.cfg\n<<<END DATA repository-files fce655e7feebf899>>>' = opening(AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='map...se, stopped_fo
E    +    where AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task-1', role='map...se, stopped_for='', handed=[], seen_since_save=[], seed=None, seed_conflict='', seed_refused='', checkpoint_extra=None) = World(session=AgentSession(context=AgentContext(run_id='01JD3R4NZXQ7Y2W8K4M6P9T0AB', agent_id='fixer-1', task_id='task...23/test_the_ci_file_
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_the_ci_file_is_found_past_a_full_listing
========================= 1 failed, 1 warning in 0.29s =========================
```

## Green

After `role_tools.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.45s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.26s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The ci file is found past a full listing.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (the repository files are listed without the CI files first (a full listing can hide them)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
