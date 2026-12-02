---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

An edit never settles a rewording.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -485,8 +485,7 @@
     # a dropped claim an edit now says again (or replaces) is no longer listed as dropped
     dropped = tuple(n for n in pack.dropped if (n.kind, n.key) not in agreed and n.id not in replaced)
     # (7.218.00) a likely rewording is settled by an edit that takes its wording or replaces the claim it rewords
-    reworded = tuple(f for f in pack.reworded if (f.claim.kind, f.claim.key) not in agreed
-                     and f.edit.id not in replaced and f.edit.id not in superseded)
+    reworded = pack.reworded
     return replace(pack, documents={kind: tuple(sorted(claims, key=_order)) for kind, claims in documents.items()},
                    flagged=flagged, dropped=dropped, dropped_since=pack.dropped_since if dropped else 0,
                    reworded=reworded)
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:245: in test_an_edit_taking_the_new_wording_settles_the_rewording
E   AssertionError: assert ((Flagged(cla...='admin-1'),)) == ((), (Note(ki...='admin-1'),))
E     
E     At index 0 diff: (Flagged(claim=Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100; its docstring gives the example percent_of(15, 200) == 30.', citations=('calculator/ops.py:23', 'calculator/ops.py:24', 'calculator/ops.py:25'), subject='percent_of semantics', author=''), edit=Note(kind='convention', package='calculator', claim='percent_of(p
E     
E     ...Full output truncated, use '-vv' to show
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_edit_taking_the_new_wording_settles_the_rewording
========================= 1 failed, 1 warning in 0.27s =========================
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
========================= 1 passed, 1 warning in 0.24s =========================
```

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py . [100%]
========================= 1 passed, 1 warning in 0.24s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** An edit taking the new wording, replacing the kept claim or added, settles the rewording.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (an edit never settles a rewording), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
