---
item: 7.527.00
test: voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discards_tombstones_are_voc_retentions_own_d4_record
digest: 0a5ac6e551bdbb675f72a54690b15caccb4813f07f23e5041d58ff15db5f1f88
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-j/author
sha: ecf475a6b
tree: 7b539b1bc82e967b38624ea3acf004e3bd66d62a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M4: the discard's follow-up, the owner's decisions of 2026-12-09 (1 to 3) and its carry's nits.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discards_tombstones_are_voc_retentions_own_d4_record
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 38's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ecf475a6b.

## Break

A discard's tombstones lose the request's legal basis.

```diff
diff --git a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
--- a/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
+++ b/voc-datalake/lambda/jobs/workspace_delete/sweeps.py
@@ -665,7 +665,7 @@
 def _record(ctx: Context, store: str) -> dict[str, Any]:
     """What every tombstone of this job carries: no content, the job, the basis, the time."""
     return {'store': store, 'mode': MODE, 'run_id': _run_id(ctx),
-            'legal_basis': str(ctx.job.get('legal_basis') or ''), 'deleted_at': ctx.now().isoformat()}
+            'legal_basis': '', 'deleted_at': ctx.now().isoformat()}  # voc-eval3 break
 
 
 def _tombstone_each(ctx: Context, kind_and_ids: Iterable[tuple[str, str, Mapping[str, Any]]]) -> int:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py F         [100%]
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py:220: in test_a_discards_tombstones_are_voc_retentions_own_d4_record
E   AssertionError: assert ('', 'ws_01JC...X2Y4A5B6C7D8') == ('Customer co...X2Y4A5B6C7D8')
E     
E     At index 0 diff: '' != 'Customer contract ended (ticket 4512)'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py::TestTheJob::test_a_discards_tombstones_are_voc_retentions_own_d4_record
========================= 1 failed, 1 warning in 4.59s =========================
```

## Green

After `sweeps.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 4.55s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 4.57s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/workspace_delete/test/test_discard.py .         [100%]
========================= 1 passed, 1 warning in 4.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A discards tombstones are voc retentions own d4 record.
- **Real path.** The real M4 code the test names (the workspace delete job and its sweeps, the discard script, the reviewed run and the ops alarms), driven as its callers drive it, the AWS calls against moto where it makes any; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a discard's tombstones lose the request's legal basis), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 38 as 7.527.00 (at ecf475a6b, tree 7b539b1b), the first record of this test. The Break, Red and Green above are this run's.
