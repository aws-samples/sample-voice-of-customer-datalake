---
item: 7.267.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.category_gate]
digest: c06b2664998350f591bd6d3631431b809b200fedbd1d1a2511ba18a6688b2d22
verdict: ACCEPT
evaluator: voc-eval/180
author: voc-mp-c/author
sha: 13c9b42a2
tree: fdadbe2aac63adafedc3db827dd9686863d253fe
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

Radar's stores, its scan job (the handler and a brand's scan) and the category gate's configuration reads join the keyword guard (3h S1c-c, the guard part): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's `workspace=None`, the default it took before), and the ratchet of literal Nones counts each one. No behaviour changes.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.category_gate]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 13c9b42a2, the carry's base.

## Break

The category gate's configuration read takes `workspace` with a default (None).

```diff
diff --git a/voc-datalake/lambda/shared/category_gate.py b/voc-datalake/lambda/shared/category_gate.py
--- a/voc-datalake/lambda/shared/category_gate.py
+++ b/voc-datalake/lambda/shared/category_gate.py
@@ -44,7 +44,7 @@
         return {'Item': get_config_item(self._table, self._kind, self._key, self._workspace) or None}
 
 
-def read_categories_config(aggregates_table: Any, *, workspace: WorkspaceScope | None) -> list[dict]:
+def read_categories_config(aggregates_table: Any, *, workspace: WorkspaceScope | None = None) -> list[dict]:
     """The stored categories config of ``workspace`` (the deployment's when None), read strongly (no cache),
     ``[]`` when unset.
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:720: in test_workspace_is_a_required_keyword
E   AssertionError: shared.category_gate: `workspace` must have no default (`*, workspace: …`): {'read_categories_config': 'a default (None)'}
E   assert not {'read_categories_config': 'a default (None)'}
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.category_gate]
========================= 1 failed, 1 warning in 0.34s =========================
```

## Green

After `category_gate.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every function of shared.category_gate that takes `workspace` takes it keyword-only with no default.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and their callers).
- **Not a tautology.** The expected answer is the scan's over the real code; the ratchet's counts are the test's literals.
- **Fails on the break.** With the break (the category gate's configuration read takes `workspace` with a default (None)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/180 on voc-lead's carry of voc-mp-c's 935a93f0e as 7.267.00 (tree fdadbe2a, at 13c9b42a2), the first record of this test: the Break, Red and Green above are this run's.
