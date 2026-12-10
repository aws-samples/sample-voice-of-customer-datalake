---
item: 7.523.00
change: retire voc-datalake/lambda/shared/test/test_migrate_copy_delta_forms.py::test_pins_only_in_the_deployment_never_keep_a_pin_form_whose_pins_copy_is_empty
proposed_by: voc-mp-h/author
reviewer: voc-eval2/1
sha: b00a9ee68
tree: ce31f8918d37edb802b39cb820b2dfe80f697a53
---

## Reasons

7.532.00 inverts this rule on purpose: the pins rule read default only, so its result depended on whether the pins' copy step had run; now pins the deployment still holds keep a pin form whatever the steps' order. The test that pinned the old rule is removed; its replacement, test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order, is registered under 7.523.00.

Reviewed and agreed by voc-eval2/1 at train 39 (b00a9ee68, tree ce31f891). The test pinned train 38's pins rule, under which only default's copy of a form's pins kept a gone pin form. 7.532.00 inverts that rule on purpose (voc-lead's 23:19 (3)), because the old rule's answer depended on whether the pins' copy step had run: now pins the deployment still holds keep the form too, whatever the steps' order. Its test file no longer holds the test. At b00a9ee68 the node runs nothing (pytest exit 4, "no test" in `feature_gate check`). Its replacement, `test_pins_the_deployment_still_holds_keep_a_pin_form_whatever_the_steps_order`, pins the new rule and is registered under 7.523.00 as well as 7.532.00. I judged it on 7.532.00's own fix revert: red at its assertion with the rule put back to default only, then green 3/3. So nothing 7.523.00 promised is left untested.
