---
item: 7.244.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_real_contradiction_is_never_said_again_nor_applied[logic-in-init]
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q 'voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_real_contradiction_is_never_said_again_nor_applied[logic-in-init]'
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` was made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at 800d303ba, the carry's base.

## Break

The opposition lexicon loses `no` (7.218.00's rules changed).

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -78,7 +78,7 @@
 #: (7.218.00) What tells an opposing claim from a rewording (``opposes``). English only: the claims a mapper writes
 #: are English (mapper.SYSTEM), and a claim in another language opposes nothing it does not share a value with.
 #: (a) Negations, counted per clause.
-NEGATIONS: Final = frozenset({'not', 'no', 'never', 'none', 'nothing', 'neither', 'nor', 'without', 'cannot'})
+NEGATIONS: Final = frozenset({'not', 'never', 'none', 'nothing', 'neither', 'nor', 'without', 'cannot'})
 #: (b) Quantifiers by class; a quantifier governs the next content word.
 QUANTIFIERS: Final = {
     **dict.fromkeys(('all', 'every', 'each', 'always'), 'all'),
```

## Red

```
___ test_a_real_contradiction_is_never_said_again_nor_applied[logic-in-init] ___
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py:70: in test_a_real_contradiction_is_never_said_again_nor_applied
    assert [f.claim.claim for f in pack.flagged] == [refreshed]
E   AssertionError: assert [] == ['All logic l...ds no logic.']
E     
E     Right contains one more item: 'All logic lives in calculator/ops.py; __init__.py holds no logic.'
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_real_contradiction_is_never_said_again_nor_applied[logic-in-init]
============================== 1 failed in 0.34s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_opposes_claims.py::test_a_real_contradiction_is_never_said_again_nor_applied[logic-in-init]
============================== 1 passed in 0.32s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

```
============================== 1 passed in 0.31s ===============================
```

## Reasons

- **Tests the item.** A real contradiction is never said again nor applied.
- **Real path.** The real knowledge reduce (`engineering/knowledge/reduce.py`) over the suite's packs and refreshed claims; nothing of the rule under test mocked.
- **Not a tautology.** The expected marks and outcomes are the test's literals over its own claims, not values computed.
- **Fails on the break.** With the break (the opposition lexicon loses `no` (7.218.00's rules changed)), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/155 on voc-lead's carry of voc-mp-b's 030c9309d as 7.244.00 (tree dead1e20, at 800d303ba), the first record of this test: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.244.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
