---
item: 7.302.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so every library route reads and writes exactly the deployment's rows as before (pinned by test_with_the_seam_off_the_library_is_the_deployments_whatever_the_header). With the switch on, the eight library routes asked in a workspace serve that workspace's company persona library instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose and no new flow, as every earlier route slice behind the seam is plumbing (7.116.00, 7.121.00, 7.123.00, 7.295.00, 7.296.00). The routes and the gate are proven with the seam on in tests.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.311.00 at b2c95a0af and its rebuild be1a4238e. Again
here, on the carry at bd21202f1 with the staged tree 3ae5d0e2, in a scratch tree equal to it. With the switch off,
every changed route is the deployment's, as before (since 7.304.00, staged above it, the library's regenerate is
threaded with the avatars: its test is now `test_the_librarys_avatar_regenerate_is_threaded_with_the_avatars`):
- **The scope.** `request_scope()` is the middleware's `held_scope`, `DEPLOYMENT` while `RESOLVE` is off. So the
  library's list, its container check and the bound ops (edit, note, lookup, avatar signing) get `workspace=None`, the
  deployment's library, as before.
- **The gates.** `require_library_admin` without a workspace is `require_admin_caller`, the old `_require_admin`.
  `_shows_admin` without a workspace is `acts_as_admin`, the old rule for `can_edit` and the jobs' admin fields.
- **`NOT_YET`.** The eight library routes leave it, and the library's regenerate moves to 3h-S6. `NOT_YET` refuses only
  a request whose scope is a workspace, which never happens while the switch is off.
- **Its tests.** The 17 registered ones are accepted, each red on a break of its own, then green 3x. The breaks:
  - a route left out of the family, or the regenerate filed under the wrong slice;
  - the one 404 turned into the deployment's library;
  - the list in the deployment's scope, or the deployment's personas listed beside a workspace's;
  - the deployment's `admins` let into the gate, or any member let in;
  - the edit or the lookup bound to the deployment;
  - the container made in the deployment's scope;
  - the admin view shown to every member, or audited on a read;
  - the gate's branch chosen on the membership;
  - the avatars signed in the deployment's scope;
  - the generator's event without its workspace;
  - the library switched on alone ahead of the flip.
- **One note, not a blocker:** the gate's explicit `request_caller().delegated` check can't be shown alone through the
  route. The resolver caps a delegated caller at editor, so `admin_bypass` already refuses it (see
  pytest-0c83bff38d27.md).
