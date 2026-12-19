---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
digest: ddb32c9b97c6419d441c3e67ed7654800cc9afc83030345b75deadaeae160d47
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/b4wland
sha: e25cf614918ad899bc071cee3ad20432c762d71a
tree: c3c8540fc1306be5483958bff5eed7c0f6b85998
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4bd8925fe, the carry's base.

## Break

No role's checkout adds the CI folders, a mapper's neither.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/checkout.py b/voc-datalake/lambda/engineering/runtime/checkout.py
--- a/voc-datalake/lambda/engineering/runtime/checkout.py
+++ b/voc-datalake/lambda/engineering/runtime/checkout.py
@@ -118,7 +118,7 @@
     """The sparse paths an agent of ``role`` checks out for its task's ``paths``: a mapper's add
     ``REPOSITORY_FOLDERS`` (none it already names; at most ``MAX_SPARSE_PATHS`` in all); every other role's, and a
     task with no paths (the whole tree), as given."""
-    if role != 'mapper' or not paths:
+    if True:
         return list(paths)
     named = {path.rstrip('/') for path in paths}
     return [*paths, *(folder for folder in REPOSITORY_FOLDERS if folder not in named)][:MAX_SPARSE_PATHS]
```

## Red

```
______ test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow _______
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py:61: in test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
    assert (tree / '.github' / 'workflows' / 'test.yml').is_file()
E   AssertionError: assert False
E    +  where False = is_file()
E    +    where is_file = (((PosixPath('<tmp>/voc-agent-mapper-2-ktuzd36n/work/repo') / '.github') / 'workflows') / 'test.yml').is_file
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
============================== 1 failed in 1.04s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

```
============================== 1 passed in 0.87s ===============================
```

## Reasons

- **Tests the item.** A mappers sparse checkout of one shard holds the ci workflow.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (no role's checkout adds the CI folders, a mapper's neither), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/175 on voc-lead's carry (tree 5a08ddf8, at 4bd8925fe): the jscpd fix rewrote the file's checkout helper as a loop over the same git steps, which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.261.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree c3c8540f at e25cf614918ad899bc071cee3ad20432c762d71a (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
