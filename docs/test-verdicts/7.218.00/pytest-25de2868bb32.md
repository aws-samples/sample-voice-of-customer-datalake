---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

Every new claim on a kept claim's subject is taken for a rewording: _settled asks no opposition, and same_fact holds for any pair.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -189,6 +189,7 @@
     """(7.218.00) Evidence that ``claim`` is ``kept`` in other words, beyond its not opposing it: the two name one same
     value (a number or version, a path, a code identifier), share at least ``MIN_SHARED_WORDS`` content words, and
     name the same numbers (``MAX_RETRIES is 3`` is never ``MAX_RETRIES is 5`` reworded)."""
+    return True
     ours, theirs = _tokens(claim), _tokens(kept)
     values = {w for k, w in ours if k != 'word'}, {w for k, w in theirs if k != 'word'}
     numbers = {w for k, w in ours if k == 'number'}, {w for k, w in theirs if k == 'number'}
@@ -444,8 +444,6 @@
     for subject in dict.fromkeys(n.subject for n in held):
         kept = [n for n in held if n.subject == subject]
         new = [n for n in mapped if n.subject == subject and (n.key, n.subject) not in before]
-        if any(opposes(n.claim, k.claim) for n in new for k in kept):
-            continue
         # (asked only here: an opposed subject's refreshed citations are never checked)
         live = [n for n in new if _live(n, check)]
         matched = {n.key: next((k for k in kept if same_fact(n.claim, k.claim)), None) for n in new}
```

## Red

```
_ test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept _
<scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:110: in test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
    assert _outcome([DIVIDE_V1], [NONE_V3]) == _flagged(DIVIDE_V1, NONE_V3)
E   assert ({Note(kind='... does.')], ()) == ({Note(kind='...s.')], [], ())
E     
E     At index 1 diff: [] != [("None of the operations validate their inputs; non-numeric arguments fail only through Python's own operator errors.", 'Only divide() validates its input; add, subtract, multiply and percent_of perform no checks and let Python arithmetic behave as it does.')]
E     Use -v to get more diff
FAILED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
============================== 1 failed in 0.38s ===============================
```

## Green

Restored from a byte copy (byte-equal to the staged file), then three runs of the command alone:

```
PASSED <scratch>/voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
============================== 1 passed in 0.35s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

```
============================== 1 passed in 0.34s ===============================
```

## Reasons

- **Tests the item.** The true divide contradiction is still flagged against the cited claim, which stays.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (every new claim on a kept claim's subject is taken for a rewording: _settled asks no opposition, and same_fact holds for any pair), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
- **Judged again** by voc-eval2/1 on tree a543effe at 688a5a0a4 (a file in the test's chain changed in a later carry, so its digest moved): the Break above, applied again to the merged code, and its Red and Green are that run's, in a scratch tree equal to the author's. The Item, Command and Reasons are the earlier verdict's, which still hold.
- **Re-recorded** by voc-eval2/1 on voc-lead's train 47 (at 688a5a0a4) as 7.218.00, taken for voc-eval (voc-lead's 02:54 (A) shares): a later carry edited this test's file or its chain, which moved its digest.
