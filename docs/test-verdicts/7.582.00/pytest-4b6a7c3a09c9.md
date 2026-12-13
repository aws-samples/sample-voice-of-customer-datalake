---
item: 7.582.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestTheChildrensSeeds::test_an_ended_childs_seeds_go_with_its_parents_objects
digest: 9453616e19a414638468968996a1488cd4c6bf211842c9e06d5b2f6cc230dd2d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part A (the owner's "Build it first", 2026-12-12; the Mac's answers of 2026-12-13 under the owner's "decide as recommended"; TENETS.md D5): an erasure by email delet…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestTheChildrensSeeds::test_an_ended_childs_seeds_go_with_its_parents_objects
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip with its staged landing fix, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

the listing filter drops every key under a _seed/ folder, so no child's seeds are deleted, either under the child's own prefix or through its parent's CHILD# pass.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_objects.py b/voc-datalake/lambda/jobs/retention/engineering_objects.py
--- a/voc-datalake/lambda/jobs/retention/engineering_objects.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_objects.py
@@ -113,7 +113,7 @@
 def _listed(entry: Mapping[str, Any], prefix: str, kept_at: str | None) -> bool:
     """A listed version or marker under ``prefix``, named by its version id, outside the kept part."""
     key = str(entry.get('Key', ''))
-    return key.startswith(prefix) and bool(entry.get('VersionId')) and not (kept_at and key.startswith(kept_at))
+    return key.startswith(prefix) and bool(entry.get('VersionId')) and not (kept_at and key.startswith(kept_at)) and '/_seed/' not in key  # voc-eval break
 
 
 def _kept_root(prefix: str) -> str | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py F [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py:179: in test_an_ended_childs_seeds_go_with_its_parents_objects
E   AssertionError: assert 'ws/default/runs/01JE00000000000000000000C1/_seed/parent-task/seed.json' not in {'ws/default/runs/01JE00000000000000000000C1/_seed/parent-task/seed.json': 1}
E    +  where {'ws/default/runs/01JE00000000000000000000C1/_seed/parent-task/seed.json': 1} = _left({'feedback': dynamodb.Table(name='test-feedback'), 'aggregates': dynamodb.Table(name='test-aggregates'), 'radar': dynamodb.Table(name='test-radar'), 'projects': dynamodb.Table(name='test-projects'), ...})
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py::TestTheChildrensSeeds::test_an_ended_childs_seeds_go_with_its_parents_objects
========================= 1 failed, 1 warning in 0.86s =========================
```

## Green

After `engineering_objects.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_objects_erasure.py . [100%]
========================= 1 passed, 1 warning in 0.81s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An ended childs seeds go with its parents objects.
- **Real path.** The real retention handler's engineering objects walk (lambda/jobs/retention/engineering_objects.py, engineering_actors.py) runs over moto's tables and versioned bucket; only the clock is a stand-in.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the listing filter drops every key under a _seed/ folder, so no child's seeds are deleted, either under the child's own prefix or through its parent's CHILD# pass), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.582.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on bee37161e (as 7.604.00, working), on this same break or its refit.
