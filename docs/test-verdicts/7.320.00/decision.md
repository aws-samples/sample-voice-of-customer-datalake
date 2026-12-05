---
item: 7.320.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off no route, row, object or answer changes, so no user flow is new. With it on, a workspace admin's existing archive of a design reference also deletes that reference's read copies under the workspace's own prefix and records it in the workspace's audit, which the unit and CDK cases pin (two pytest, one vitest). The policy-size check's synth fix changes a test only. As 7.313.00 (part 2a), plumbing.

Review (voc-eval2/1), agreed: kind plumbing. Read at 5bb2488ce (tree dc78302a), in a scratch tree equal to it. With the
switch off, the archive is the deployment's, as before:
- **The deployment's path.** `_delete_reference_copies(table, ref_id, None)` lists and deletes the same keys as
  before (`icons_prefix(None)`, `preview_key(..., workspace=None)`, `svg_preview_key(..., workspace=None)`), and records
  through `record_delete` with the same kind. A workspace's branch is reached only when the request resolves one,
  never while `RESOLVE` is off.
- **The IAM.** The settings role's one version-delete statement also names
  `ws/{one id}/company-context/design/logo_preview_*` and `.../icons_*` (`WORKSPACE_DESIGN_PREFIX` joins
  `TENANT_PREFIXES`). The audit's PutItem on `AUDIT#WS#*` is the resolution policy's, already attached: no new
  statement.
- **The size checks.** memory-agents-stack.test.ts and api-stack-mcp.test.ts now synthesize with
  `committedFeatureFlags()`, so they measure the merged policy every deploy builds. A test change only; the limits are
  unchanged.
- **Its tests.** All 3 are accepted, each red on a break of its own, then green 3x:
  - a workspace's copies deleted only in the deployment (7.313.00's rule put back);
  - S3's refusal swallowed;
  - the delete grant widened to the workspace's whole design prefix.
  The 7 moved 7.313.00 tests are re-recorded here, each red on its earlier break and green 3x.
- **The retire record** (7.313.00, `retire-6327f432054e.md`) is not needed. The test it retires was accepted, not
  rejected, and the gate asks a retire record only for a rejected test (as 7.300.00's, dropped). Its replacement is
  red on 7.313.00's rule: the first break above.
- **Notes, not blockers:**
  - after the flip, a workspace's archive makes one ListObjectsV2, one versioned delete batch and one audit PutItem,
    as the deployment's does (for the load model);
  - a failed audit put after the delete is a 500. A retry deletes nothing and records it, but with no retry the copies
    are gone and the workspace's audit has no row of it.
- **On the train** as 7.320.00 (first judged as 7.335.00 at 5bb2488ce): every record replayed at c92ac348a (tree f9877e61), in a scratch tree equal to it, each test red on its break again, then green 3x, and accepted.
  Its 503 test now pins the attempt recorded before the delete (7.323.00's rule); its record is restated, and its break (S3's refusal swallowed) is still red. My load note on the audit order is answered by 7.323.00.
