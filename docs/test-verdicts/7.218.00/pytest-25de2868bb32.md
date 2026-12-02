---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
digest: 579fc81bb518f3aebcca0c5a5a42279cb7ce5eb2f88708769fb558eca31d147d
verdict: ACCEPT
evaluator: voc-eval/124
author: voc-mp-b/author
sha: ff5ea2493
tree: 6bd1e186b1fbabd53ff9d271f3e139866c748eea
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
@@ -181,6 +181,7 @@
     """(7.218.00) Evidence that ``claim`` is ``kept`` in other words, beyond its not opposing it: the two name one same
     value (a number or version, a path, a code identifier), share at least ``MIN_SHARED_WORDS`` content words, and
     name the same numbers (``MAX_RETRIES is 3`` is never ``MAX_RETRIES is 5`` reworded)."""
+    return True
     ours, theirs = _tokens(claim), _tokens(kept)
     values = {w for k, w in ours if k != 'word'}, {w for k, w in theirs if k != 'word'}
     numbers = {w for k, w in ours if k == 'number'}, {w for k, w in theirs if k == 'number'}
@@ -410,8 +411,6 @@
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
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:110: in test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
E   assert ({Note(kind='... does.')], ()) == ({Note(kind='...s.')], [], ())
E     
E     At index 1 diff: [] != [("None of the operations validate their inputs; non-numeric arguments fail only through Python's own operator errors.", 'Only divide() validates its input; add, subtract, multiply and percent_of perform no checks and let Python arithmetic behave as it does.')]
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_the_true_divide_contradiction_is_still_flagged_and_the_cited_claim_kept
========================= 1 failed, 1 warning in 0.28s =========================
```

## Green

After `reduce.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.25s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** The true divide contradiction is still flagged against the cited claim, which stays.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (every new claim on a kept claim's subject is taken for a rewording: _settled asks no opposition, and same_fact holds for any pair), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
