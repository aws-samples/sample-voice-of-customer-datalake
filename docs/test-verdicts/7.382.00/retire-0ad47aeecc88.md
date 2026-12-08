---
item: 7.382.00
change: retire voc-datalake/lambda/shared/test/test_migration_families_placed.py::test_the_participants_settings_are_a_named_personal_blocker[board_audience]
proposed_by: voc-mp-b/author
reviewer: voc-eval3/1
sha: a38210c7d30065b31094f17136ad139c8763f80a
tree: 65a450f7e79e2d810e0b20d1324c45a7c86c52a4
---

## Reasons

7.481.00 (working, voc-mp-b) gives the participants' SETTINGS rows their workspace form and an M2 step, so they are no longer a blocker: this test pinned SETTINGS / board_audience as the personal blocker participant_settings, which is no longer so. Its successor in the same file, test_the_participants_settings_move_and_the_boards_audience_is_rebuilt, pins the new placement (engagement moves, board_audience is rebuilt, any other row of the partition a personal blocker, participant_settings_other). The rule it guarded (the audience may list addresses, so it is personal) is kept there.
