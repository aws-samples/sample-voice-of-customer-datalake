---
item: 7.111.00
change: exemption all no-behaviour bf9d62656b64
proposed_by: voc-lead-3h/gate-vitest
reviewer: voc-eval/2
sha: e5f7803d6f617ab2729079477e34791569380bed
tree: c975e27bf14108a3a23775efa75fd2548ca2052f
---

## Reasons

Agreed. The staged change touches no product root. Its code is one line of `scripts/feature_gate/resolve.py`
`command` (the vitest `-t` pattern keeps the registry's ` > ` join), plus its docstring, the CHANGELOG, the versions
and the stack baseline's version hashes, so no product suite has anything to run. I checked the fix myself in a
scratch tree. The fixed brief for 7.110.00's vitest entry "the slug default, reserved for new workspaces > is a slug
problem in the create check" prints `-t '^the slug default, reserved for new workspaces > is a slug problem in the
create check$'`, and that command ran the test (`Tests 1 passed | 4 skipped (5)`); before the fix the same entry's
command reported `Tests 5 skipped (5)`. The gate program's own suite
(`scripts/feature_gate/test/test_resolve.py`) is green with the fix. With the one changed line put back to the space
join, its two new tests,
`test_a_vitest_command_matches_the_name_vitest_reports` and
`test_a_vitest_title_with_regex_and_shell_characters_is_escaped_and_quoted`, both go red at their asserts (`'^Widget
counts$'` against `'^Widget > counts$'`). The regression is pinned where the code lives, and the features step runs
that suite.
