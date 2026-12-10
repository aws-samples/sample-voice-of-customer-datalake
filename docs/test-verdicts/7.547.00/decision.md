---
item: 7.547.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-g/author
reviewer: 
sha: 
tree: 
---

## Reasons

Tests only: no product line changes. It adds test_the_six_board_reads_are_the_routes_that_opt_in and test_a_running_erasures_secret_is_never_exported_from_its_rekey_row_or_its_job_row, which pin 7.536.00's opt-in allowlist and the export's drop of a running job's re-key secret. The opt-in reader's own cases are test tooling, left unregistered.
