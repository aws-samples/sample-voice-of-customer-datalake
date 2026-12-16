---
item: 7.603.00
test: voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_undos_participant_tokens_scan_takes_its_own_page_cap
digest: ad6a7737d33179eb1ff73123d6a8d3881bc7691db354ed6c96d87c9c0984ab54
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-e/3g3c
sha: a6d0f373d
tree: a760b4aa18a9285824a69b6e20a335b9908f3938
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_undos_participant_tokens_scan_takes_its_own_page_cap
```

Every run below is this command, run from the root of a scratch tree whose files were made equal to voc-lead's carry of train 62, dd2bfd2a0 (tree 25d6973d), the gate's own pinned command. The author's tree was not edited.

## Break

The undo's participant-tokens Scan pages under M1's max_pages instead of its own scan_pages, so the sized walk (max_pages 2, three one-row pages) stops at the page cap and the capped one (max_pages 100) runs further. In the scratch tree:

```diff
--- a/voc-datalake/scripts/workspaces/migration_unroute.py
+++ b/voc-datalake/scripts/workspaces/migration_unroute.py
@@ -257,1 +257,1 @@
-    _pages(replace(walk, max_pages=walk.scan_pages), lambda cursor: walk.store.routes.scan_page(
+    _pages(walk, lambda cursor: walk.store.routes.scan_page(  # voc-eval2 break
```

## Red

```
________ test_the_undos_participant_tokens_scan_takes_its_own_page_cap _________
<scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py:292: in test_the_undos_participant_tokens_scan_takes_its_own_page_cap
    assert (sized.get('status'), sized.get('unrouted')) == ('ready', 3)
E   AssertionError: assert ('stopped', 0) == ('ready', 3)
E     
E     At index 0 diff: 'stopped' != 'ready'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_undos_participant_tokens_scan_takes_its_own_page_cap
============================== 1 failed in 0.62s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/shared/test/test_migration_routes_participant_tokens.py::test_the_undos_participant_tokens_scan_takes_its_own_page_cap
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.59s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

## Reasons

- **tests_item**: the test pins one of train 62 (M3's code)'s rules, the one the break above breaks (the undo's participant-tokens Scan pages under M1's max_pages instead of its own scan_pages, so the sized walk (max_pages 2, three one-row pages) stops at the page cap and the capped one (max_pages 100) runs further.).
- **real_path**: it drives the product's own code (migration_unroute.py) with only its store, clock or transport
  faked by the test's own fakes; what it asserts is that code's answer.
- **fails_on_break**: with the break above it fails at its own assertion: assert (sized.get('status'), sized.get('unrouted')) == ('ready', 3)  (in the test function itself; or the capped assert on the line before it, also in the test function)
- **not_tautology**: the expected values are the test's literals or the server's own constants, not values the code
  under test computes for itself; the break changes only the product line above.
- **stable_3x**: three green runs alone, on the tree as it is (the break restored from a byte copy, compared equal).
- **runs_in_gate**: a pytest test the gate's own command runs, named by itself.
- **Judged again** by voc-eval2/1 on tree a760b4aa at a6d0f373d (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
