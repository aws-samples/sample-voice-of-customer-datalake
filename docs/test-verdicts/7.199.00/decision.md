---
item: 7.199.00
change: kind feature -> fix
proposed_by: voc-mp-d/author
reviewer: voc-eval/102
sha: 747e4d4af
tree: cfad9b02cbae661eae4c82d54ae160e63d4ab803
---

## Reasons

7.163.00 is a fix, the follow-up 7.160.00 named: a project's delete wrote its audit row last and best effort (a failure only logged), after marking the project deleted, and since 7.160.00 a finished delete answered everyone 404, so a lost row could never be written. No new route or feature: the row is written once (record_delete_once, a deterministic key) at the decision, right after the fence and before any sweep, and a deployment admin's retry of the same DELETE on a finished delete writes only the missing row, saying it is late. Its proof is 10 registered cases red on 96526a894 at their own assertions (test_project_delete_audit_row.py's 8, the admin's retry in test_admin_deleted_project_404.py, the gate's finished case in test_project_gate.py), and 3 registered pins of the 404 kept everywhere else (green there, as they should be).

Reviewed again on the carry onto 7.198.00 (747e4d4af): the carried lambda and docs change is 9f0dbd847's line for line (478 changed lines), only the release numbers renumbered (7.160.00 to 7.198.00, 7.163.00 to 7.199.00). Its 14 registered cases were re-run here on their behaviour breaks, each red at its own assertion, then green 3/3. So were the earlier items' tests whose digests it moved: 7.148.00's 13, 7.197.00's 6 and 7.198.00's gate cases. So the first review holds.
