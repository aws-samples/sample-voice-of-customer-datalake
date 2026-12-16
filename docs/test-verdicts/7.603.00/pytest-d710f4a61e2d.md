---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs
digest: 14dc8210b8f64c3d6d115fda189d400e697711e37dc66882abff493c6e96353c
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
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

M3's code (train 62, the owner's yes of 12-14 20:25; voc-lead's 20:26): the pieces run --apply --hold and resume --apply need before their refusal is lifted.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The participant-tokens route is handed the run's max_pages instead of its own scan_pages cap, so it gets 100 not 7. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migrate_opening.py
+++ b/voc-datalake/scripts/workspaces/migrate_opening.py
@@ -134,1 +134,1 @@
-        return routes.route_participant_tokens(store, default, key, **{**common, 'max_pages': steps.scan_pages})
+        return routes.route_participant_tokens(store, default, key, **{**common, 'max_pages': steps.max_pages})  # voc-eval2 break
```

## Red

```
_ test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs _
<scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py:354: in test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs
    assert steps.pages == {**dict.fromkeys(ROUTE_FUNCTIONS, 100), 'participant-tokens': 7}
E   AssertionError: assert {'tokens': 10...ts': 100, ...} == {'tokens': 10...ts': 100, ...}
E     
E     Omitting 6 identical items, use -vv to show
E     Differing items:
E     {'participant-tokens': 100} != {'participant-tokens': 7}
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs
============================== 1 failed in 0.53s ===============================
```

## Green

Restored from a byte copy (byte-equal to the committed file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migrate_opening.py::test_the_participant_tokens_route_takes_its_own_page_cap_and_every_other_route_the_runs
============================== 1 passed in 0.51s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.85s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the participant-tokens route is handed the run's max_pages instead of its own scan_pages cap, so it gets 100 not 7.).
- **real_path**: it drives the product's own code (migrate_opening.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert steps.pages == {**dict.fromkeys(ROUTE_FUNCTIONS, 100), 'participant-tokens': 7}  (in the test function itself)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
