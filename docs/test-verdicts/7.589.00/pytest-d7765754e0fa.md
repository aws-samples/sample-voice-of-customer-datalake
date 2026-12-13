---
item: 7.589.00
test: voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_a_cited_only_cursor_with_no_place_in_the_walk_is_refused
digest: a421757c4ac41a2eae8e6927c37a5f4ec290a6ec2d8307b747d2cf0b1b10275d
verdict: ACCEPT
evaluator: voc-eval/248
author: voc-mp-e/3g3c
sha: ad1817090
tree: 87e705c50b340f4664233ffac52dda7db33f68ae
checks:
  tests_item: true
  real_path: true
  fails_on_break: true
  not_tautology: true
  stable_3x: true
  runs_in_gate: true
---

## Item

The engineering bucket's erasure, part B (the owner's "Build it first"; the Mac's answer Q3 of 2026-12-13: an issue's text and its authors' logins are reached through an erased review id; TENETS.md D…

## Command

```bash
bash scripts/pinned.sh python -m pytest -c voc-datalake/pytest.ini --rootdir voc-datalake -p no:cacheprovider --no-cov -q voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_a_cited_only_cursor_with_no_place_in_the_walk_is_refused
```

Every run below is this command, run from the root of a scratch tree whose `voc-datalake` and `scripts` were made equal to train 58's tip, nothing overlaid (the `tree` above), on Python 3.15.2. The author's tree was not edited. Recorded at ad1817090.

## Break

_cited_only_step no longer refuses a cursor whose `at` is not a place in the walk.

```diff
diff --git a/voc-datalake/lambda/jobs/retention/board_ballots.py b/voc-datalake/lambda/jobs/retention/board_ballots.py
--- a/voc-datalake/lambda/jobs/retention/board_ballots.py
+++ b/voc-datalake/lambda/jobs/retention/board_ballots.py
@@ -250,7 +250,7 @@
     def _cited_only_step(self, here: dict[str, Any], people: list[str], only: str | None) -> dict[str, Any] | None:
         """(7.589.00) One step of the engineering runs' walk alone, for an address no account holds (``CITED_ONLY``):
         only a run citing its reviews is reached; the phase's outcome once it ends."""
-        if people or not isinstance(here.get('at'), dict) or only is not None:
+        if people or only is not None:  # voc-eval break
             raise ValueError(_BAD_STATE)   # (the deployment's job only: a workspace's never walks its engineering runs)
         moved = person_walks.scope_step(self._run, self._tables, None, here['at'], self._people, self._usernames,
                                         self._started, self._clock, self._objects)
```

## Red

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py F  [100%]
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:540: in test_a_cited_only_cursor_with_no_place_in_the_walk_is_refused
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py:388: in _refused_cited_only
E   Failed: DID NOT RAISE ValueError
FAILED voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py::TestTheRulesPartBAdds::test_a_cited_only_cursor_with_no_place_in_the_walk_is_refused
========================= 1 failed, 1 warning in 0.37s =========================
```

## Green

After `board_ballots.py` was copied back and compared byte-identical:

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

```
collected 1 item
voc-datalake/lambda/jobs/retention/test/test_engineering_citations.py .  [100%]
========================= 1 passed, 1 warning in 0.33s =========================
```

(The one warning is the hypothesis plugin's note, the same on every test of the suite.)

## Reasons

- **Tests the item.** A cited only cursor with no place in the walk is refused.
- **Real path.** The real retention handler's engineering phases (lambda/jobs/retention/engineering_actors.py, engineering_citations.py, engineering_lineage.py, board_ballots.py) run over moto's tables and bucket, and M2's own script; only the clock and the directory are stand-ins.
- **Not a tautology.** The expected keys, outcomes and reasons are the test's literals or rows and objects read back, not values the code under test computed.
- **Fails on the break.** With the break (_cited_only_step no longer refuses a cursor whose `at` is not a place in the walk), the test fails at its own assertion.
- **Stable.** Green 3/3 after the restore; no clock or sleep.
- **Runs in the gate.** `brief` resolved the node; the file holds no skip or xfail mark.
- **Judged** by voc-eval/248 on voc-lead's train 58 as 7.589.00 (at ad1817090 with its staged landing fix, tree 87e705c5), the first record of this test. The Break, Red and Green above are this run's. Pre-judged GO by voc-eval/248 on 6345dfc4f, 7af58d4a7 and 93b3aaf01 (as 7.606.00, working), on this same break.
