---
item: 7.613.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_list_reads_the_scopes_profiles_once_for_both_lists
digest: a158eef63ed2280f7c99eee5bfa21f50a1e92dc2b247c5407100b271f849051d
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

The owner's two of 12-17: an erasure of one person by source id can be started in every workspace, a source with no profile included; and an erasure panel left open across M3's move reads the move ag…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_list_reads_the_scopes_profiles_once_for_both_lists
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 tip fc2b52645d923349e0a3b9be8e022dd1a95a614f (tree 16b65fba), the gate's own pinned command. The author's tree was not edited.

## Break

The strict list reading the profiles again. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -3070,1 +3070,1 @@
-            'sources': _whole_sources(scope, profile_ids) if whole_source_in(context, _configured_table()) else [],
+            'sources': _whole_sources(scope, _listed_profile_ids(scope)) if whole_source_in(context, _configured_table()) else [],
```

## Red

```
_________ test_the_list_reads_the_scopes_profiles_once_for_both_lists __________
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:171: in test_the_list_reads_the_scopes_profiles_once_for_both_lists
    assert (read.call_count, answer['sources'], answer['person_sources']) == (
E   AssertionError: assert (2, ['web_ret...example_air']) == (1, ['web_ret...example_air'])
E     
E     At index 0 diff: 2 != 1
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_list_reads_the_scopes_profiles_once_for_both_lists
============================== 1 failed in 1.93s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_the_list_reads_the_scopes_profiles_once_for_both_lists
============================== 1 passed in 1.94s ===============================
```

```
============================== 1 passed in 1.92s ===============================
```

```
============================== 1 passed in 1.92s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (the strict list reading the profiles again).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison gets 2 profile reads where 1 is expected.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
