---
item: 7.284.00
test: voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_listing_is_capped_and_says_how_many_it_left_out
digest: 17313fbe02006c1f6433ea2a1294f468607afc3d2fa91b4e244ac57f10f7727f
verdict: ACCEPT
evaluator: voc-eval2/1
author: voc-mp-b/author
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

The Tenets flow's understander reads every package's approved knowledge pack (`read_pack`, the board's `knowledge_packages` and `knowledge` ops): only the Tenets draft task (a step asserting tenets.recorded) may read beyond its own paths, only its run's connection, approved packs only, fenced as data, at most 50 packages listed (saying how many were left out) and 200,000 bytes a pack (refused whole above it); its opening names the packages when its skill offers read_pack; a refusal is said, a board failure raised; no other role has read_pack.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_listing_is_capped_and_says_how_many_it_left_out
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 59c4b8712, the carry's base.

## Break

The packages' listing is not capped at 50.

```diff
diff --git a/voc-datalake/lambda/engineering/board/api.py b/voc-datalake/lambda/engineering/board/api.py
--- a/voc-datalake/lambda/engineering/board/api.py
+++ b/voc-datalake/lambda/engineering/board/api.py
@@ -580,7 +580,7 @@
         if not self._drafts_tenets(caller.run_id, task):
             raise BoardError('forbidden', 'only the Tenets flow\'s draft task lists the repository\'s packages')
         listed = self._packaged(caller.run_id)
-        return {'packages': list(listed[:MAX_TENETS_PACKAGES]), 'more': max(0, len(listed) - MAX_TENETS_PACKAGES)}
+        return {'packages': list(listed), 'more': max(0, len(listed) - MAX_TENETS_PACKAGES)}
 
     def _knowledge(self, caller: Caller, body: Mapping[str, Any]) -> dict[str, Any]:
         if self.knowledge is None:
```

## Red

```
___________ test_the_listing_is_capped_and_says_how_many_it_left_out ___________
<scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py:116: in test_the_listing_is_capped_and_says_how_many_it_left_out
    assert (status, len(body['packages']), body['more']) == (200, MAX_TENETS_PACKAGES, 7)
E   assert (200, 57, 7) == (200, 50, 7)
E     
E     At index 1 diff: 57 != 50
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_listing_is_capped_and_says_how_many_it_left_out
============================== 1 failed in 0.63s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/board/test/test_tenets_knowledge.py::test_the_listing_is_capped_and_says_how_many_it_left_out
============================== 1 passed in 0.61s ===============================
```

```
============================== 1 passed in 0.60s ===============================
```

```
============================== 1 passed in 0.58s ===============================
```

## Reasons

- **Tests the item.** The listing is capped and says how many it left out.
- **Real path.** The real board API (`engineering/board/api.py`), the harness's knowledge tool and opening (`runtime/harness/knowledge_tools.py`, `converse_loop.py`), its board client and role table, over the suite's board store and transports; nothing of the rule under test mocked.
- **Not a tautology.** The expected statuses, listings and texts are the test's literals over its own board and packs, not values computed.
- **Fails on the break.** With the break (the packages' listing is not capped at 50), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/204 on voc-lead's carry of voc-mp-b's f2a9da2ab as 7.284.00 (tree 4d22fb4e, at 59c4b8712), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.284.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
