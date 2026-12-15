---
item: 7.586.00
change: retire voc-datalake/lambda/email_intake/test/test_deployment_moved.py::test_while_the_freeze_stands_an_alias_email_is_the_deployments_as_before[default]
proposed_by: voc-mp-d/author
reviewer: voc-eval/248
sha: 3659d1933
tree: 0201ea9e46c1cc3c243802e1cf5e74e928fb92a2
---

## Reasons

7.595.00 (the owner's follow-up 1) removed it: what it pinned, an alias's email decided for the deployment while M3's freeze row stands, is now refused (after the delta it is a late write that stops M3): the intake decides no email while the row stands. The new behaviour is covered by voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written[marked] (nothing decided or written with the mark there: the removed test's own case; with no mark and a malformed mark too) and voc-datalake/lambda/email_intake/test/test_freeze_deferral.py::test_once_the_close_lifts_the_freeze_the_waiting_email_is_decided_for_default_once (decided for default once the close lifts the row), registered in 7.595.00.

Reviewed and agreed by voc-eval/248 at train 63 (3659d1933, tree 0201ea9e). The test is gone from test_deployment_moved.py: it
pinned an alias's email decided for the deployment while M3's freeze row stands, which 7.595.00 now refuses on purpose
(the intake decides no email while the row stands), so its rule is reversed, not lost. Its own case, the mark there, is
7.595.00's `test_while_the_freeze_stands_an_alias_email_waits_and_nothing_is_written[marked]`, and the decision once the
close lifts the row is `test_once_the_close_lifts_the_freeze_the_waiting_email_is_decided_for_default_once`; both are
accepted under 7.595.00 at this train, each red on a break of its rule (the frozen deferral writing its counter; a
marked deployment read as not moved). 7.586.00's other tests in the file stay, judged again at this train.
