---
item: 7.224.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
digest: dd2dd39d64ebe969f2dec7aca13a40457b79c9050c2498e2635db5458919b91b
verdict: ACCEPT
evaluator: voc-eval/131
author: voc-mp-c/author
sha: 1a008d39b
tree: bfb0f5c0d622d178cbc12c384356e55e52192aa7
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The memory store, the agents stores, the memory extractor, the company context and the participants' tables join the keyword guard (3h S1c-b): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's `workspace=None`, the default it took before), the extractor's routes hand each processor the message's workspace by name, and the ratchet of literal Nones counts each one.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 1a008d39b, the carry's base.

## Break

company_context_block reads the deployment's company context whatever its workspace (voc-lead's merge fix undone: `workspace=None` in place of S8-4's `workspace=workspace`).

```diff
diff --git a/voc-datalake/lambda/shared/company_context.py b/voc-datalake/lambda/shared/company_context.py
--- a/voc-datalake/lambda/shared/company_context.py
+++ b/voc-datalake/lambda/shared/company_context.py
@@ -564,7 +564,7 @@
     if table is None:
         return ''
     try:
-        company = scoped_company_context(get_company_context(table, workspace=workspace), hidden)
+        company = scoped_company_context(get_company_context(table, workspace=None), hidden)
         personal = get_my_context(table, sub, workspace=workspace) if sub else None
     except Exception as e:  # noqa: BLE001 - optional prompt context must never fail a generation
         logger.warning(f'Company context unavailable for prompt: {type(e).__name__}')
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:712: in test_the_literal_nones_match_the_ratchet
E   AssertionError: literal workspace=None calls differ from LITERAL_NONE (lower an entry when a call moves): {'lambda/shared/company_context.py': {'allowed': 0, 'found': 1}}
E   assert not {'lambda/shared/company_context.py': {'allowed': 0, 'found': 1}}
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_the_literal_nones_match_the_ratchet
========================= 1 failed, 1 warning in 7.98s =========================
```

## Green

After `company_context.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 8.11s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 8.04s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 7.91s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Each module's count of literal `workspace=None` calls is the ratchet's, so a new one is seen.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules and callers).
- **Not a tautology.** The expected answer is the scan's or the route's over the real code; the ratchet's counts are the test's literals.
- **Fails on the break.** With the break (company_context_block reads the deployment's company context whatever its workspace (voc-lead's merge fix undone: `workspace=None` in place of S8-4's `workspace=workspace`)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/131 on voc-lead's carry of voc-mp-c's c99f939c7 as 7.224.00 (tree cd4962a6, at 1a008d39b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 after voc-lead's two landing fixes on 7.224.00 (tree bfb0f5c0, at 1a008d39b: a shared store stub in memory_fixtures.py, and agents_store's write_last_run_status with the guard's counts moved), which moved its digest. The Break, Red and Green above are this run's.
