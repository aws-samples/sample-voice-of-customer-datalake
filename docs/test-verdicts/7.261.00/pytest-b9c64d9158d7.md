---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_package_under_a_dot_folder_still_takes_the_notes_about_it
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_package_under_a_dot_folder_still_takes_the_notes_about_it
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4bd8925fe, the carry's base.

## Break

A package under a dot-folder no longer takes the notes about it.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -245,7 +245,7 @@
     # (a root file is the citing package's evidence, never where a note goes: only the other paths decide; a path in
     # a mapped package, such as an action's own package under .github/, still decides: round 1)
     paths = [path for c in citations if isinstance(c, str) and ':' in c and not c.startswith('https://')
-             for path in [c.rpartition(':')[0]] if not is_root_file(path) or _holder(path, packages)]
+             for path in [c.rpartition(':')[0]] if not is_root_file(path)]
     if not paths or any(under(path, package) for path in paths):
         # (a note citing its own package's code stays: only one the package-prefix rule would drop moves, so the
         # root's notes, and a parent package's, never leave it for a package nested in it; review round 1)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py:228: in test_a_package_under_a_dot_folder_still_takes_the_notes_about_it
E   AssertionError: assert 'The setup action installs the dev requirements.' in {'The action runs on node.': ('.github/actions/setup/action.yml:1',)}
E    +  where 'The setup action installs the dev requirements.' = Note(kind='convention', package='tests', claim='The setup action installs the dev requirements.', citations=('.github/actions/setup/action.yml:3',), subject='setup action', author='', refused=0).claim
E    +  and   {'The action runs on node.': ('.github/actions/setup/action.yml:1',)} = _cited(World(client=<botocore.client.DynamoDB object at 0xefe7e60f7230>, s3=<botocore.client.S3 object at 0xefe7e3d51550>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xefe7e3d53380>), '.github/actions/setup')
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_package_under_a_dot_folder_still_takes_the_notes_about_it
========================= 1 failed, 1 warning in 0.80s =========================
```

## Green

After `understand_end.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.66s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.96s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py . [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A package under a dot folder still takes the notes about it.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (a package under a dot-folder no longer takes the notes about it), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
