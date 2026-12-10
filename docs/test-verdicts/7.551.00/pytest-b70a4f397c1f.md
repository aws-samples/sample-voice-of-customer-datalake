---
item: 7.551.00
test: voc-datalake/lambda/agents/test/test_plan_decide_stale.py::test_a_stale_plan_never_starts_when_its_expiry_writes_nothing
digest: 14e90c27cdfc5da271f91fdd03ad4ac76788de9f5dc776e880c5110a9e145d77
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 0016572fe
tree: 10a609b63fa153e73ed4d3721965ff7a1d40c5fb
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

M3-2: the cut-over mark's step 1, and step 4's read-only default (docs/multi-workspace.md, "The cut-over mark").

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/agents/test/test_plan_decide_stale.py::test_a_stale_plan_never_starts_when_its_expiry_writes_nothing
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 47's frozen tip, with voc-lead's landing fix (knip) overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 0016572fe.

## Break

the conductor trusts the expiry's write alone, so a stale plan whose expiry changed nothing starts

```diff
diff --git a/voc-datalake/lambda/agents/conductor/plan_decide.py b/voc-datalake/lambda/agents/conductor/plan_decide.py
--- a/voc-datalake/lambda/agents/conductor/plan_decide.py
+++ b/voc-datalake/lambda/agents/conductor/plan_decide.py
@@ -252,7 +252,7 @@
     """An approved plan (not stale) → ``running``; the state as it now is. A plan past START_TTL never starts,
     whatever its expiry's write did (shared/plans_store.py ``stale``)."""
     meta = ps.expire_if_stale(plan_state.table(), state.meta, now=state.now)
-    if meta.get('status') != ps.PLAN_APPROVED or ps.stale(meta, now=state.now):
+    if meta.get('status') != ps.PLAN_APPROVED:  # voc-eval break
         return plan_state.load(state.plan_id, state.now) or state
     started = ps.update_meta(plan_state.table(), state.plan_id, ps.Change(
         {'status': ps.PLAN_RUNNING, 'started_at': iso(state.now)}, (ps.PLAN_APPROVED,)), now=state.now)
```

## Red

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_decide_stale.py F              [100%]
voc-datalake/lambda/agents/test/test_plan_decide_stale.py:54: in test_a_stale_plan_never_starts_when_its_expiry_writes_nothing
E   AssertionError: assert 'running' == 'approved'
E     
E     - approved
E     + running
FAILED voc-datalake/lambda/agents/test/test_plan_decide_stale.py::test_a_stale_plan_never_starts_when_its_expiry_writes_nothing
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `plan_decide.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_decide_stale.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_decide_stale.py .              [100%]
========================= 1 passed, 1 warning in 0.32s =========================
```

```
collected 1 item
voc-datalake/lambda/agents/test/test_plan_decide_stale.py .              [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A stale plan never starts when its expiry writes nothing.
- **Real path.** The real API middleware and handlers (lambda/shared/api.py, deployment_freeze.py, deployment_freeze_routes.py and the handlers they guard) called as API Gateway calls them, the freeze, mark and guard rows on moto or the module's own store; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the conductor trusts the expiry's write alone, so a stale plan whose expiry changed nothing starts), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 47 as 7.551.00 (at 0016572fe, tree 10a609b6), the first record of this test. The Break, Red and Green above are this run's.
