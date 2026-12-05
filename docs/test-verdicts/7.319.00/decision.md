---
item: 7.319.00
change: kind feature -> plumbing
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 7659a4429
tree: bac58a5881b392d98f1a83daa292cc9c38f3addb
---

## Reasons

The inbox's routes act in a workspace only once the projects seam resolves one (off until the flip); with it off every route is the deployment's, exactly as before, and no mail is routed yet (E2).

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.314.00 at 57e8ed55c (tree f10f3a48). Again here, on
the carry at 7659a4429 with the staged tree a0e6dfca, in a scratch tree equal to it, the 26 tests replayed, each red
on its break and then green 3x. voc-lead's four landing fixes change no behaviour:
- `HELD` is renamed `ALREADY_OURS` inside `claim_inbox`, and the settings route still compares against `CLAIMED`;
- the families sweep places `EMAIL_INBOX#` as kept (`email_inbox_claims`, owner `workspace_id`), as the hard delete
  keeps it;
- the two failed-save tests share a helper, with the same assertions;
- the CDK baseline's hashes are regenerated.
The commit review's should-fix (staged tree bac58a58) changes only a workspace's save. `_address_on` is now the one
rule, for the view and for a save that leaves `address_enabled` out: a row saying on without its claim stays off and
is never claimed again. Its new test, `test_a_caps_save_keeps_off_an_address_whose_row_says_on_without_its_claim`,
is accepted, red on the old rule (the row's flag alone), then green 3x. The 22 moved entries were replayed on it,
two breaks remade where the code moved (the left-out default; the view's rule).
With the seam off, every changed route is the deployment's, as before:
- **The scope.** `_inbox_scope` is `project_scope(event, fresh=True)`, which returns `DEPLOYMENT` before reading
  anything while `RESOLVE` is off. So `GET` and `PUT /settings/email-inbox` read and write `CONFIG_KEY` and the
  deployment's counters, profile and dimensions, as before, and no claim is read or written.
- **The gate.** `require_settings_admin(event, None)` is `require_admin(event)`, the old check.
- **What changes before the flip, none of it a user flow:**
  - the hard delete's settings sweep walks two more partitions (the inbox's settings kind and its counters), both
    empty until a workspace's inbox is written;
  - the completed delete's audit row gains `KEPT`'s `inbox_claim` line;
  - the settings role's one scoped DeleteItem on voc-aggregates also takes `EMAIL_INBOX#*`. Nothing is written in
    voc-workspaces, and there is no new statement or managed policy.
- **Its tests.** At 57e8ed55c, the 24 registered pytest tests were accepted, each red on a break of its own, then green 3x:
  - 11 carried breaks replayed on the redesign;
  - 6 remade where the code moved: the routes list unchecked; no release when off, or only when the body names it;
    no release when the row fails; the claim unconditional; the seam forced on;
  - 7 new: the claim row saying more; the release unconditional; a failed save releasing a claim it did not write;
    the address read on without its claim; no admin check on the read; the kept claim spelled `INBOX#`; the counters
    left out of the sweep.
- **The two CDK tests** (`settings-inbox-claim.test.ts`) are accepted too, each red on a break of its own, then green
  3x: the claim key dropped from the role's scoped DeleteItem; a write on voc-workspaces given back (the withdrawn
  E1's grant).
- **Notes, not blockers:**
  - every caps save with the address off sends one conditional DeleteItem, which does nothing when there is no claim.
    That is one more write per such save, after the flip only (for the load model);
  - `test_the_completed_deletes_record_names_the_kept_claim` pins only the record's text, which is enough for a
    record;
  - the `[put]` and `[feedback-type]` cases of the viewer test run unregistered, by the one-entry rule.
