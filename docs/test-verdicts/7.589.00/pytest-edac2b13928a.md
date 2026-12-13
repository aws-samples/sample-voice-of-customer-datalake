---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_the_engineering_scope_workspaces_tombstone_counts_by_its_run[r_now-True]
digest: a421757c4ac41a2eae8e6927c37a5f4ec290a6ec2d8307b747d2cf0b1b10275d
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

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_the_engineering_scope_workspaces_tombstone_counts_by_its_run[r_now-True]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

cites() looks up only the deployment's tombstones, never the engineering scope workspace's `{ws}#{id}`.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/engineering_citations.py b/voc-datalake/lambda/jobs/retention/engineering_citations.py
--- a/voc-datalake/lambda/jobs/retention/engineering_citations.py
+++ b/voc-datalake/lambda/jobs/retention/engineering_citations.py
@@ -81,7 +81,7 @@
     if not wanted or not state['sources']:
         return False
     own = engineering_lineage.scope_workspace()
-    scopes = [None, *([own] if own is not None else [])]
+    scopes = [None]  # voc-eval break
     keys = [tombstone_key(source, feedback_id, scope) for scope in scopes for source in state['sources']
             for feedback_id in wanted]
     rows = batch_get_all(aggregates_table, keys, failure=TombstonesUnreadable('Tombstones could not be read'),
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:377: in test_the_engineering_scope_workspaces_tombstone_counts_by_its_run
E   assert False is True
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestThePersonsState::test_the_engineering_scope_workspaces_tombstone_counts_by_its_run[r_now-True]
========================= 1 failed, 1 warning in 0.57s =========================
```

## Green

After `engineering_citations.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.52s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.51s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The engineering scope workspaces tombstone counts by its run.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (cites() looks up only the deployment's tombstones, never the engineering scope workspace's `{ws}#{id}`), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
