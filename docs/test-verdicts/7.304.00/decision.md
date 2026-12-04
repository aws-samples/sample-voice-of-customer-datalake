---
item: 7.304.00
change: kind feature -> plumbing
proposed_by: voc-mp-c/author
reviewer: voc-eval2/1
sha: bd21202f1
tree: 3ae5d0e2a8d959c2621b13a0e28d46780a93aae7
---

## Reasons

No behaviour change on a deployment with the projects' switch off (every deployment unless built with `-c workspacesNative=true`, 7.294.00): RESOLVE is False, so no request or job names a workspace, nothing is written or signed under ws/{ws}/avatars/, and both regenerate routes are the deployment's exactly as before (pinned by test_with_the_seam_off_a_regenerate_is_the_deployments_whatever_the_header). The deploy does add, in every deployment, one CloudFront cache behaviour (/ws/ws_{26 ?}/avatars/*, signed as /avatars/*) and IAM grants on ws/ws_{26 ?}/avatars/* to the projects, persona generator and importer roles; with the switch off nothing reaches them. With the switch on, a workspace's personas get avatars of their own and the two routes act in the workspace instead of 7.294.00's 409 not_per_workspace_yet, the switch's purpose and no new flow, as every earlier slice behind the seam is plumbing (7.297.00, 7.298.00, 7.302.00, 7.303.00). Proven with the seam on in tests.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.313.00 at 90e147e40. Again here, on the carry at
bd21202f1 with the staged tree 3ae5d0e2, in a scratch tree equal to it. With the switch off nobody sees a change:
- **The routes.** Both regenerates take the middleware's scope, `DEPLOYMENT` while `RESOLVE` is off, so the persona
  check, the job row and its event are the deployment's, as before.
- **The worker.** The avatar's assist work now runs `per_workspace` in its job's workspace. A job names a workspace
  only through `_job_event` and `_started_assist`, from the request's seam scope, so none does while the switch is off.
- **Generation and import.** The lifted skip makes avatars only for a job whose event names a workspace. Both jobs
  start only from `projects_handler` (`_start_persona_generation`, `_start_persona_import`, both through
  `_job_event`), so none names a workspace while the switch is off: no image is billed or stored under `ws/`.
- **Signing.** `get_avatar_cdn_url` signs a workspace's key only for a reader in that workspace. The readers pass the
  request's scope (the routes' and the chat context's), None while the switch is off, and the deployment's reader
  still never signs a `ws/` key. The stream (`avatar-url.ts`) never signs a workspace avatar itself: it keeps one only
  while the API's signature is current, and drops a `ws/` `s3://` key.
- **What every deployment gets.** One CloudFront behaviour (`/ws/ws_{26 ?}/avatars/*`, signed as `/avatars/*`) and
  IAM grants on `ws/ws_{26 ?}/avatars/*`, as the reason says. These are dormant: no object exists under that prefix,
  and nothing signs one, until the switch.
- **Its tests.** The 16 registered ones are accepted, each red on a break of its own, then green 3x. One break each:
  - a route left out;
  - the work not per workspace;
  - the one 404 turned into the deployment's;
  - a META found in any scope;
  - the library lookup bound to the deployment;
  - the job row under the deployment's project;
  - the work, the answer's signing or the chat context's signing in the deployment's scope;
  - the sweep taking any scope's key;
  - a reader signing any scope's key;
  - the signature under `/avatars` or with no path check;
  - the old skip back;
  - the library gate skipped;
  - the avatars switched on alone ahead of the flip.
- **The tests this release renamed.** The four accepted 7.227.00 and 7.237.00 entries that pinned the old skip
  (`test_workspace_avatar_skip.py::test_a_workspaces_persona_asks_for_no_image_and_writes_nothing`, the importer's
  `..._makes_no_avatar_through_the_real_wrapper`, the generator's `..._get_no_avatar_and_the_image_generator_is_never_called`
  and `..._avatar_step_counts_no_failure_and_reports_no_avatar_progress`) left the registry at the carry. Accepted and
  never rejected, they needed no retire record. Their replacements are registered under the same items and accepted
  here, each red on its own break: the importer's and the generator's avatar in the workspace's scope, and the avatar
  step's skip put back. The fourth's replacement is this release's own
  `test_a_workspaces_persona_is_generated_in_its_workspace`.
