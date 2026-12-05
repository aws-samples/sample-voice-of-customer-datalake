---
item: 7.322.00
change: kind feature -> plumbing
proposed_by: voc-mp-i/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

Behind the projects' switch (off by default; RESOLVE): with it off no route, row, object or answer changes, except the cost attribution: the deployment's design refresh and website capture now count their Bedrock calls and log lines to the deployment (`DEPLOYMENT`, the `DEPLOYMENT#COST` rows) instead of `UNATTRIBUTED`, a measurement fix with no user flow. With it on, a workspace admin's existing website reference routes and its repository references' logo render work in the workspace through the same routes, page and capture function the deployment uses, the capture reading, storing and recording in the workspace its event names; the unit and CDK cases pin it (five registered: four pytest, one vitest, beside the slice's other cases listed in the CHANGELOG). As 7.313.00, 7.320.00 and 7.321.00, plumbing.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.341.00 at cf6e0f298 (tree b4e46f39), where I held my
signature because the Reasons did not name the cost attribution. Again here, on the train at c92ac348a (tree f9877e61),
where they do, in a scratch tree equal to it. With the switch off:
- **The routes.** The website reference's refusal in a workspace is gone. The deployment's add, refresh and
  archive are as before; the refresh's event names a workspace only from the request's resolved membership, which is
  none while `RESOLVE` is off.
- **The capture and the render** read, store and record in the event's scope: the deployment's when the event names
  none, exactly as before.
- **The one change with the switch off is the cost attribution.** The deployment's design refresh and website capture
  count their Bedrock calls and log lines to `DEPLOYMENT` instead of `UNATTRIBUTED`, as the Reasons now say: a
  measurement fix, no user flow.
- **The IAM.** The capture role may put one workspace id's `logo_preview_*` and `icons_*`, and read and update its
  design-system partition (`StringLike`, one id). The deployment's partitions match exactly as before (no wildcard).
- **Its tests.** All 5 are accepted, each red on a break of its own, then green 3x:
  - the capture storing a workspace's downloaded logo under the deployment's prefix;
  - the capture reading the deployment's row;
  - the render storing the drawn logo under the deployment's prefix;
  - the event without its workspace;
  - the capture's S3 put widened to the workspace's whole design prefix.
- **Coverage note, not a blocker:** no registered test covers a workspace capture's rendered-logo branch
  (`stored_logo` with `workspace=`).
