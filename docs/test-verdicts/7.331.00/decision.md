---
item: 7.331.00
change: kind feature -> plumbing
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: c92ac348a
tree: f9877e613d9b0839a347874122bdcdf655a64535
---

## Reasons

No email reaches a workspace until its admins turn its address on (7.319.00), which needs the projects seam (off until the flip); the deployment's email is decided as before.

Review (voc-eval2/1), agreed: kind plumbing. First read as 7.329.00 at 1b80e1dbe (withdrawn for E1's redesign). Again
here, rebuilt at 94eb9a6a3 (tree 7a73cf47) on 7.319.00, in a scratch tree equal to it. Before the flip no claim can
exist: only a workspace's admins write one, through E1's routes behind the seam. So the worker decides every email as
before:
- **The decision.** `targets` gives the deployment each alias and each local part no workspace claims
  (`route_inbox` answers None), and an email with no recipient at the domain, as before. With `WORKSPACES_TABLE` unset,
  every email is the deployment's without a read.
- **The settings.** `_address_on` now also needs the inbox deployed, which only a workspace's request reaches.
- **Its tests.** All 26 are accepted, each red on a break of its own, then green 3x:
  - 20 of E2's earlier breaks replayed on the rebuild;
  - 5 new: the claim ignored (all mail the deployment's); no claim decided for no one; a malformed claim looked up
    as a workspace; the inbox check inverted, or dropped;
  - the CDK test: the worker given every read of voc-workspaces.
  Three of the new ones are red as an exception inside their assertion (None has no `ws`; `Unroutable`; a
  `ValueError` where `Unroutable` is expected), as each record says.
- **Notes, not blockers (for the load model, now: the worker runs live):**
  - every email adds one consistent GetItem on voc-aggregates per recipient local part that is not an alias, and a
    claiming workspace's META read only when one is claimed;
  - a failed claim read fails the email, which SQS brings back, where before nothing was read.
- **Deploy:** the ingestion, API and processing stacks (the upgrade note), with no change to what a person sees until
  the flip.
- **On the train** as 7.331.00 (first judged as 7.344.00 at 94eb9a6a3): every record replayed at c92ac348a (tree f9877e61), in a scratch tree equal to it, each test red on its break again, then green 3x, and accepted.
  The three routing tests' registered digest predates voc-lead's carry; they are recorded at their current one.
