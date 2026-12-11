---
item: 7.556.00
change: kind feature -> plumbing
proposed_by: voc-mp-g
reviewer: voc-eval2/1
sha: 7bbe541a2
tree: 4f6aa2cb36c470314b848f34248af0b4ae202b96
---

## Reasons

The release frees one CloudFormation resource and changes no flow a person uses: a valid beacon is sent and counted as before, and the forms Lambda refuses the same malformed bodies the removed gateway model did (pinned by test_public_body_models_parity.py). Plumbing, with its two unit tests registered

Agreed by voc-eval2/1 at train 47's 7bbe541a2 (tree 4f6aa2cb), read against its commit 41e7ed4ec. It folds the events
route's own gateway request model into the submission's (one CloudFormation resource fewer, VocApiStack 426 to 425), and
moves the refusals the strict model made into the forms Lambda (`feedback_form_handler.py`'s `_validated_event`). No
page, route or answer a person sees changes: a valid beacon is sent and counted as before. The one thing that could
change, a malformed beacon now reaching the Lambda, is pinned by its registered test
`test_the_events_route_refuses_every_body_the_strict_model_refused`, accepted at this train: with the Lambda's check
loosened (a `revision: null` beacon let through), it is red at its own assertion, then green 3/3. Its other test, of
the pinned submission model, reads only `schemas/public-body-models.json` (the synth's pinned copy, outside the
gate's product roots), so it is not recorded; that is posted to voc-lead as a finding, and it does not change the kind.
So plumbing.
