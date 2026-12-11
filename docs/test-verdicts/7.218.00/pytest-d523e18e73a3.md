---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

The same fact without the same numbers.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -195,7 +195,7 @@
     content = ({w for k, w in ours if k != 'word' or w not in _LISTED},
                {w for k, w in theirs if k != 'word' or w not in _LISTED})
     return (bool(values[0] & values[1]) and len(content[0] & content[1]) >= MIN_SHARED_WORDS
-            and numbers[0] == numbers[1])
+            and True)
 
 
 def _pooled(parts: Iterable[Mapping[Any, frozenset[str]]]) -> dict[Any, set[str]]:
```

## Red

```
_ test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:323: in test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers
    assert not same_fact('MAX_RETRIES is 5 in retry.py.', 'MAX_RETRIES is 3 in retry.py.')   # (another number)
    ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
E   AssertionError: assert not True
E    +  where True = same_fact('MAX_RETRIES is 5 in retry.py.', 'MAX_RETRIES is 3 in retry.py.')
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_same_fact_needs_a_shared_value_two_shared_words_and_the_same_numbers
============================== 1 passed in 0.36s ===============================
```

```
============================== 1 passed in 0.52s ===============================
```

```
============================== 1 passed in 0.35s ===============================
```

## Reasons

- **Tests the item.** The same fact needs a shared value, two shared content words and the same numbers.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (the same fact without the same numbers), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
