---
item: 7.340.00
change: exemption e2e live-only a48ca2b1fb1f
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: df3b7bf75
tree: 5c332b8ad31c36167a23f16975dc69dd4eacb739
---

## Reasons

Agreed. The reason's digest is a48ca2b1fb1f. E3 is a feature: with the projects' switch off it changes the
deployment's mail, and both changes are only visible on a live deployment.
- Every email now arrives SES -> the intake topic -> the intake queue, instead of by the S3 event.
- The deployment's channel is the alias the email was delivered to, so a Bcc'd `bugs@` is `bugs`.

No local browser test reaches SES's delivery. The check that shows both is the upgrade note's, right after the
deploy: a mail to `feedback@` and one with an alias in Bcc, each showing up as feedback with the right channel.

Below the browser, the worker's own paths are pinned, each test red at its own check on its rule's break:
- 22 registered pytest tests: the envelope's parsing, the routing on it, the channel, the kept email and the
  cut-over's overlap, and the settings row read once;
- 2 CDK tests: the topic held to this rule and the account; the raw delivery to the queue only the topic may send
  to.

A workspace's Bcc'd address belongs to the flip's live pass.

Again at voc-mp-b's rebuild on df3b7bf75 (staged tree 5c332b8a), in a scratch tree equal to it. The 22 pytest tests
are replayed and accepted, each red on its break, then green 3x. The 2 CDK tests' chain is unchanged (their digest
5aa3ab83 is the same), and they are re-run at this tree too: red on their breaks, then green 3x, and accepted. The owner approved this exemption's e2e gap at 14:36
UTC, to close in the live pass after the flip.
