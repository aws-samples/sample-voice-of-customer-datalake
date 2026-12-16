---
item: 7.609.00
change: kind feature -> fix
proposed_by: voc-lead
reviewer: 
sha: 
tree: 
---

## Reasons

7.609.00 fixes a bug the owner named on main (12-16, "fix it"; main's 7.09.02): Problem Analysis's score read only int, float and Decimal, so a review whose sentiment_score is stored as text counted as 0.0. It now reads a score through the one shared rule (dynamo_values.finite_number_in), as the aggregator does; a value that is not a finite number still counts as 0.0, as before. No route, page or setting changes. Its CHANGELOG section is Fixed only.
