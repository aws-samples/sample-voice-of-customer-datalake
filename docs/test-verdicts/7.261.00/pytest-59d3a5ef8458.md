---
item: 7.261.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
digest: 479eb9e120b63803a8ecb65aa62d1b86548d396476449b22b3999008b46d1dcb
verdict: ACCEPT
evaluator: voc-eval/175
author: voc-lead-3h/b4wland
sha: 4bd8925fe
tree: 5a08ddf88fe634cfd1180ab9365e975397096a55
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
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py F [100%]
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py:61: in test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
E   AssertionError: assert False
E    +  where False = is_file()
E    +    where is_file = (((PosixPath('/tmp/voc-agent-mapper-2-tsmwwc4j/work/repo') / '.github') / 'workflows') / 'test.yml').is_file
FAILED voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py::test_a_mappers_sparse_checkout_of_one_shard_holds_the_ci_workflow
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `checkout.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py . [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/runtime/test/test_engineering_mapper_sparse_checkout.py . [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A mappers sparse checkout of one shard holds the ci workflow.
- **Real path.** The real harness tools (`role_tools`), `outputs.is_repository_level`, the run's end (`understand_end`), the checkout paths and the supervisor's boot over the suite's temporary repositories (a real sparse checkout among them) and fake run world; nothing of the rule under test mocked.
- **Not a tautology.** The expected answers, refusals and routes are the test's literals over its own repository, not values computed.
- **Fails on the break.** With the break (no role's checkout adds the CI folders, a mapper's neither), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/175 on voc-lead's carry of voc-mp-b's 3ebd941e8 with its must-fix as 7.261.00 (tree 8a8b46df, at 4bd8925fe), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/175 on voc-lead's carry (tree 5a08ddf8, at 4bd8925fe): the jscpd fix rewrote the file's checkout helper as a loop over the same git steps, which moved its digest; its assertions are unchanged. The Break, Red and Green above are this run's.
