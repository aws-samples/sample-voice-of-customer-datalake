---
item: 7.130.00
change: exemption all no-behaviour b3df02fe3890
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: b311be402
tree: 8b1545ac59c820ca3c856fd110ab83d1152e7af3
---

## Reasons

After the carry (renumbered from 7.134.00 to 7.130.00, onto b311be402): the exemption's reason is the one I reviewed
(the same hash). `cli.py`, `pytest_static.py`, `resolve.py`, `planted.py` and `test_replace.py` are byte-equal to the
files I broke, `test_cli.py` carries the same 9-line hunk onto the new base, and the gate suite on the carried tree
is green (488 passed). My review below, made on 4da2f9c23 at tree d50dcfcb, stands.

Agreed. The staged change touches no product root. Its code is the gate program's: `scripts/feature_gate/cli.py`
(`register --replace`: `_replaceable`, `_same_test`, `_replace`), `scripts/feature_gate/resolve.py` (`case_problems`,
`collect_command`) and `scripts/feature_gate/pytest_static.py` (`parametrized` and its helpers). The rest is its
tests, the CHANGELOG, docs/feature-tests/README.md, the versions and the stack baseline's version hashes. So no
product suite has anything to run, and `register` cannot name a test under `scripts/feature_gate/test/` (outside
`voc-datalake/`, the pytest rootdir).

I checked it myself in a scratch tree at 4da2f9c23 holding the staged `cli.py`, `resolve.py`, `pytest_static.py`,
`planted.py`, `test_cli.py` and `test_replace.py` (byte-equal with `cmp`). The gate suite was green (476 passed). Each
of six breaks turned named tests in `scripts/feature_gate/test/test_replace.py` red:

- an accepted entry made replaceable: `test_register_replace_refuses_an_accepted_entry` and
  `test_register_replace_refuses_an_entry_that_names_only_a_verdict`;
- a rejected one made replaceable: `test_register_replace_refuses_an_ever_rejected_entry` and
  `test_register_replace_refuses_an_entry_marked_for_a_rewrite`;
- the author-root check dropped: `test_register_replace_refuses_another_roots_test`;
- the old author not kept: `test_register_replace_keeps_the_old_entrys_author`;
- `_same_test` made a no-op: `test_register_refuses_a_second_case_of_a_registered_test_function`;
- `case_problems` accepting a bare name: the four `test_register_refuses_a_bare_name_…` tests (literal, computed,
  class-level and module `pytestmark` parametrize).

Restored byte for byte, the suite was green again (476 passed). The reason's numbers hold too: with the base
program (4da2f9c23's `cli.py`, `resolve.py`, `pytest_static.py`) under the new tests, `test_replace.py` gives 18
failed and 2 passed, twenty tests (the named one and nineteen more, eighteen red).

One reading to keep in mind, as the docstring says: `parametrized` is static. A fixture's `params`, a
`pytest_generate_tests` hook or an inherited parametrize are not seen, and a bare name is then accepted, never
wrongly refused. That errs on the side the evaluator's own run catches (a bare name runs several cases, so a Green
block cannot show "1 passed").
