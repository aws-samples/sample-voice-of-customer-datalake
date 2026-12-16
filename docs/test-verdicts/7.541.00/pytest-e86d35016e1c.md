---
item: 7.541.00
test: voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_run_whose_ttl_is_no_number_is_no_expiry_and_stops[string]
digest: 67e503bb2388f472ba8ef965bdaa563758b70e67387224203ff615568b2074e1
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-lead
sha: dd2bfd2a0
tree: 25d6973d9e1b3ac29043c2697a8645dc1185b541
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, slice M3-3b part 3b-5: M3's delta for the review links (docshares)

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_run_whose_ttl_is_no_number_is_no_expiry_and_stops[string]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 41's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at e95dcaafd.

## Break

A ttl that is a string of digits counts as a ttl in epoch seconds: _has_ttl accepts it and ttl_passed compares it as an int.

```diff
diff --git a/voc-datalake/scripts/workspaces/migrate_copy.py b/voc-datalake/scripts/workspaces/migrate_copy.py
--- a/voc-datalake/scripts/workspaces/migrate_copy.py
+++ b/voc-datalake/scripts/workspaces/migrate_copy.py
@@ -4454,13 +4454,13 @@
     """Whether ``item`` holds a ``ttl`` DynamoDB's sweep acts on: a number of epoch seconds. A string or a bool is
     none (the sweep ignores it), so a copy holding one is never taken for an expiry."""
     ttl = item.get('ttl')
-    return isinstance(ttl, (int, Decimal)) and not isinstance(ttl, bool)
+    return (isinstance(ttl, (int, Decimal)) and not isinstance(ttl, bool)) or (isinstance(ttl, str) and ttl.isdigit())  # voc-eval break
 
 
 def ttl_passed(item: Mapping[str, Any], at: str) -> bool:
     """Whether ``item``'s ``ttl`` (epoch seconds, a number) is at or before ``at`` (an ISO time): DynamoDB's sweep
     will remove it, and readers already take it for gone. No ttl, or one that is no number (``_has_ttl``): never."""
-    return _has_ttl(item) and item['ttl'] <= datetime.fromisoformat(at).timestamp()
+    return _has_ttl(item) and int(item['ttl']) <= datetime.fromisoformat(at).timestamp()  # voc-eval break
 
 
 def gone_apply_page(store: Store, ws: str, table: str, items: Iterable[Mapping[str, Any]], counts: dict[str, int],
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py F        [100%]
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py:340: in test_an_import_run_whose_ttl_is_no_number_is_no_expiry_and_stops
E   AssertionError: assert (None, None) == ('delta_sourc...s#no_ttl': 1})
E     
E     At index 0 diff: None != 'delta_source_gone'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py::test_an_import_run_whose_ttl_is_no_number_is_no_expiry_and_stops[string]
========================= 1 failed, 1 warning in 1.16s =========================
```

## Green

After `migrate_copy.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.10s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.03s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_migrate_copy_delta_gone.py .        [100%]
========================= 1 passed, 1 warning in 1.05s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An import run whose ttl is no number is no expiry and stops.
- **Real path.** The real M3 delta (scripts/workspaces/migrate_copy.py) against moto's tables, the deployment's project read as the deployment holds it; nothing of the rule under test mocked.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (a ttl that is a string of digits is read as epoch seconds), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 41 as 7.541.00 (at e95dcaafd, tree 4034907d), the first record of this test. The Break, Red and Green above are this run's.
- **Re-recorded** by voc-eval/248 on voc-lead's train 42 (at 90e5b3a68) as 7.541.00: a later carry edited this test's file or its chain, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, taken for voc-eval (voc-lead's 02:00 split of the audit's picks (seed 3103afb7)): a later carry edited this test's file or its chain, which moved its digest.
- **Replayed** by voc-eval/248 on voc-lead's train 47 (at 688a5a0a4) as 7.541.00, a pick of the carry's seeded audit: the support-change record carried this entry, and its own Break, applied to the files as they are now, is red again at the test's own assertion; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d): train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own rule, refitted to today's code (its line moved or was rewritten); the Red and Green above are this run's.
