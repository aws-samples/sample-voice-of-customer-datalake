---
item: 7.289.00
change: kind feature -> fix
proposed_by: voc-lead-3h/b4wland
reviewer: voc-eval/211
sha: d3f02b10e
tree: 738d33edf31b8cb9e9bdf1ca5fad36dcaacad0e5
---

## Reasons

Review follow-ups of 7.281.00, 7.282.00, 7.285.00 and 7.287.00: the last two participants routes that took a person id from anyone (a member's removal, a person's edit) are an administrator's; a non-administrator's skip is charged on the deployment's count too; a deleted ask's late RESPONSE token attributes nothing (the form reads its recipient row); a cancel on the email-off branch settles its queued recipients; and the 15-minute settle window, two names and 7.282.00's one-member profile set are removed. Each closure is pinned by a regression test red on d3b11c956; an administrator's answers and the chat's model are unchanged.

Agreed. Each part repairs a gap the earlier releases' reviews found in shipped participants code; none is a new flow a person uses (the one change a person sees, a cancelled ask deletable at once, ends a wait that only guarded a race, now closed on the read side). Each part is pinned, each test red at its own assertion on its rule's break:
- the by-id writes: a member's removal or a person's edit by id open to anyone (403 and nothing written, an administrator's unchanged);
- the skip's charge: charged on the sender's count only, charged before its settle (twice for one recipient), and nothing charged at a cap;
- the delete: a cancelled ask refused as still sending; a queued or sending one's refusal code; a late token attributing its answer; the one email a delete lets go not logged;
- the email-off cancel: a cancel between the job's read and its status write leaving what is queued unsettled.
The removals (the window, `CANCELLED`, `mark_sending`, the chat's profile surface set) change no behaviour; the tests that read them moved and were re-recorded on breaks of the same rules at the code's new place.
