---
item: 7.483.00
change: retire voc-datalake/lambda/shared/test/test_migration_mark_guard.py::test_with_no_default_at_all_only_the_guard_is_read
proposed_by: voc-mp-e/m3
reviewer: voc-eval3/1
sha: 740b2ee67d10e00388c7fb8af9e69e862619880e
tree: 1b6b4f4fa64ff5445b17c40386d4edb929c7b4f9
---

## Reasons

7.496.00 supersedes the rule this test pins: with no default at all, migrating_default now reads the guard and then the freeze (two reads), and under the freeze and a mark raises FaultyGuard (GuardAndMarkFaulty for a malformed mark), failing closed instead of reading as no default, which let a deployment erasure miss default's copies (D5, D8; 7.483.00's review F-1 and S-1, voc-lead's (a)). Its replacements, in test_migration_mark_guard_row.py, are registered under 7.496.00 and red when the raise is taken out.
