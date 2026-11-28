---
item: 7.110.00
test: voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_the_platform_create_refuses_the_slug_default_and_writes_nothing
digest: 255bfd6067e5e8f621e394819a456a8c512f0456c5b81d549863ddd044698958
verdict: ACCEPT
evaluator: voc-eval/1
author: voc-lead-3h/m0b
sha: a7be22d5c6c5269039f3ce2455c872845e186c19
tree: 7f37ab1af1925dca0a2e94866471522350a4e302
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

From this release no new workspace can take the slug `default`: it is kept for the workspace a migrated
deployment's data will move into. `POST /platform/workspaces` answers a 400 with the reserved slugs' words and writes
nothing; a workspace that already holds the slug keeps its address.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_the_platform_create_refuses_the_slug_default_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree: a clone at a7be22d5c with the change's 28
staged files written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

## Break

`default` dropped from `RESERVED_WORKSPACE_SLUGS`, so the set is the five platform words again, as before this
release.

```diff
diff --git a/voc-datalake/lambda/shared/workspace_ids.py b/voc-datalake/lambda/shared/workspace_ids.py
--- a/voc-datalake/lambda/shared/workspace_ids.py
+++ b/voc-datalake/lambda/shared/workspace_ids.py
@@ -59,7 +59,7 @@
 #: slug is fixed at creation, decision 15).
 DEFAULT_WORKSPACE_SLUG: Final = 'default'
 #: Slugs no create may take (shared/platform_workspaces.py ``parse_new_workspace``: every create route, trials too).
-RESERVED_WORKSPACE_SLUGS: Final = PLATFORM_SLUGS | {DEFAULT_WORKSPACE_SLUG}
+RESERVED_WORKSPACE_SLUGS: Final = PLATFORM_SLUGS
 
 
 def is_workspace_id(value: object) -> bool:
```

## Red

The route creates the workspace (its log line `Workspace created`), so the answer carries no `error` and the
assertion's own tuple fails on it:

```
collected 3 items

voc-datalake/lambda/api/test/test_workspaces_default_slug.py FF          [100%]

=================================== FAILURES ===================================
_____ test_the_platform_create_refuses_the_slug_default_and_writes_nothing _____
voc-datalake/lambda/api/test/test_workspaces_default_slug.py:52: in test_the_platform_create_refuses_the_slug_default_and_writes_nothing
    assert (status, body['error'], table.scan()['Items']) == (400, REFUSED, [])
                    ^^^^^^^^^^^^^
E   KeyError: 'error'
------------------------------ Captured log call -------------------------------
WARNING  test-voc-api:enabled_sources.py:42 ENABLED_SOURCES is not set; listing no plugin sources
INFO     test-voc-api:platform_workspaces.py:171 Workspace created
INFO     test-voc-api:invocation_cost.py:70 invocation_cost
=========================== short test summary info ============================
FAILED voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_the_platform_create_refuses_the_slug_default_and_writes_nothing
```

(This run held this test, the trial test and the parser test of the same item; their failures are in their own
verdicts.)

## Green

After `workspace_ids.py` was copied back and `cmp` showed it byte-identical to the staged blob:

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_default_slug.py .           [100%]
========================= 1 passed, 1 warning in 0.74s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_default_slug.py .           [100%]
========================= 1 passed, 1 warning in 0.70s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_workspaces_default_slug.py .           [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note about `norecursedirs`, the same on every test of the suite.)

## Reasons

- **Tests the item.** It sends the real create request a platform admin sends and asserts the three things the user
  gets: a 400, the reserved slugs' exact words, and an empty table (nothing written).
- **Real path.** The handler `workspaces_handler` runs end to end on its route; the store is a moto table and the
  identity provider a test double: the true edges (store, network).
- **Not a tautology.** The expected status and text are literals in the test; the empty table is read back from the
  store, not from the code under test.
- **Fails on the break.** The workspace is created, and the failure is inside the assertion statement at line 52:
  the answer has no `error` (a 201 body). Nit for the author, not blocking: `body.get('error')` would make the red an
  AssertionError that shows the whole tuple.
- **Stable.** Green 3/3 after the restore; no clock, sleep or wall-clock limit.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
