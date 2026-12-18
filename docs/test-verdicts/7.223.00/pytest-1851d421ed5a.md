---
item: 7.223.00
test: voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped
digest: ed31398f5c411b0aac1f6133fa72213c42d9a1da672fa44a038d525963fc75b1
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

A map step never skips a package that has a pack, and a note's dropping is logged (bug 1 of the b- check): the board's fan_out adds every package of the run's connection with a pack, up to the step's shard cap, to a map by packages (shards normalised, a path the shard rule refuses never added, a failed listing failing the fan-out before any row), and tells the coordinator to post a task for each; the run's end moves a note to another package's draft only when all its path citations lie in one other non-root mapped package (a root's or a parent's note never moves; a note about an unmapped package is dropped as before); every dropped note is logged by run, package, tasks, subject and reason, never its claim text.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0f2ae766f, the carry's base.

## Break

The root is a holder too: a note about an unmapped package is moved to the mapped root.

```diff
diff --git a/voc-datalake/lambda/engineering/runtime/understand_end.py b/voc-datalake/lambda/engineering/runtime/understand_end.py
--- a/voc-datalake/lambda/engineering/runtime/understand_end.py
+++ b/voc-datalake/lambda/engineering/runtime/understand_end.py
@@ -206,7 +206,7 @@
     """The package of ``packages`` other than the root a repository path lies in: the longest one it is under; None
     when it lies in none. Never the root by default: the run's end has no layout, so a path in no mapped package may
     lie in a package with no mapper, and a note about it is dropped as before, never moved to the root (round 2)."""
-    holding = [p for p in packages if p != ROOT and under(path, p)]
+    holding = [p for p in packages if under(path, p)]
     return max(holding, key=len) if holding else None
 
 
```

## Red

```
_ test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped _
<scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py:108: in test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped
    assert about_docs.claim not in _claims(world, '.') | _claims(world, CALC)
E   AssertionError: assert 'The docs are written in Markdown.' not in ({'CI runs on each push.', 'The docs are written in Markdown.'} | {'Operations live in ops.py.'})
E    +  where 'The docs are written in Markdown.' = Note(kind='convention', package='calculator', claim='The docs are written in Markdown.', citations=('docs/a.md:1',), subject='docs', author='', refused=0).claim
E    +  and   {'CI runs on each push.', 'The docs are written in Markdown.'} = _claims(World(client=<botocore.client.DynamoDB object at 0xe5359214e270>, s3=<botocore.client.S3 object at 0xe5359004b8c0>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xe5358fcbd550>), '.')
E    +  and   {'Operations live in ops.py.'} = _claims(World(client=<botocore.client.DynamoDB object at 0xe5359214e270>, s3=<botocore.client.S3 object at 0xe5359004b8c0>, workspace=<engineering.workspace.store.WorkspaceStore object at 0xe5358fcbd550>), 'calculator')
FAILED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped
============================== 1 failed in 0.94s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/runtime/test/test_engineering_understand_routing.py::test_a_note_about_a_package_with_no_mapper_is_dropped_even_when_the_root_is_mapped
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.92s ===============================
```

```
============================== 1 passed in 0.94s ===============================
```

## Reasons

- **Tests the item.** A note about a package with no mapper is dropped even when the root is mapped.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the root is a holder too: a note about an unmapped package is moved to the mapped root), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.223.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
