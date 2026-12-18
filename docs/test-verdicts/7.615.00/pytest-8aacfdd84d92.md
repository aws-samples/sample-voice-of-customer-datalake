---
item: 7.615.00
test: voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_the_owner_list_is_read_a_page_of_entries_per_query_not_one
digest: aa3912213c5de377c0644b08deb2a7a0f29f2a394a3745a84608466bbf39c788
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 2038bc33e9628ea472cf609b529ced0d01eb6737
tree: 94c6cc19314370b60df82b6a76c1bcea497c79db
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The Kiro CLI harness, end to end: a deployment's Kiro key stored from the app (an SSM SecureString the API writes and never reads back), read only by a Kiro session under a policy of its own launch;…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_the_owner_list_is_read_a_page_of_entries_per_query_not_one
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-mp-work's tree (2038bc33e with 7.615.00 applied, unstaged) at 2038bc33e9628ea472cf609b529ced0d01eb6737 (tree 94c6cc19), the gate's own pinned command. The author's tree was not edited.

## Break

One entry a Query (my pre-judge's break towned 0). In the scratch tree:

```diff
--- a/voc-datalake/lambda/jobs/workspace_export/entities.py
+++ b/voc-datalake/lambda/jobs/workspace_export/entities.py
@@ -132,1 +132,1 @@
-RADAR_OWNED_PAGE: Final = 100
+RADAR_OWNED_PAGE: Final = 1
```

## Red

```
_______ test_the_owner_list_is_read_a_page_of_entries_per_query_not_one ________
<scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py:130: in test_the_owner_list_is_read_a_page_of_entries_per_query_not_one
    assert (len(asked), manifest['entities']['radar']['count'],
E   assert (8, 11, 1) == (1, 11, 1)
E     
E     At index 0 diff: 8 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_the_owner_list_is_read_a_page_of_entries_per_query_not_one
============================== 1 failed in 0.99s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/jobs/workspace_export/test/test_radar.py::test_the_owner_list_is_read_a_page_of_entries_per_query_not_one
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

```
============================== 1 passed in 0.97s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.615.00 (the engineering agents on Kiro: a key, its models' listing, the sessions; a workspace's own whole-source erasure)'s rules, the one the break above breaks (one entry a Query (my pre-judge's break towned 0)).
- **real_path**: it drives the product's own code (entities.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its own assertion fails on the break (the Red below).
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
