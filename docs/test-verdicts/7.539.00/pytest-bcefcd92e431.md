---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_saved_link_that_does_not_name_the_address_is_left_and_unrecorded
digest: 09d3f800240f0e5b346f2aa8871b37e566623408d893afa369512615a38652b0
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/m3
sha: e95dcaafd
tree: 4034907de5b3e6d5f5af6726b802980e64e93a5b
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, before M3's first real run (decided 2026-12-10, 7.533.00's Named, not fixed): while M3's freeze row stands and its mark names default, the deployment's erasure by email reaches default's saved review link rows (step 5's review-links route saves each deployment link it routes, whole, for M4's rollback). So no erasure passes them by, whatever the hold does, and a rollback never writes an erased address back from them.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_saved_link_that_does_not_name_the_address_is_left_and_unrecorded
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

the attempt is recorded before the link's changes are worked out, so a link that does not name the address still gets a record

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -126,10 +126,10 @@
             link = current.get(SAVED_LINK_ATTRIBUTE)
             if not isinstance(link, Mapping):
                 return
+            self._record(record, 'deidentifying')  # voc-eval break
             found = self._people.changes('link', link)
             if not found:
                 return
-            self._record(record, 'deidentifying')
             if self._write(key, link, {**link, **found}):
                 self._record(f'{record}#done', 'deidentified')
                 workspaces.count(self._run, COUNTER)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py F            [100%]
voc-datalake/lambda/jobs/retention/test/test_saved_links.py:128: in test_a_saved_link_that_does_not_name_the_address_is_left_and_unrecorded
E   AssertionError: assert ({'pk': 'DOCS...links', ...}]) == ({'pk': 'DOCS...am', ...}, [])
E     
E     At index 1 diff: [{'pk': 'AUDIT#tombstone#migration_saved_links', 'sk': 'link#a71363d057ca5c843eb67cbb#7cc18f43fa67', 'source': 'migration_saved_links', 'store': 'migration_saved_links', 'mode': 'erase', 'run_id': '7cc18f43fa67', 'legal_basis': 'not recorded (set before 6.00.00)', 'started_at': '2026-12-10T12:00:00.357504+00:00', 'action': 'deidentifying', 'kind': 'saved_link'}] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_saved_link_that_does_not_name_the_address_is_left_and_unrecorded
========================= 1 failed, 1 warning in 0.46s =========================
```

## Green

After `saved_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.39s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.41s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A saved link that does not name the address is left and unrecorded.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (the attempt is recorded before the link's changes are worked out, so a link that does not name the address still gets a record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
