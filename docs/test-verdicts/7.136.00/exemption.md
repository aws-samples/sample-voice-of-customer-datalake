---
item: 7.136.00
change: exemption all no-behaviour ae8bf6928e15
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 15c51a36e
tree: f0e05a15e907bcb8be0d106748cc8f557e48ee9a
---

## Reasons

After the carry (renumbered from 7.138.00 to 7.136.00, onto 15c51a36e): the reason is the one reviewed below (the
same hash). I checked the carried program myself, in a scratch tree at 15c51a36e holding the carried `checks.py`,
`cli.py`, `pytest_static.py`, `resolve.py` and `test_replace.py` (byte-equal with `cmp`). The gate suite was green
(506 passed).

It now also reads `pytest.mark.usefixtures`, which came after my review of eecec557, so I broke it too. Each break
turned named tests in `test_replace.py` red:
- `_usefixtures` seeing nothing: the function's, the class's and the module `pytestmark`'s usefixtures tests;
- the class scope ignored: only `test_register_accepts_a_case_id_given_by_a_params_fixture_in_the_classs_usefixtures`;
- the module `pytestmark` ignored: only `…_in_a_module_pytestmark_usefixtures`;
- any usefixtures name counting as giving cases: the guard,
  `test_register_refuses_a_case_id_when_usefixtures_names_a_fixture_without_params`;
- and again on this tree, any params fixture in the folder counting:
  `test_register_refuses_a_case_id_on_a_test_that_takes_no_params_fixture` and the guard.

Restored byte for byte, the suite was green again (506 passed). The review below, made on eecec557, stands.

Agreed, on the final tree eecec557. Its code is the same in the later staged tree d34b9de2, which only adds these
records. The staged change touches no product root. Its code is the gate program's:
- `scripts/feature_gate/resolve.py`: `case_problems` refuses a case id on a test that is not parametrized, and a
  conftest that is not UTF-8;
- `scripts/feature_gate/pytest_static.py`: the cases the static read cannot see. A case id is allowed for:
  - a params fixture the test takes (`fixtures`, `takes_params`): by argument, through the fixtures it takes, or by
    an autouse fixture;
  - a `pytest_generate_tests` hook (`generates_cases`);
  - a base class (`inherits`).
- `scripts/feature_gate/cli.py`: `_replace` records `replaced_by` and `replaces`;
- `scripts/feature_gate/checks.py`: those keys' shape.

The rest is its tests, the CHANGELOG, docs/feature-tests/README.md, the versions and the stack baseline's version
hashes. So no product suite has anything to run.

I checked it myself in a scratch tree at 3a1f2ad44 holding the staged `checks.py`, `cli.py`, `pytest_static.py`,
`resolve.py` and `test_replace.py` (byte-equal with `cmp`). The gate suite was green (490 passed). Each break turned
named tests in `scripts/feature_gate/test/test_replace.py` red.

The changed allowance (the fixture must be one the test takes):
- any params fixture in the folder enough again (`takes_params` True when any known fixture has params):
  `test_register_refuses_a_case_id_on_a_test_that_takes_no_params_fixture`;
- a fixture's own fixtures not followed: `test_register_accepts_a_case_id_given_by_a_params_fixture_a_fixture_takes`;
- autouse fixtures ignored: `test_register_accepts_a_case_id_given_by_an_autouse_params_fixture`;
- a params fixture never counted: four tests:
  - `…_given_by_a_fixtures_params`;
  - `…_given_by_a_conftests_params_fixture_the_test_takes`;
  - `…_given_by_a_params_fixture_a_fixture_takes`;
  - `…_given_by_an_autouse_params_fixture`.

The earlier breaks, again on this tree:
- `generates_cases` always False: `test_register_accepts_a_case_id_a_conftest_hook_may_give`;
- `inherits` always False: `test_register_accepts_a_case_id_under_a_class_with_a_base`;
- the non-UTF-8 conftest no longer caught: `test_register_refuses_a_case_id_when_a_conftest_above_is_not_utf8`;
- the case-id refusal never firing: `test_register_refuses_a_case_id_on_a_test_that_is_not_parametrized` and
  `…_that_takes_no_params_fixture`;
- `_replace` not writing `replaced_by`/`replaces`: `test_register_replace_records_who_replaced_the_entry_and_what`;
- the `replaced_by` session check dropped: `test_check_refuses_a_replacement_record_that_names_no_session`.
  These last two were run together; each test fails on its own break.

Restored byte for byte, the suite was green again (490 passed). On tree 2008cac6 I also checked the reason's "each
new refusal was red on 3a1f2ad44's program": with the base program under the new tests, exactly the tests of the new
refusals and records failed, and the tests that pin what is still accepted passed.
