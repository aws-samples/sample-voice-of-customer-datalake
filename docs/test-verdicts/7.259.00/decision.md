---
item: 7.259.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-d/author
reviewer: voc-eval/173
sha: 66e4308c9
tree: cd6aa5ad95314909ca37524d0547948d46304109
---

## Reasons

Registry lines and their entry: 7.241.00 gains two registered tests, both written in 7.241.00, for the project gate's audits of a member platform admin's elevation, which voc-eval found unpinned: test_the_admin_bypass_itself_audits_a_members_elevation_and_refuses_without_one[viewer] (admin_bypass) and test_a_viewer_creating_a_project_is_audited_and_refused_without_an_audit (membership_edits). No code, route, data or UI changes; nothing a user gets.

Agreed. `git diff --cached --stat HEAD` is the registry, CHANGELOG, this record, the version files and the baseline: no code or test. The two tests it registers under 7.241.00 are accepted there, each red at its own assertion: the admin bypass with no audit row (`project_access._holds_admin_bypass`'s `record_elevation()` dropped), which closes my 7.241.00 gap; and a viewer member platform admin's create let through with no audit row (`membership_edits`' `record_elevation()` dropped; also red when no audit can be written and the create goes on).
