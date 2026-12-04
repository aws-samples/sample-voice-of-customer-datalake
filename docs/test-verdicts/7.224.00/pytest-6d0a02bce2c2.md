---
item: 7.224.00
test: voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.memory_store]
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

The memory store, the agents stores, the memory extractor, the company context and the participants' tables join the keyword guard (3h S1c-b): each takes `workspace` keyword-only with no default, every caller names its scope (the deployment's `workspace=None`, the default it took before), the extractor's routes hand each processor the message's workspace by name, and the ratchet of literal Nones counts each one.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.memory_store]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at cf863f02f, the carry's base.

## Break

memory_store's `company_pk` takes `workspace` with a default.

```diff
diff --git a/voc-datalake/lambda/shared/memory_store.py b/voc-datalake/lambda/shared/memory_store.py
--- a/voc-datalake/lambda/shared/memory_store.py
+++ b/voc-datalake/lambda/shared/memory_store.py
@@ -128,7 +128,7 @@
     return table_view(partition_scope(pk), table)
 
 
-def company_pk(*, workspace: WorkspaceScope | None) -> str:
+def company_pk(*, workspace: WorkspaceScope | None = None) -> str:
     """The company scope's partition: the deployment's, or the workspace's."""
     return scoped_pk(workspace, COMPANY_PK)
 
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py F      [100%]
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py:720: in test_workspace_is_a_required_keyword
E   AssertionError: shared.memory_store: `workspace` must have no default (`*, workspace: …`): {'company_pk': 'a default (None)'}
E   assert not {'company_pk': 'a default (None)'}
FAILED voc-datalake/lambda/shared/test/test_project_workspace_keyword.py::test_workspace_is_a_required_keyword[shared.memory_store]
========================= 1 failed, 1 warning in 0.33s =========================
```

## Green

After `memory_store.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.31s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_project_workspace_keyword.py .      [100%]
========================= 1 passed, 1 warning in 0.30s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every function of shared.memory_store that takes `workspace` takes it keyword-only with no default.
- **Real path.** The guard's real scan of the repository's own source (its AST over GUARDED's modules).
- **Not a tautology.** The expected answer is the scan's or the route's over the real code; the ratchet's counts are the test's literals.
- **Fails on the break.** With the break (a memory store key takes a default scope again (`company_pk`'s `= None`)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/131 on voc-lead's carry of voc-mp-c's c99f939c7 as 7.224.00 (tree cd4962a6, at 1a008d39b), the first record of this test: the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/131 after voc-lead's two landing fixes on 7.224.00 (tree bfb0f5c0, at 1a008d39b: a shared store stub in memory_fixtures.py, and agents_store's write_last_run_status with the guard's counts moved), which moved its digest. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/135 on voc-lead's carry of voc-mp-e's d7ba9cf58 as 7.227.00 (tree fe1b71ec, at 29b53bc5b): its file moved its helpers into the shared test modules (api/test/workspace_route_cases.py, jobs/test/workspace_stores.py) or the guard's ratchet moved, which moved its digest; this test's own body is unchanged (or calls the moved helper by its new name). The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/145 on voc-lead's carry of voc-mp-e's 19987656c as 7.237.00 (tree 9f0816e9, at cf863f02f): S8-5b's workspace threading changed this test's file, which moved its digest; the Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/180 on voc-lead's carry of voc-mp-c's 935a93f0e as 7.267.00 (tree fdadbe2a, at 13c9b42a2): its file or one it imports changed (S1c-c's guard part joins Radar's stores, its scan job and the category gate to the guard, and its callers name `workspace`), which moved its digest. The Break, Red and Green above are this run's.
