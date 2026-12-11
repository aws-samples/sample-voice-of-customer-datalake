---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other
digest: 392f85763948e630a57d8e119bde47025cf9774963c77cee47df7a0afa9bfe35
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

A refresh's likely rewording of a kept claim is never flagged as a contradiction and never applied: on a kept machine claim's subject, what is new is flagged when it opposes the kept claim (a negation over shared words, a quantifier of another class, another value on the same anchor, or a word of OPPOSITES); left out when it has no live citation; listed beside the kept claim under "Said again in other words by this refresh (not applied)" when every claim of it is the same fact (a shared value, two shared content words, the same numbers); and flagged as before otherwise. A person's edit is outside the rule. pack.json keeps the rewordings, an older one reads unchanged, the agents' read shows none, and an edit taking the new wording settles it.

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

(a) the polarity rule off.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -224,7 +224,7 @@
     for one in ours:
         for other in theirs:
             shared = one.content & other.content
-            if len(shared) >= MIN_SHARED_WORDS and any((w in one.negated) != (w in other.negated) for w in shared):
+            if False:
                 return True
     words, kept_words = _pooled(c.quantified for c in ours), _pooled(c.quantified for c in theirs)
     if any(w in kept_words and classes != kept_words[w] for w, classes in words.items()):
```

## Red

```
_ test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:265: in test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other
    assert (opposes(NONE_V3.claim, DIVIDE_V1.claim), opposes(DIVIDE_V1.claim, NONE_V3.claim)) == (True, True)
E   assert (False, False) == (True, True)
E     
E     At index 0 diff: False != True
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other
============================== 1 failed in 0.39s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_rewordings_oppose_nothing_either_way_and_the_divide_claims_oppose_each_other
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** The three rewordings oppose nothing either way and are the same fact; the divide pair oppose each other.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break ((a) the polarity rule off), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
