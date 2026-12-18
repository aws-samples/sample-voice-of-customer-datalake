---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_top_level_ci_package_still_maps_as_a_package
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_top_level_ci_package_still_maps_as_a_package
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4bd8925fe, the carry's base.

## Break

A note citing only another package's code never moves to that package.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -253,7 +253,7 @@
         # root's notes, and a parent package's, never leave it for a package nested in it; review round 1)
         return package, raw
     holders = {_holder(path, packages) for path in paths}
-    other = next(iter(holders)) if len(holders) == 1 else None
+    other = None
     if other is None or other == package:
         return package, raw
     moved = json.dumps({**data, 'package': other}, ensure_ascii=False)
```

## Red

```
_____________ test_a_top_level_ci_package_still_maps_as_a_package ______________
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py:79: in test_a_top_level_ci_package_still_maps_as_a_package
    assert about_ci.claim in _cited(world, CI)
E   AssertionError: assert 'The release script lives in ci/release.py.' in {'release.py tags the release.': ('ci/release.py:2',)}
E    +  where 'The release script lives in ci/release.py.' = Note(kind='convention', package='tests', claim='The release script lives in ci/release.py.', citations=('ci/release.py:1',), subject='release script', author='', refused=0).claim
E    +  and   {'release.py tags the release.': ('ci/release.py:2',)} = _cited(World(client=<botocore.client.DynamoDB object at 0xfc9b73635160>, s3=<botocore.client.S3 object at 0xfc9b71a9e3c0>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xfc9b71a9f380>), 'ci')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_top_level_ci_package_still_maps_as_a_package
============================== 1 failed in 1.02s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_repository_level.py::test_a_top_level_ci_package_still_maps_as_a_package
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.00s ===============================
```

```
============================== 1 passed in 1.07s ===============================
```

## Reasons

- **Tests the item.** A top level ci package still maps as a package.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (a note citing only another package's code never moves to that package), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.261.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
