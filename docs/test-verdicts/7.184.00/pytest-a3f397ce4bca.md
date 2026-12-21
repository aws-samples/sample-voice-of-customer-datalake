---
item: 7.184.00
test: voc-datalake/lambda/api/test/test_paste_files_named.py::test_a_redelivered_paste_adds_no_item_and_no_link
digest: 10d542fd0472fba299dfd2f9b0c37c74b53c45b7041a691e840c3ea6ad38fa35
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
sha: 70aceb5cd9e9613eff1765b11ce6f6ffed48688f
tree: 69bf83bb54e30fe296468f5ef8c8620fbc6330ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A paste is imported once: `POST /scrapers/manual/confirm` claims the job with one conditional write before it archives or queues anything, so a second confirm (a retry, a second click, two racing) is refused with a 409 that carries the first import's count and time, and writes no second paste file. A confirm that fails before it writes lets its claim go; one that may have written keeps it until it is stale (15 minutes); a review the queue refused leaves the paste confirmable, each confirm its own run. A pasted review's id carries its job, so each paste's item names its own file.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_paste_files_named.py::test_a_redelivered_paste_adds_no_item_and_no_link
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` was made equal to the author's commit (122fa7d1f, tree above), on Python 3.15.2, one test file at a time. The author's tree was not edited. Recorded at c0f32e83c, where this release's base records are.

## Break

A pasted review's id gets a random part per message, so a redelivered message is a new item.

```diff
diff --git a/voc-datalake/lambda/api/manual_import_handler.py b/voc-datalake/lambda/api/manual_import_handler.py
--- a/voc-datalake/lambda/api/manual_import_handler.py
+++ b/voc-datalake/lambda/api/manual_import_handler.py
@@ -365,7 +365,7 @@
     source_origin = job.get('source_origin', 'unknown')
     source_url = job.get('source_url', '')
     return {
-        'id': f"manual-{job_id}-{idx}",
+        'id': f"manual-{job_id}-{idx}-{uuid.uuid4().hex}",
         'source_platform': 'manual_import',
         'source_origin': source_origin,
         'source_channel': source_origin,  # Use detected source as channel
```

## Red

```
______________ test_a_redelivered_paste_adds_no_item_and_no_link _______________
<scratch>/voc-datalake/lambda/api/test/test_paste_files_named.py:47: in test_a_redelivered_paste_adds_no_item_and_no_link
    assert deliver(_pasted('job-1')) == {'status': 'skipped', 'reason': 'duplicate'}
E   AssertionError: assert {'status': 's...3ed451ec3eb2'} == {'status': 's...: 'duplicate'}
E     
E     Differing items:
E     {'status': 'success'} != {'status': 'skipped'}
E     Left contains 1 more item:
E     {'feedback_id': 'e49415a85fad9890f7a93ed451ec3eb2'}
E     Right contains 1 more item:
E     {'reason': 'duplicate'}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_paste_files_named.py::test_a_redelivered_paste_adds_no_item_and_no_link
============================== 1 failed in 2.06s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_paste_files_named.py::test_a_redelivered_paste_adds_no_item_and_no_link
============================== 1 passed in 2.02s ===============================
```

```
============================== 1 passed in 2.01s ===============================
```

```
============================== 1 passed in 1.99s ===============================
```

## Reasons

- **Tests the item.** A redelivered message of one paste adds no item and no link (a duplicate).
- **Real path.** The real confirm message builder and the real processor `record_handler` over the suite's moto feedback table.
- **Not a tautology.** The expected statuses, codes, counts and files are literals of the test, not values the code under test computed.
- **Fails on the break.** With a new id per message, the redelivery is stored again (line 47).
- **Stable.** Green 3/3 after the restore; no sleep (the claim times are set relative to now).
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Recorded** by voc-eval/91 at voc-lead's carry of 7.164.00 as 7.184.00 (tree b3a2c183, at 5f460b29c): the same break; the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree 69bf83bb at 70aceb5cd9e9613eff1765b11ce6f6ffed48688f (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
