---
item: 7.244.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied
digest: 15eea6f77012eec53328bb13b64b441db2e43ecfd5bb0ba35fce9ebe944a27e7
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

A refreshed claim that is the same fact as a kept one, though 7.218.00's rules read it as opposing, is flagged as differing, not as contradicting: it stays flagged and unapplied, and the mark is kept in pack.json; a contradiction that is not the same fact still reads contradicts, a real one is never said again nor applied, and a rewording that does not oppose is still said again.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 800d303ba, the carry's base.

## Break

A refreshed claim that opposes a kept one contradicts it, the same fact or not (the code before).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -512,7 +512,7 @@
     a contradiction from a rewording, so the pair reads as differing (7.231.00's heading: the approver checks whether
     it adds or replaces): still flagged, with the same weight, never applied and never "said again". Four rules that
     tried to decide it by shared words each missed a real contradiction or opposed a rewording (review rounds)."""
-    return opposes(claim, kept) and not same_fact(claim, kept)
+    return opposes(claim, kept)
 
 
 def _against_each(contradicted: Sequence[Flagged], held: Sequence[Note], since: int) -> list[Flagged]:
```

## Red

```
_______ test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied _______
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py:41: in test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied
    assert [(f.claim.claim, f.opposed) for f in pack.flagged] == [(V10_LAYOUT, False)]
E   AssertionError: assert [('All logic ...ogic.', True)] == [('All logic ...gic.', False)]
E     
E     At index 0 diff: ('All logic lives in calculator/ops.py; __init__.py only re-exports names and holds no logic.', True) != ('All logic lives in calculator/ops.py; __init__.py only re-exports names and holds no logic.', False)
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied
============================== 1 failed in 0.36s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_the_b_checks_module_layout_pair_stays_flagged_and_unapplied
============================== 1 passed in 0.33s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.32s ===============================
```

## Reasons

- **Tests the item.** The b checks module layout pair stays flagged and unapplied.
- **Real path.** The real knowledge reduce (`engineering/knowledge/reduce.py`) over the suite's packs and refreshed claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected marks and outcomes are the test's literals over its own claims, not values computed.
- **Fails on the break.** With the break (a refreshed claim that opposes a kept one contradicts it, the same fact or not (the code before)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/155 on voc-lead's carry of voc-mp-b's 030c9309d as 7.244.00 (tree dead1e20, at 800d303ba), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.244.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
