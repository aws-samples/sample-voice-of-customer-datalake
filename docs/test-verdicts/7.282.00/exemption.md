---
item: 7.282.00
change: exemption e2e live-only 8980b2320b09
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/202
sha: 87d34be8c
tree: 7afc98981dce3cfc6e60532e652d0d8a78173dc4
---

## Reasons

Agreed. The reason's digest is 8980b2320b09. What the item changes is which model the deployed chat stream calls for a
caller in the e2e group. No page shows a model id, and the dev mock does not model the profile, so no browser test can
tell. The rule is pinned at unit level, run.model-profile.test.ts driving runAssistant, each case red at its own
assertion on its break: an e2e user's chat on the deployment's chat model, and its fallback along the deployment's
chain (both red with the fallback reading the profile for another surface); every other surface kept on Haiku 5.5, and
the profile's one log line only when a profile applies (both red with no surface profiled). The Python, CDK and docs
changes are comments only.

The live check it names closes it. On b- after a deploy that holds it, an e2e user's chat run logs the deployment's
chat model with no "model profile applied" line for surface chat, and a plan step still logs the profile's Haiku 5.5.
Until its live verdict is recorded, the e2e layer stays open but for the owner gap.

Reviewed again on the carry onto 87d34be8c (tree 7afc9898, as 7.282.00, its code unchanged): the same reason, and its four tests re-recorded there.
