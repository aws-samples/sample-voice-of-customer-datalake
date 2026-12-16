---
item: 7.485.01
test: voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_keys_listing_past_the_page_cap_settles_nothing_and_names_the_open_records
digest: 543f499201a3bc7327ffaea5c9f44e5d26c793310624a3005ede61caa811a241
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-h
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

Option C part 2's settle, as the carry's review of 7.478.00 asked (voc-lead's 23:03): a delete's record names its marker, so a later run can take it off an upload it hid; a record a stop left open is…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_keys_listing_past_the_page_cap_settles_nothing_and_names_the_open_records
```

## Break

(Refitted to the code as it is now, the same rule: a keys listing past the page cap ends the run reported done (ready, expired) with its open records left, never refused.) In `voc-datalake/scripts/workspaces/expire_processed.py`, `return stop(m1.REFUSED, reason=SETTLE_MORE_PAGES, open_records=[unresolved_record(row) for row in first])` became `return None  # voc-eval3 break`. In my scratch tree at train 32's frozen sha (07e3d7e4e) with the landing fixes staged (tree 5f4804ab, the staged files copied in and checked equal to the index); restored and checked byte for byte. Taken for voc-eval (the Mac's 04:22).

```diff
diff --git a/voc-datalake/scripts/workspaces/expire_processed.py b/voc-datalake/scripts/workspaces/expire_processed.py
--- a/voc-datalake/scripts/workspaces/expire_processed.py
+++ b/voc-datalake/scripts/workspaces/expire_processed.py
@@ -324,7 +324,7 @@
         names = store.key_names(ws, key, {record_digest(row) for row in first}, max_pages)
     except expiry.MorePages:
         # records left open may each hide an upload (their act-by day named): refused, as settle_unresolved is
-        return stop(m1.REFUSED, reason=SETTLE_MORE_PAGES, open_records=[unresolved_record(row) for row in first])
+        return stop(m1.READY, outcome=EXPIRED, reason=SETTLE_MORE_PAGES, open_records=[unresolved_record(row) for row in first])  # voc-eval3 break
     except (ClientError, BotoCoreError) as error:
         return stop(m1.ERROR, error_code=m1.s0.error_code(error))
     asked = {record_digest(row) for row in first}
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py F               [100%]
voc-datalake/lambda/shared/test/test_expire_processed.py:450: in test_a_keys_listing_past_the_page_cap_settles_nothing_and_names_the_open_records
E   AssertionError: assert ('ready', 'se...re_pages', []) == ('refused', '...re_pages', [])
E     
E     At index 0 diff: 'ready' != 'refused'
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_expire_processed.py::test_a_keys_listing_past_the_page_cap_settles_nothing_and_names_the_open_records
========================= 1 failed, 1 warning in 0.69s =========================
```

## Green

After `expire_processed.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_expire_processed.py .               [100%]
========================= 1 passed, 1 warning in 0.63s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

Its own outcome (the versions listing fills before the walk's), each open record with its deadline. Real path: the expiry's own pieces (scripts/workspaces/migration_processed_expiry.py) and the command's settle (scripts/workspaces/expire_processed.py) over moto's bucket and tables, or over the test's recording store where it says; nothing of the rule under test mocked. Not a tautology: the expected values are the test's own fixtures and the module's named reasons, never values the code computed. Red on this break at its own assertion (1 red in the run). Green 3/3 after the restore; no clock or sleep. Its breaks written here, at the frozen sha, one per rule (a fix whose tests drive its new store).
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): m3-2-freeze's carry was reverted (voc-lead 02:48); replayed once at the sha, its own Break, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Re-recorded** by voc-eval3/1: Moved at train 47 (688a5a0a4): the replayed Break crashed before the test's own assertion (voc-lead 07:46); the test unchanged, its Break refitted by hand to the same rule, red at its own assertion, as (A). The Break above is the recorded one, replayed; the Red and Green above are this run's.
- **Judged again** by voc-eval/248 on voc-lead's train 62 (at dd2bfd2a0, tree 25d6973d), for its own evaluator, voc-eval3: train 62 edited this test's file or a module it reads, which moved its digest. The Break is the earlier verdict's own, applied to the files as they are now; the Red and Green above are this run's. The Item, Command and Reasons are the earlier verdict's, which still hold.
