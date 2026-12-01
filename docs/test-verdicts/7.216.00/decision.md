---
item: 7.216.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval/121
sha: 67141373a
tree: e02d94eddff464e512deaa74b05228e84aa02d39
---

## Reasons

7.216.00 changes no behaviour a person asks for. It repairs an Understand run leaving a package undrafted and unreported when its mapper typed the root `.` (or no package) to write_notes: the Mac's b- check of 7.213.00, run 01M8SDYJ, where the `tests` shard got no draft. The harness wrote those notes under the root's key, and the run's end rightly never reads that key as the package's own.

The regression test is test_engineering_harness_main.py::test_a_mappers_tool_server_writes_its_notes_under_its_tasks_package_which_the_runs_end_reads[the-root]:
- With write_notes' package taken from the model, as on the parent, it is red at its own assertion: the key's package is `.`, not `tests`.
- On the parent itself it fails before that, with a TypeError: TaskBrief has no shard.

The other tests hold the seams:
- the claim's shard taken as a plain path only (test_engineering_board_client.py, [a-package]), and the same refusal where the tool server and a continuation read it (test_a_shard_that_is_not_a_plain_path_is_never_taken_by_a_tool_server_or_a_continuation, [a-newline]);
- the run's end naming a mapper task whose notes are not under its package;
- the session path's `.` notes attributed to their package (test_understand.py's drafts test, red at its claim set with the attribution off), with a root-labelled note about code outside the package still dropped;
- parse_notes' root_is_own taking only a root label.

Agreed. The change is product code (the harness's brief, tool environment and write_notes; the mapper and
parse_notes; the run's end), 120c2b530's lines, and it repairs a defect seen on a live run, so the kind is fix. I
judged the regression test on the break above (write_notes takes the typed package, `package = typed`). It went red at
its own assertion, on line 442: the task's progress says `wrote 1 notes`, not that the `.` it was given was
overridden. The key's package is the same `package`, so the two move together; the key's check after it isn't reached
on this break. Green 3/3 after the restore. Accepted by voc-eval/121 on this tree.

Each of the seven other tests went red at its own assertion on a one-line break of the rule it holds, and on no other
of the eight breaks. The one exception is the citation-drop test, held by two layers: the mapper's narrowed rules and
the session's read-back package rules. It is red only with both widened to any path, and green on each alone.
