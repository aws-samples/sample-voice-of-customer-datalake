---
item: 7.201.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/104
sha: a77548637
tree: 979fec2c6d2818188b78afdabb9b7e6431f1ab58
---

## Reasons

7.177.00 is a fix: a retry of a project's stopped delete could set a delete another run had finished back to 'deleting' (api/projects.py _start_project_deletion's mark was conditioned only on the META existing), losing the finished state when the retry then stopped. No new route or behaviour: the mark now refuses a 'deleted' META and the delete takes its existing finished path. Its proof is 2 regression cases with two writers interleaved (test_project_delete_finished_race.py), red on 6b3037df5 at their own assertions, and a pin of the fence's answer for a finished META (test_projects_mutation_1_1265.py).

Reviewed again on the carry onto 7.200.00 (a77548637): the carried lambda change is aa6ac76d7's line for line (157 changed lines), only the release numbers renumbered (7.163.00 to 7.199.00, 7.177.00 to 7.201.00). The fence pin, whose digest the carry moved, was re-run here on its behaviour break, red at its own assertion, then green 3/3. The two race cases still hold as recorded. So the first review holds.
