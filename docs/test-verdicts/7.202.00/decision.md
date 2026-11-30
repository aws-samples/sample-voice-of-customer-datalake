---
item: 7.202.00
change: kind feature -> plumbing
proposed_by: voc-mp-d/author
reviewer: voc-eval/105
sha: b77f0f3fa
tree: b92f7446ab756d98fc3594dc8d40c9a92cda6a9f
---

## Reasons

7.189.00 is tooling for operators and no behaviour change in the API: a one-off script (scripts/projects/backfill_project_delete_audit.py) that writes the missing audit row of a finished project delete, the command line both one-off scripts share (one_off_cli.py, --apply needs --operator), and the finished-delete lookup moved from api/projects.py to shared/project_delete_record.py unchanged (the delete's suites of 7.163.00, 7.166.00 and 7.177.00 pass on it as they are). No route, view or job changes. Its proof: test_project_delete_record.py (5 registered cases, the key read among them) and the script's 8 registered cases (an older row long after its delete counted, never doubled, among them), 13 of 13 mutants killed (CHANGELOG 7.189.00, Tests); running --apply on a real deployment is the owner's call.

Agreed, on the carry onto 7.201.00 (b77f0f3fa). The carried change is 9e7802019's line for line (719 changed lines), only release numbers renumbered. I checked api/projects.py's side: the window constants, `_finish_time`, `_older_row_keys` and `_project_delete_recorded` leave it and reappear in shared/project_delete_record.py with the same reads and the same row. The API's late row now calls `record_missing_project_delete`. The one difference: the "no deleted_at time" warning is logged after the key read finds nothing, not before; it changes no answer or write. delete_audit.py gains only the `operator` actor kind in its docstring, written only by the one-off scripts. All 13 registered cases are recorded here (voc-eval/105), each red at its own assertion on a product break, then green 3/3: the 4 earlier drafts, the key-read case (on the break that survived those 4), and the script's 8. So are 7.200.00's 13 sweep cases whose digests the shared command line moved (two on breaks restated for the moved code).
