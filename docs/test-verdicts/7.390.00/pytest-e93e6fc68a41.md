---
item: 7.390.00
test: voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_every_source_a_job_files_its_records_under_is_reserved
digest: 1c2cf8a7f8d6d3fbb4301917095b0e4232dbddd173e5e4b3941a421f2e2f19c0
verdict: ACCEPT
evaluator: voc-eval/244
author: voc-mp-e/author
sha: de1b9b9d9
tree: ac79cf733585e7e2699cc942537962c962e6faa9
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

7.338.00's follow-ups, the three it named: one field name for one action on the platform's records, the other record sources reserved, and the scraper with no name whose URL's host took a reserved id.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_every_source_a_job_files_its_records_under_is_reserved
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake`, `docs` and `scripts` were made equal to train 15's frozen tip (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at de1b9b9d9.

## Break

Only `asks` is reserved as a job's record source again (the base's list).

```diff
diff --git a/voc-datalake/lambda/shared/source_profiles.py b/voc-datalake/lambda/shared/source_profiles.py
--- a/voc-datalake/lambda/shared/source_profiles.py
+++ b/voc-datalake/lambda/shared/source_profiles.py
@@ -138,10 +138,7 @@
 #: shared/participants_erasure.py, a participant's erasure) and ``agent_memory_person`` (voc-engineering,
 #: engineering/agent_memory/erasure.py, a person erased from the agents' memory). Refused as the whole-file ids are: a
 #: new one only, a stored one kept.
-RECORD_SOURCE_IDS: Final = frozenset({
-    'asks', 'participant', 'memory', 'agent_memory_person', 'workspace_projects', 'deployment_projects',
-    'workspace_members', 'prioritization', 'unknown',
-})
+RECORD_SOURCE_IDS: Final = frozenset({'asks'})
 #: The ids of an app's own source, under which a job files its records beside that app's items' (7.338.00's
 #: follow-up): ``feature_requests`` (the boards: jobs/retention/boards.py ``BOARDS_SOURCE``, whose raw copies an admin
 #: opts in to by saving a ``feature_requests`` profile, shared/feature_requests_raw.py) and ``feedback_form`` (the
```

## Red

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py F    [100%]
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py:95: in test_every_source_a_job_files_its_records_under_is_reserved
E   AssertionError: assert (['agent_memo...zation', ...]) == ([], ['agent_...zation', ...])
E     
E     At index 0 diff: ['agent_memory_person', 'deployment_projects', 'memory', 'participant', 'prioritization', 'unknown', 'workspace_members', 'workspace_projects'] != []
E     Use -v to get more diff
FAILED voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py::test_every_source_a_job_files_its_records_under_is_reserved
========================= 1 failed, 1 warning in 0.51s =========================
```

## Green

After `source_profiles.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.47s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

```
collected 1 item
voc-datalake/lambda/shared/test/test_source_profile_reserved_ids.py .    [100%]
========================= 1 passed, 1 warning in 0.48s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** Every source a job files its records under is reserved.
- **Real path.** The real code under test (the retention worker's erasures through its handler over moto, the source profiles' save rules, the scrapers API's own routes): nothing of the rule under test mocked.
- **Not a tautology.** The expected values, keys, counts and outcomes are the test's literals or rows read back from moto, not values the code under test computed.
- **Fails on the break.** With the break (only `asks` is reserved as a job's record source again (the base's list)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/244 on voc-lead's train 15 as 7.390.00 (at de1b9b9d9, tree ac79cf73), the first record of this test at its landing number: the Break, Red and Green above are this run's.
