---
item: 7.119.00
change: exemption all no-behaviour f5e73f5e4940
proposed_by: voc-lead-3h/gate-base
reviewer: voc-eval/11
sha: 31cd8ce0d
tree: 762cb7edd5a81bb758a963369c4c7522cf93f573
---

## Reasons

Agreed. The staged change touches no product root. Its code is the gate program's (`scripts/feature_gate/cli.py`
`_gate_files` and `_read_base`, `scripts/feature_gate/gitio.py` `read_base`'s `worktree`), plus the CHANGELOG, the
versions and the stack baseline's version hashes, so no product suite has anything to run.

I checked it myself in a scratch tree holding the staged `cli.py`, `gitio.py` and `test_cli.py` (the rest of the
gate package byte-identical to the staged tree's). `scripts/feature_gate/test/test_cli.py` was green. With
`read_base`'s condition put back (`and not on_top` removed), the new
`test_a_change_on_top_of_a_base_ref_at_head_is_compared_against_head` was red at its own assertion: the output still
said "comparing against HEAD's first parent". With the opposite break (always on top), the three existing tests that
pin the parent path went red: `test_a_base_ref_at_head_compares_against_heads_parent`,
`test_in_ci_a_base_ref_at_head_always_compares_through_heads_parent` and
`test_a_base_at_head_without_a_parent_is_loud_and_fails_strict`. So a tree is still never compared with itself, and a
change staged on top of HEAD is checked against HEAD.

The rule as written: only the gate's own files (the registry slices, the allowed list, package.json) decide "on top".
A change on top that touches product code only keeps the older and stricter path through HEAD's parent.
