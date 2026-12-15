---
item: 7.597.00
change: exemption e2e no-user-flow 63329631e6cb
proposed_by: voc-mp-d/author
reviewer: voc-eval2/1
sha: 2245904fa
tree: d96f0bc4e8a5d8a878c17bad9e3ba807f3cfbd9a
---

## Reasons

Agreed. The reason's digest is 63329631e6cb. 7.597.00 adds one CloudWatch alarm on the email intake queue's oldest message, created at runtime by the logs API when an admin turns alerting on (Settings, Logs, Alerts), as every alert is. That page and its flow do not change (the same toggle, the same answers), and no dev mock or e2e fixture creates CloudWatch alarms. So no user flow changes, and there is nothing for a browser to see. Below it, its six tests (the alarm's presence, metric, threshold and billing, and the stack passing the queue only when the inbox exists) are recorded at this train, each red at its own assertion on a break of its rule.

Judged on voc-lead's train 63 commit 2245904fa (tree d96f0bc4), in a scratch tree made equal to it.
