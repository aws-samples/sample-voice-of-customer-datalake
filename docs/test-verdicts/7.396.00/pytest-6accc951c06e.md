---
item: 7.396.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_rewrite_reaches_every_container_and_only_a_leading_scope
digest: 08bdb6140a3064472ab6434e56d2854c97c1b2ad0f870a4628d439aaf86f3894
verdict: ACCEPT
evaluator: voc-eval/245
author: voc-mp-d/author
sha: 43aa2230c
tree: 04d61e96e75ad613745f44188aa8cc567cdd763e
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3g3-c Option A, part 2 (E1): M2's engineering step copies the engineering agents' rows into default.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_rewrite_reaches_every_container_and_only_a_leading_scope
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 16's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 43aa2230c.

## Break

References inside a set are not rewritten.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -999,8 +999,6 @@
         return _rescoped_reference(value, ws)
     if isinstance(value, Mapping):
         return {key: _rescoped(member, ws) for key, member in value.items()}
-    if isinstance(value, set):
-        return {_rescoped(member, ws) for member in value}
     if isinstance(value, list):
         return [_rescoped(member, ws) for member in value]
     return value
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py F       [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py:187: in test_the_rewrite_reaches_every_container_and_only_a_leading_scope
E   AssertionError: assert {'a': ['WS#ws...XWS#default#'} == {'a': ['WS#ws...XWS#default#'}
E     
E     Omitting 3 identical items, use -vv to show
E     Differing items:
E     {'a': ['WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#X', {'plain', 'ws/default/k'}]} != {'a': ['WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#X', {'plain', 'ws/ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8/k'}]}
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py::test_the_rewrite_reaches_every_container_and_only_a_leading_scope
========================= 1 failed, 1 warning in 0.44s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_engineering.py .       [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The rewrite reaches every container and only a leading scope.
- **Real path.** The real operator step (`scripts/workspaces/migrate_copy.py engineering`, `migration_copy.py`) and M1's families, loaded by path and run against moto; nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (references inside a set are not rewritten), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/245 on voc-lead's train 16 as 7.396.00 (at 43aa2230c, tree 04d61e96), the first record of this test at its landing number: the Break, Red and Green above are this run's.
