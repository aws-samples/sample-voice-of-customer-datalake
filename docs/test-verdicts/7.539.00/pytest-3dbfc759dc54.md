---
item: 7.539.00
test: voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_listed_link_with_no_saved_row_and_a_registry_row_naming_no_link_are_passed_by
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_listed_link_with_no_saved_row_and_a_registry_row_naming_no_link_are_passed_by
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

a registry row naming no link ends the page, so the links after it are never read

```diff
diff --git a/voc-datalake/lambda/jobs/retention/saved_links.py b/voc-datalake/lambda/jobs/retention/saved_links.py
--- a/voc-datalake/lambda/jobs/retention/saved_links.py
+++ b/voc-datalake/lambda/jobs/retention/saved_links.py
@@ -99,10 +99,11 @@
                                  checked_key(here.get('after')), Limit=PAGE_SIZE, ConsistentRead=True,
                                  ProjectionExpression='sk')
         for share in (str(row.get('sk', '')) for row in rows):
-            if is_share_id(share):   # the registry's own other rows (a backfill's marker) name no link
-                row = self._saved({'pk': f'WS#{default}', 'sk': f'{SAVED_LINK_SK_PREFIX}{share}'})
-                if row is not None:
-                    self._erase(row)
+            if not is_share_id(share):
+                break  # voc-eval break
+            row = self._saved({'pk': f'WS#{default}', 'sk': f'{SAVED_LINK_SK_PREFIX}{share}'})
+            if row is not None:
+                self._erase(row)
         return {'ws': default, 'after': after} if after else None
 
     def _saved(self, key: Mapping[str, str]) -> dict[str, Any] | None:
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py F            [100%]
voc-datalake/lambda/jobs/retention/test/test_saved_links.py:213: in test_a_listed_link_with_no_saved_row_and_a_registry_row_naming_no_link_are_passed_by
E   AssertionError: assert ['jane@exampl...@example.com'] == ['sam@example.com']
E     
E     At index 0 diff: 'jane@example.com' != 'sam@example.com'
E     Left contains one more item: 'sam@example.com'
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_saved_links.py::test_a_listed_link_with_no_saved_row_and_a_registry_row_naming_no_link_are_passed_by
========================= 1 failed, 1 warning in 0.45s =========================
```

## Green

After `saved_links.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_saved_links.py .            [100%]
========================= 1 passed, 1 warning in 0.40s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A listed link with no saved row and a registry row naming no link are passed by.
- **Real path.** The real retention job (lambda/jobs/retention/saved_links.py and handler.py) against moto's tables, as the erasure by email runs it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a registry row naming no link ends the page, so the links after it are never read), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.539.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
