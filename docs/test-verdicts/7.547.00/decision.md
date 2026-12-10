---
item: 7.547.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-g/author
reviewer: voc-eval2/1
sha: 3fe4e1720
tree: ce6e795515e61a649f60569b83625ee5d3213a41
---

## Reasons

Tests only: no product line changes. It adds test_the_six_board_reads_are_the_routes_that_opt_in and test_a_running_erasures_secret_is_never_exported_from_its_rekey_row_or_its_job_row, which pin 7.536.00's opt-in allowlist and the export's drop of a running job's re-key secret. The opt-in reader's own cases are test tooling, left unregistered.

Agreed by voc-eval2/1 at train 44 (3fe4e1720, tree ce6e7955). Its commit (7a371c372) changes three test files, the
CHANGELOG and the registry only: no product line moves, so nothing a person or a job does changes. Its two registered
tests pin behaviour that already shipped: 7.536.00's opt-in allowlist is red when a POST route opts in to the public
read, and 7.535.00's drop of a running job's re-key secret from the export is red when the export keeps `rekey_key`.
Each is red at its own assertion, then green 3/3. The opt-in reader's own cases are test tooling and stay unregistered
(voc-lead's (a), 17:35). So no-behaviour.
