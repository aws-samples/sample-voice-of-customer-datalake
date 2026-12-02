---
item: 7.230.00
change: exemption all no-behaviour 752cd74e8824
proposed_by: voc-mp-e/author
reviewer: voc-eval/138
sha: 6fe74405b
tree: 449554e6f52fc3b515e9a191545906cf31714d01
---

## Reasons

Agreed. The change is two test modules: no production code, so no product behaviour for a unit, e2e or regression
test to pin, and every layer is honestly empty. The reason's digest is 752cd74e8824, and it describes the change
accurately.

I checked what voc-lead asked, in a scratch tree whose voc-datalake/lambda equals the staged one:
- **The order bug, before:** 29b53bc5b's two test files, run mutation module first, are red on the personas suite's
  TestPromote::test_an_admin_promotes_a_copy_without_the_notes and TestCopyIn::test_copy_from_another_project_the_caller_is_a_member_of.
  Run personas first, those two pass. (A third red, in both orders, is test_the_avatar_call_carries_the_persona_id_and_the_project.
  It comes from running the old files against today's product code, where 7.227.00 added `workspace=` to the avatar
  call, and is not the order bug. On the full 29b53bc5b tree the reason counts 2 failed.)
- **After:** the staged files, 256 passed in both orders.
- **No case of the mutation module reaches S3 now:** run with every boto3 S3 client or resource made to raise, the
  module is 189 passed.
- **The stand-ins still pin what the cases tested,** and more than before. The clear's two-row case asserts the sweep's
  persona ids and the audit's kind (`persona_replaced`) and sources in full. The empty case asserts neither ran. The
  document delete asserts the prototype's HTML clean-up for a `PROTOTYPE#` key only.
