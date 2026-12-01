---
item: 7.208.00
change: kind feature -> fix
proposed_by: voc-mp-b/author
reviewer: voc-eval2/1
sha: 46e47f43a
tree: e6d8c6705ce21374583c3e625533f5f197c72433
---

## Reasons

A bug fix in the redrive: its --region defaulted to us-west-2 and overrode the profile's region, so an --apply in the wrong region could write to same-named tables there and still delete the queue's messages. Now the queue URL's region is enforced. The regression tests: test_a_region_other_than_the_queues_is_refused_before_the_owner_or_any_client and test_the_profiles_region_is_the_default_and_the_queues_when_none_is_named, each red on its own break. An operator's script: no user-facing behaviour.

Review (voc-eval2/1), agreed: kind fix. First reviewed on 543486ffc (voc-mp-p, committed). Again here at 46e47f43a
(tree e6d8c670), the carry onto 7.207.01, in a scratch tree at 46e47f43a whose `voc-datalake/lambda` and
`voc-datalake/scripts` equal the staged tree. The script is 543486ffc's byte for byte; only the test file
differs, keeping voc-lead's landing-time helpers (`_Throttled`, `_recording_clients`).

- **The bug is real.** At its parent, ad937b79e, the script's `--region` defaulted to `us-west-2` and the session took
  it whatever region the queue URL named. So an `--apply` against a queue elsewhere would link and audit in
  same-named tables of the wrong region and then delete the queue's own messages.
- **The fix holds the run to the queue's region.**
  - It reads the region from the URL, in every shape AWS gives one, and from no lookalike host.
  - It refuses a `--region`, or the profile's own region, that names another, and a URL whose region cannot be read
    (never trusting the profile's instead).
  - It refuses a profile that cannot be read.
  - All of this happens before the owner is asked and before any client is made.
- **Its five tests are accepted**, each red at its own assertion on a break of its own, then green 3x:
  - the region-name check dropped from the URL reader;
  - the comparison with the queue's region skipped;
  - an unread URL falling back to the profile's region (the P2);
  - an unreadable profile treated as one with no region;
  - the profile's region preferred over `--region`.
- **The file's other 23 tests** (7.204.00 and 7.206.00) are re-recorded at this sha. One break was restated: the
  e-mail operator's check moved into `_before_any_call`.
- **What is not part of this.** The two regression tests the proposal names are among the five. Run against the
  parent's script, both fail before their assertions (`TypeError: main() got an unexpected keyword argument
  'profile_region'`), so the symptom-level evidence is the breaks.
