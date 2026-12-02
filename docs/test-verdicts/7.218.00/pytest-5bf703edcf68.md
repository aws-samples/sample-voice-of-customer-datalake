---
item: 7.218.00
test: voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_older_pack_json_reads_unchanged_and_a_new_one_keeps_its_rewordings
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
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_older_pack_json_reads_unchanged_and_a_new_one_keeps_its_rewordings
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake/lambda` and `voc-datalake/scripts` were made equal to the carry's staged tree (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ff5ea2493, the carry's base.

## Break

Pack.json's rewordings never read back.

```diff
diff --git a/voc-datalake/lambda/engineering/knowledge/reduce.py b/voc-datalake/lambda/engineering/knowledge/reduce.py
--- a/voc-datalake/lambda/engineering/knowledge/reduce.py
+++ b/voc-datalake/lambda/engineering/knowledge/reduce.py
@@ -659,7 +659,7 @@
     edits = {note.id: note for kind in KINDS for note in parsed[kind]}
     flagged = _pairs_read(package, data.get('flagged'), edits)
     # (7.218.00) none in a version from before: it reads as it did
-    reworded = _pairs_read(package, data.get('reworded'), edits)
+    reworded = ()
     listed = data.get('packages')
     packages = [p for p in (_package(raw) for raw in (listed if isinstance(listed, list) else [])) if p is not None]
     dropped = _dropped(package, data.get('dropped'))
```

## Red

```
collected 1 item
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py F [100%]
voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py:238: in test_an_older_pack_json_reads_unchanged_and_a_new_one_keeps_its_rewordings
E   AssertionError: assert () == (Flagged(clai...'), since=1),)
E     
E     Right contains one more item: Flagged(claim=Note(kind='convention', package='calculator', claim='percent_of(pct, value) returns value * pct / 100; i...ple.', citations=('calculator/ops.py:24', 'calculator/ops.py:25'), subject='percent_of semantics', author=''), since=1)
E     Use -v to get more diff
FAILED voc-datalake/lambda/engineering/knowledge/test/test_reduce_paraphrase.py::test_an_older_pack_json_reads_unchanged_and_a_new_one_keeps_its_rewordings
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

- **Tests the item.** An older pack.json reads unchanged; a new one keeps its rewordings through a round trip.
- **Real path.** The real `reduce_package`, `apply_edits`, `render`, `to_json`/`from_json`, `opposes` and `same_fact` on in-memory notes: the pure reduce, its own edge (the claims are the b- check's own pairs and literals).
- **Not a tautology.** The expected claims, flags, rewordings and answers are the test's literals, not values the code computed.
- **Fails on the break.** With the break (pack.json's rewordings never read back), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/124 on the carry of voc-mp-b's af408b09a as 7.218.00 (tree 6bd1e186, at ff5ea2493), the first record of this test on this tree: the Break, Red and Green above are this run's.
