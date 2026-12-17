---
item: 7.612.00
test: voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yield_across_a_page_boundary_resumes_at_the_next_pages_first_part
digest: e00942d507a66c91d3c119e98b1ad2ea192dc4a87f7f8cd471243e2c29f5bdba
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-d/author
sha: 387aff953
tree: 2bcdc771c35a0abd96996227938679cc687bd7ce
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

3h-M3, the owner's item 1, release (ii): the operator's command that starts 7.611.00's erase_gone_copies, its docs and M3's runbook step.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yield_across_a_page_boundary_resumes_at_the_next_pages_first_part
```



## Break

A yield leaves the cursor where the last record left it, not at the unread record.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/gone_copies.py b/voc-datalake/lambda/jobs/retention/gone_copies.py
--- a/voc-datalake/lambda/jobs/retention/gone_copies.py
+++ b/voc-datalake/lambda/jobs/retention/gone_copies.py
@@ -303,7 +303,7 @@
                     # as M2's steps do before a page (so only while a next record exists: after the last, the finish
                     # frees it), first, so a waiter never waits on a hand-over that still holds it; the hand-over
                     # frees it and the next invocation waits for it back (``_lock_back``)
-                    run['page'], run['part'] = page, part
+                    pass  # voc-eval break
                     run[YIELDED] = True
                     return False
                 if not self.time_left():
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py F      [100%]
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py:1084: in test_a_yield_across_a_page_boundary_resumes_at_the_next_pages_first_part
E   AssertionError: assert {'family': 's... 1, 'part': 1} == {'family': 's... 2, 'part': 0}
E     
E     Omitting 1 identical items, use -vv to show
E     Differing items:
E     {'page': 1} != {'page': 2}
E     {'part': 1} != {'part': 0}
E     Use -v to get more diff
FAILED voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py::test_a_yield_across_a_page_boundary_resumes_at_the_next_pages_first_part
========================= 1 failed, 1 warning in 0.48s =========================
```

## Green

After `gone_copies.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.42s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_erase_gone_copies.py .      [100%]
========================= 1 passed, 1 warning in 0.43s =========================
```

## Reasons

- **Tests the item.** A yield across a page boundary resumes at the next pages first part.
- **Real path.** Drives the real code under test; only the edges named in the test are faked.
- **Not a tautology.** The expected values are the test's literals or rows read back, not values the code under test computed.
- **Fails on the break.** With the break (a yield leaves the cursor where the last record left it, not at the unread record), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- Recorded by voc-eval/248 on voc-lead's carry of voc-mp-d's 66430ec0c and ebee79d46 at 387aff953. The break is the one this test was pre-judged on (GO).
