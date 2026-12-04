---
item: 7.279.00
change: kind feature -> fix
proposed_by: voc-mp-c/author
reviewer: voc-eval/198
sha: 8a248978c
tree: 402f5008dd7c58d5b7d6636cd0554f53739522c5
---

## Reasons

A bug fix of three slips a live run found in the knowledge mapper and its drafts: the mapper's skill (a worked example only as the cited lines show it), write_notes (a subject the store keeps, required) and write_tenets (no commit but the run's in the summary). The fourth (a kept claim of absence) is left out, in the CHANGELOG's Open. Regression tests (test_engineering_kb_findings.py), each red before: test_1_the_mappers_skill_gives_a_worked_example_only_as_the_cited_lines_show_it, test_2_write_notes_refuses_a_note_without_a_subject_and_writes_one_with, test_3_write_tenets_refuses_a_summary_naming_a_commit_that_is_not_the_runs and test_3_a_commit_is_foreign_unless_the_runs_commit_starts_with_it. test_2_the_harness_keeps_no_subject_the_knowledge_store_drops holds the harness's copy of the subject rule to the store's.

Agreed. Behaviour an engineering run gets is wrong and fixed: the harness's write_notes (role_tools.py) refuses a note with no subject the store keeps, and write_tenets (tenets_tools.py) a summary naming another commit, both shipped in the engineering images; the mapper's skill v5 ships through the bundle. Accepted, each red at its own assertion on its rule's break: the subject made optional again; a subject holding an IPv4 address kept (the harness's copy held to the store's); any number of digits kept (the six-digit test, registered here too); the foreign-commit refusal dropped; a prefix of the run's commit read as foreign. test_1 (the skill's worked-example rule) is not recorded: it holds SKILL.md, which the gate does not count as product code, and the shipped bundle (lambda/shared/orchestration_bundle.json), which carries the rule twice (the mapper's instructions and its skill text), so no one-place product break can make it fail; it passes on either copy. That layer is met by the other four. A follow-up: assert the bundle's mapper entries one by one (then a break of either copy reddens it), or let the gate count templates/orchestration, which the bundle is built from.
