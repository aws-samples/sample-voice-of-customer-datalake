---
item: 7.613.00
test: voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
digest: f82cb9885ab2a10a3dc0689b08d5bbcdf47c9cb617c79b307d0e522ed0050083
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-g/author
sha: 1745a8fdfcb99795c833856f5bb036d979acc1d7
tree: 091c182ff00887fee02750d2e6244799a5db9e7d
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
@@ -3034,1 +3034,1 @@
-            'person_sources': person_sources}
+            'person_sources': []}
```

## Red

```
_______ test_every_workspace_lists_its_own_person_sources_never_anothers _______
<scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py:118: in test_every_workspace_lists_its_own_person_sources_never_anothers
    assert (acme['sources'], acme.get('person_sources')) == ([], ['web_acme_reviews'])
E   AssertionError: assert ([], []) == ([], ['web_acme_reviews'])
E     
E     At index 1 diff: [] != ['web_acme_reviews']
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
============================== 1 failed in 9.72s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/api/test/test_default_whole_source_erasure_route.py::test_every_workspace_lists_its_own_person_sources_never_anothers
============================== 1 passed in 9.18s ===============================
```

```
============================== 1 passed in 8.43s ===============================
```

```
============================== 1 passed in 4.05s ===============================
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
