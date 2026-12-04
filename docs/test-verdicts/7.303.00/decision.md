---
item: 7.303.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so the promote, the copy sources and the copy are the deployment's exactly as before (pinned by test_with_the_seam_off_the_copy_and_promote_are_the_deployments_whatever_the_header). With the switch on, the three routes asked in a workspace act in that workspace instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose and no new flow, as every earlier route slice behind the seam is plumbing (7.116.00, 7.123.00, 7.295.00, 7.296.00, 7.302.00). The routes and the promote's gate are proven with the seam on in tests.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.312.00 at 33fc8a178. Again here, on the carry at
bd21202f1 with the staged tree 3ae5d0e2, in a scratch tree equal to it. With the switch off, all three routes are the
deployment's, as before:
- **The scope.** `_workspace()` is the library's `request_scope().workspace`, None while `RESOLVE` is off. So the
  sources list the deployment's library and its projects, the copy and the source lookup read the deployment's rows,
  and the promote copies into the deployment's library.
- **The promote's gate.** `require_library_admin` without a workspace is `require_admin_caller`, the old `_require_admin`,
  still before anything is read. `promote` no longer takes a `workspace`: it reads the request's once, for its gate and
  its keys.
- **`NOT_YET`.** It loses the 3h-S3c family and refuses only a request whose scope is a workspace, which never happens
  while the switch is off.
- **Its tests.** The 13 registered ones are accepted, each red on a break of its own, then green 3x. One case (A's
  viewer who is in the deployment's `admins`) is refused by three walls at once; its record names them, and its break
  takes down the two that stop it.
