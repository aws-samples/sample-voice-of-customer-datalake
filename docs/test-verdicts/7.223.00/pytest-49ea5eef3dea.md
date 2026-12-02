---
item: 7.223.00
test: voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_package_listed_by_another_spelling_of_its_path_is_its_one_package
digest: 34325a2dc114b3a9b8b4ae0d4a699ffbe678e66e6994962987992035cd5eeba7
verdict: ACCEPT
evaluator: voc-eval/130
author: voc-mp-b/author
sha: 0f2ae766f
tree: 77d803f58b7f8edd23078a5d1335d09f493bafa5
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_package_listed_by_another_spelling_of_its_path_is_its_one_package
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0f2ae766f, the carry's base.

## Break

The coordinator's shards are taken as spelled (`./calculator` not normalised).

```diff
diff --git a/voc-datalake/lambda/engineering/board/flow_guard.py b/voc-datalake/lambda/engineering/board/flow_guard.py
--- a/voc-datalake/lambda/engineering/board/flow_guard.py
+++ b/voc-datalake/lambda/engineering/board/flow_guard.py
@@ -253,7 +253,7 @@
                 raise BoardError('invalid', '"shards" is a list of repository paths')
             # (the fan-out fix: each path in its one normal form, so `./calculator` is the package `calculator`, whose
             # pack it is, never a second package of its own; a duplicate after it is refused as any is)
-            shards = [posixpath.normpath(_path(shard)) for shard in raw]
+            shards = [_path(shard) for shard in raw]
             refusal = plan.fan_out_refusal(step, shards)
             if refusal is not None:
                 raise BoardError('conflict', refusal)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_fanout_packs.py F        [100%]
voc-datalake/lambda/engineering/board/test/test_fanout_packs.py:105: in test_a_package_listed_by_another_spelling_of_its_path_is_its_one_package
E   AssertionError: assert (200, ['./cal...'calculator']) == (200, ['calculator'], [])
E     
E     At index 1 diff: ['./calculator', 'calculator'] != ['calculator']
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/board/test/test_fanout_packs.py::test_a_package_listed_by_another_spelling_of_its_path_is_its_one_package
========================= 1 failed, 1 warning in 0.66s =========================
```

## Green

After `flow_guard.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_fanout_packs.py .        [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_fanout_packs.py .        [100%]
========================= 1 passed, 1 warning in 0.61s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/board/test/test_fanout_packs.py .        [100%]
========================= 1 passed, 1 warning in 0.62s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A package listed by another spelling of its path is its one package.
- **Real path.** The real board (`FlowGuard`, the board API), the real knowledge store's package listing, the real coordinator tool and the real run's end over moto's tables and workspace bucket; the model is never called.
- **Not a tautology.** The expected packages, shards, log fields and drafts are the test's literals and seeded rows, not values computed.
- **Fails on the break.** With the break (the coordinator's shards are taken as spelled (`./calculator` not normalised)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/130 on voc-lead's carry of voc-mp-b's ca2479dd5 as 7.223.00 (tree 77d803f5, at 0f2ae766f), the first record of this test: the Break, Red and Green above are this run's.
