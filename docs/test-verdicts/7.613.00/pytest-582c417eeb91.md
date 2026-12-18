---
item: 7.613.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's 7.613.00 carry 1745a8fdfcb99795c833856f5bb036d979acc1d7 (tree 091c182f), the gate's own pinned command. The author's tree was not edited.

## Break

`person_sources` answered empty. In the scratch tree:

```diff
--- a/voc-datalake/lambda/api/settings_handler.py
+++ b/voc-datalake/lambda/api/settings_handler.py
@@ -3071,1 +3071,1 @@
-            'person_sources': _listed_person_sources(scope, profile_ids)}
+            'person_sources': []}
```

## Red

```
_______ test_every_workspace_lists_its_own_person_sources_never_anothers _______
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:120: in test_every_workspace_lists_its_own_person_sources_never_anothers
    assert (acme['sources'], acme.get('person_sources')) == (['web_acme_reviews'], ['web_acme_reviews'])
E   AssertionError: assert (['web_acme_reviews'], []) == (['web_acme_r...cme_reviews'])
E     
E     At index 1 diff: [] != ['web_acme_reviews']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
============================== 1 failed in 1.95s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
============================== 1 passed in 1.88s ===============================
```

```
============================== 1 passed in 1.90s ===============================
```

```
============================== 1 passed in 1.91s ===============================
```

## Reasons

- **tests_item**: the test pins one of 7.613.00 (a person's erasure by source id in every workspace; a stale panel reads the move again)'s rules, the one the break above breaks (`person_sources` answered empty).
- **real_path**: it drives the product's own code (settings_handler.py) with only its store, clock, process or
  transport faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: its comparison of acme's lists gets `([], [])` where `([], ['web_acme_reviews'])` is expected. Read in the deployment's scope it gets the deployment's sources; `sources` given the person list everywhere, acme's own.
- **not_tautology**: the expected values are the test's literals or the product's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Refitted** by voc-eval2/1 at fc2b52645: the Break above is the earlier one's rule on the code as 7.613.00 left it (`person_sources` answered empty, on the line that now takes the route's one profile read); the earlier diff no longer placed.
- **Judged again** by voc-eval2/1 on tree 94c6cc19 at 2038bc33e9628ea472cf609b529ced0d01eb6737 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
