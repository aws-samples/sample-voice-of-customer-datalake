---
item: 7.611.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_whole_source_run_covers_its_sources_copies_made_before_it_and_only_those
digest: ed8e35c1a3af3ecfb349a23bc359bfc6248554d618edf126827ede30b2c6fc38
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 62c11ac01
tree: 83bed968ea838089459e451380ac9843e47a8f70
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1 (12-15: "go with your recommendations"), release (i): the erasure path deletes default's copy of a source erased after M2, each delete logged with its tombstone, never by th…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_whole_source_run_covers_its_sources_copies_made_before_it_and_only_those
```



## Break

The copy's tombstone takes the job's basis before its source's (fallback reversed).

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -322,7 +322,7 @@
                 'source': TOMBSTONE_SOURCE, 'store': STORE_S3, 'family': family, 'mode': MODE,
                 'run_id': run['run_id'], 'job_id': run['job_id'],
                 # the basis the source went under (its tombstone's or its run's), else the job's
-                'legal_basis': covered.get('legal_basis') or self.legal_basis,
+                'legal_basis': self.legal_basis or covered.get('legal_basis'),  # voc-eval break
                 'deleted_at': now_iso(), WORKSPACE_FIELD: self.scope.ws,
                 'covered_by': {name: covered[name] for name in ('pk', 'sk', 'mode', 'field') if name in covered}}
         try:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:602: in test_a_whole_source_run_covers_its_sources_copies_made_before_it_and_only_those
E   AssertionError: assert {('AUDIT#rete... 17 request')} == {('AUDIT#rete...hole source')}
E     
E     Extra items in the left set:
E     ('AUDIT#retention', '2026-12-17T13:00:00.316803+00:00#runweb', 'erase', 'source', 'Art. 17 request')
E     Extra items in the right set:
E     ('AUDIT#retention', '2026-12-17T13:00:00.316803+00:00#runweb', 'erase', 'source', 'Art. 17, whole source')
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_whole_source_run_covers_its_sources_copies_made_before_it_and_only_those
========================= 1 failed, 1 warning in 0.52s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

## Reasons

- **Tests the item.** A whole source run covers its sources copies made before it and only those.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (the copy's tombstone takes the job's basis before its source's (fallback reversed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of the owner's item 1 at 62c11ac01 (voc-mp-d's 40167f218, renumbered). The break is the one this test was pre-judged on at 40167f218 (GO), placed in today's file.
