---
item: 7.233.00
test: voc-datalake/lambda/shared/test/test_stream_read_keys_cases.py::test_the_stream_reads_the_partitions_shared_builds[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
digest: 043b30a500093c8249e1de06a0fe7dd665c3f8c006015a248e655df6c0bb17c7
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-d/author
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

In a workspace the assistant's search_feedback and get_source_run read that workspace's own rows, only for a verified member; the stream's key builders match shared/'s, both held to one cases file (`schemas/stream-read-keys-cases.json`).

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/shared/test/test_stream_read_keys_cases.py::test_the_stream_reads_the_partitions_shared_builds[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda`, `lib` and `schemas` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 4554281b7, the carry's base.

## Break

shared/ builds the deployment's run partition in a workspace too.

```diff
diff --git a/voc-datalake/lambda/shared/run_rows.py b/voc-datalake/lambda/shared/run_rows.py
--- a/voc-datalake/lambda/shared/run_rows.py
+++ b/voc-datalake/lambda/shared/run_rows.py
@@ -47,7 +47,7 @@
 
 def source_run_partition(scope: WorkspaceScope | None, source: str) -> str:
     """A source's run partition: ``SOURCE_RUN#{source}``, or ``WS#{ws}#SOURCE_RUN#{source}`` in ``scope``."""
-    return f'SOURCE_RUN#{source}' if scope is None else source_run_pk(scope, source)
+    return f'SOURCE_RUN#{source}'
 
 
 def scraper_run_partition(scope: WorkspaceScope | None, scraper_id: str) -> str:
```

## Red

```
_ test_the_stream_reads_the_partitions_shared_builds[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8] _
<scratch>/voc-datalake/lambda/shared/test/test_stream_read_keys_cases.py:31: in test_the_stream_reads_the_partitions_shared_builds
    assert built == (case['date_partition'], case['feedback_id_partition'], case['source_run_partition'])
E   AssertionError: assert ('WS#ws_01JC3...#web_reviews') == ('WS#ws_01JC3...#web_reviews')
E     
E     At index 2 diff: 'SOURCE_RUN#web_reviews' != 'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8#SOURCE_RUN#web_reviews'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_stream_read_keys_cases.py::test_the_stream_reads_the_partitions_shared_builds[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
============================== 1 failed in 0.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_stream_read_keys_cases.py::test_the_stream_reads_the_partitions_shared_builds[ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8]
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

```
============================== 1 passed in 0.39s ===============================
```

## Reasons

- **Tests the item.** The stream reads the partitions shared/ builds: for the cases file's workspace case, shared/'s date, by-id and source-run partitions are the ones the stream's builders are held to.
- **Real path.** The real `shared.feedback_partitions` and `shared.run_rows` builders over a real `WorkspaceScope`, read against the repository's own cases file; nothing mocked.
- **Not a tautology.** The expected partitions are the cases file's literals, not values computed by the builders.
- **Fails on the break.** With the break (shared/ builds the deployment's run partition in a workspace too), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/141 on voc-lead's carry of voc-mp-d's 781b23e7d as 7.233.00 (tree 384e6311, at 4554281b7), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.233.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
