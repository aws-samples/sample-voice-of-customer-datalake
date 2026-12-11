---
item: 7.110.00
test: voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_a_trial_create_refuses_the_slug_default_and_writes_nothing
digest: eaf0c3f67ccb36c5c3f993f1f509d1d6cdbe50bedcb4984cf7b1a95402c7ba8e
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-lead-3h/m0b
sha: 688a5a0a4
tree: a543effef35e2650fe5631fe1cc747d900fbf677
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

From this release no new workspace can take the slug `default`, a trial included: `POST /platform/workspaces` with
a `trial` answers a 400 with the reserved slugs' words and writes nothing.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_a_trial_create_refuses_the_slug_default_and_writes_nothing
```

Every run below is this command, run from the root of a scratch tree: a clone at a7be22d5c with the change's 28
staged files written into it from the staged blobs (`git show :PATH`). The author's tree was not edited.

## Break

`default` dropped from `RESERVED_WORKSPACE_SLUGS`, so the set is the five platform words again, as before this
release. (Refitted at train 47's (A), 688a5a0a4: The reserved-slug refusal moves past the creation transaction: the trial workspace with slug default is written, then the create is refused with the reserved slugs' 400.)

```diff
--- a/voc-datalake/lambda/shared/platform_workspaces.py
+++ b/voc-datalake/lambda/shared/platform_workspaces.py
@@ -115,3 +115,1 @@
-    if slug in RESERVED_WORKSPACE_SLUGS:
-        raise ValidationError(f'slug "{slug}" is reserved: choose another')
-    return NewWorkspace(name=name, slug=slug, trial=parse_trial(body.get('trial')))
+    return NewWorkspace(name=name, slug=slug, trial=parse_trial(body.get('trial')))
@@ -328,1 +328,3 @@
-    _write_creation(table, ws, _creation_items(table.name, new, ws, creator, now_iso(), plugins, trial))
+    _write_creation(table, ws, _creation_items(table.name, new, ws, creator, now_iso(), plugins, trial))
+    if new.slug in RESERVED_WORKSPACE_SLUGS:
+        raise ValidationError(f'slug "{new.slug}" is reserved: choose another')
```

## Red

```
_______ test_a_trial_create_refuses_the_slug_default_and_writes_nothing ________
<scratch>/voc-datalake/lambda/api/test/test_workspaces_default_slug.py:58: in test_a_trial_create_refuses_the_slug_default_and_writes_nothing
    assert (status, body['error'], table.scan()['Items']) == (400, REFUSED, [])
E   assert (400, 'slug "...', ...}, ...]) == (400, 'slug "... another', [])
E     
E     At index 2 diff: [{'pk': 'AUDIT#WS#ws_01M9JFJY3HX75P9AAD37A72V29', 'sk': '2026-12-11T12:00:00.626499+00:00#d49ce3be6d724c89', 'kind': 'workspace_created', 'actor': 'sub-pat', 'at': '2026-12-11T12:00:00.626499+00:00', 'slug': 'default'}, {'pk': 'AUDIT#WS#ws_01M9JFJY3HX75P9AAD37A72V29', 'sk': '2026-12-11T12:00:00.626499+00:00#e13b4be3f4c01bac', 'kind': 'trial_created', 'actor': 'sub-pat', 'at': '2026-12-11T12:00:00.626499+00:00', 'days': Decimal('14'), 'expires_at': '2026-12-25T12:00:00+00:00', 'pack': {'forms': [], 'categories': False, 'playbooks': False}}, {'pk': 'SLUG#...
E     
E     ...Full output truncated, use '-vv' to show
FAILED <scratch>/voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_a_trial_create_refuses_the_slug_default_and_writes_nothing
============================== 1 failed in 0.80s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_workspaces_default_slug.py::test_a_trial_create_refuses_the_slug_default_and_writes_nothing
============================== 1 passed in 0.93s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

```
============================== 1 passed in 0.75s ===============================
```

## Reasons

- **Tests the item.** It sends the trial create (`trial: {days: 14}`), the path the trial dialog takes, and asserts
  a 400, the reserved slugs' exact words and an empty table: a trial cannot take the slug either.
- **Real path.** The handler `workspaces_handler` runs end to end on its route; the store is a moto table and the
  identity provider a test double: the true edges (store, network).
- **Not a tautology.** The expected status and text are literals in the test; the empty table is read back from the
  store, not from the code under test.
- **Fails on the break.** The trial workspace is created, and the failure is inside the assertion statement at line
  58: the answer has no `error`. Nit for the author, not blocking: `body.get('error')` would make the red an
  AssertionError that shows the whole tuple.
- **Stable.** Green 3/3 after the restore; no clock, sleep or wall-clock limit.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.110.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
