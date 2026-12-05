---
item: 7.194.00
test: voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_extract_starts_its_job_in_their_workspace
digest: e9533ea2a96c88f930fcdd29cfb95c5f1402611c6d16037ababf1c715ffca4b2
verdict: ACCEPT
evaluator: voc-eval/228
author: voc-mp-d/author
sha: 1af767042
tree: 447d95b6ca3acc2046d0ba792c4a023ad7938c7a
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

A project's jobs and the Product tab's extract take their workspace (3h-S8, part 1), behind the projects seam: with
`RESOLVE` on, a member's job list and a job's status read their workspace's rows, and the extract starts its
document-generator job there (its row, lock and counters the workspace's, its event naming the workspace). With the
seam off, as in every deployment until the flip, everything is the deployment's as before.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_extract_starts_its_job_in_their_workspace
```

A re-evaluation after the carry: 7.139.00 was accepted on 6f8c7adfb and carried onto 7.193.00 as 7.194.00, with
conflicts merged in `projects_handler.py` and `product_proposals.py`. The command was run on a scratch tree at
5d114b8f9 whose `voc-datalake/lambda` was made equal to the carried staged tree (`diff -rq` empty, caches aside).
`-c`, `--rootdir` and the node id point into that tree (`<scratch>`). Interpreter: CPython 3.15.2.

## Break

Aimed at the carry's merge of `count_extract` (7.135.00's rolling window kept, this release's workspace counters taken): the extract's three counters counted in the deployment's keys whatever the workspace.

```diff
diff --git a/voc-datalake/lambda/shared/product_proposals.py b/voc-datalake/lambda/shared/product_proposals.py
--- a/voc-datalake/lambda/shared/product_proposals.py
+++ b/voc-datalake/lambda/shared/product_proposals.py
@@ -733,6 +733,6 @@
     windows = (EXTRACT_WINDOW, None, None)
     count_once(aggregates, [Counter(key, limit, 'rate_limited', message, window)
                             for (key, limit), window in zip(
-                                extract_counter_keys(project_id, subject, now, workspace=workspace), windows,
+                                extract_counter_keys(project_id, subject, now, workspace=None), windows,
                                 strict=True)],
                now)
```

## Red

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py F                    [100%]
voc-datalake/lambda/api/test/test_jobs_workspace.py:152: in test_a_members_extract_starts_its_job_in_their_workspace
E   AssertionError: assert {'PRODUCTX#PR...d#2026-12-05'} == {'WS#ws_01JC3...X2Y4A5B6C7D8'}
E     
E     Extra items in the left set:
E     'PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#2026-12-05'
E     'PRODUCTX#USER#sub-ed#2026-12-05'
E     'PRODUCTX#PROJECT#proj_20261128090000_aaaa0000#LAST'
E     Extra items in the right set:
E     'WS#ws_01JC3Q8ZK6V7W9X2Y4A5B6C7D8'
FAILED voc-datalake/lambda/api/test/test_jobs_workspace.py::test_a_members_extract_starts_its_job_in_their_workspace
```

## Green

After `product_proposals.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.89s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

```
collected 1 item
voc-datalake/lambda/api/test/test_jobs_workspace.py .                    [100%]
========================= 1 passed, 1 warning in 0.86s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **tests_item**: A's editor's extract is a 202. Its job row is in A's partition (type, starter, A's status index),
  the generator's one event names A, the lock is A's and names the job, every extract counter is under `WS#{A}#`,
  and no row of B or the deployment changes.
- **real_path**: the real route, `_started_job`, the lock and `count_once`'s conditional updates over moto's tables.
  The generator's invoke is the one recorder (the Lambda edge).
- **fails_on_break**: with the counters in the deployment's keys, the counter-prefix set is red at its own assertion.
  The carry's merged keys are visible in the red: `#LAST` is 7.135.00's rolling-window key.
- **not_tautology**: the expected workspace, project, starter and job type are literals or the route's constants.
- **stable_3x**: three green runs. The clock is the real one, but nothing asserted depends on it.
- **runs_in_gate**: a module-level `test_` function in `api/test/` under the testpaths, with no skip mark.
- **Re-recorded** by voc-eval/228 on voc-lead's carry of the five (7.306.00 to 7.310.00) and its landing fixes (tree 447d95b6, at 1af767042): its file or one it imports changed (S12a-2a's 409 for a request naming no workspace, and the landing's suite fixes), which moved its digest. The Break, Red and Green above are this run's.
