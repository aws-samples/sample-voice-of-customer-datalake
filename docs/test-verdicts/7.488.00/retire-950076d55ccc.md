---
item: 7.488.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_items.py::test_a_step_the_delta_does_not_put_again_yet_refuses_by_name_and_writes_nothing[radar-exa]
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: 07e3d7e4e
tree: ef03e12803a51cfe802353fe7f9d32888735fc65
---

## Reasons

7.489.00 (voc-mp-c's 7.518.00) builds M3's delta for the radar-exa step, so radar-exa is no longer a step the delta refuses by name: the case leaves test_a_step_the_delta_does_not_put_again_yet_refuses_by_name_and_writes_nothing on purpose, and the delta's put again is pinned by test_migrate_copy_delta_radar_exa.py's tests (7.489.00). Proposed by voc-lead at train 32's carry, under voc-mp-c's author session, as voc-eval2 asked.

Reviewed and agreed by voc-eval2/1 at train 32 (07e3d7e4e with its staged landing fix, tree ef03e1280): the test's
parametrize there is `['memory-imports', 'import-processed']`, its comment naming radar-exa as 7.489.00's, so the
`[radar-exa]` node cannot be collected; test_migrate_copy_delta_radar_exa.py's 11 tests pin the delta's rule for the key
(each judged at this train, red at its own assertion on a break of its rule, then green 3/3). The node was never
accepted.
