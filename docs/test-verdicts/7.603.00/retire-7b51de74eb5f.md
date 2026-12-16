---
item: 7.603.00
change: retire voc-datalake/lambda/shared/test/test_migrate_cutover_apply.py::test_run_apply_without_the_gaps_acknowledgement_is_refused_naming_it_before_any_read
proposed_by: voc-lead
reviewer: voc-eval/248
sha: 9295af1b4
tree: 7e5594318910efe2d208b76bef9c8e7b85731feb
---

## Reasons

7.606.00 removed --accept-erasure-panel-gap: (e4)'s follow-up closed TENETS.md D5's gap (the erasure panels send each erasure where the server takes it once moved), as the owner's (c) said its release would. The flag this test pinned is gone; the command line's checks now are 7.606.00's test_run_apply_hold_needs_no_acknowledgement_of_the_erasure_panels_gap (run --apply --hold goes on to M1's dry run) and test_the_removed_gap_flag_stops_the_command_line_before_any_read (a runbook line that still passes the flag exits 2 before any read).
