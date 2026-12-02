---
item: 7.230.00
change: kind feature -> no-behaviour
proposed_by: voc-mp-e/author
reviewer: voc-eval/138
sha: 6fe74405b
tree: 449554e6f52fc3b515e9a191545906cf31714d01
---

## Reasons

Tests only, in two test modules; no production code changes, so there is no product behaviour for a unit, e2e or regression test to pin. shared.aws caches its S3 client in a module global, and two cases of voc-datalake/lambda/api/test/test_projects_mutation_1266_2671.py reached it outside moto (a persona clear's avatar sweep; a prototype delete's HTML clean-up), so the client they built served test_company_personas_routes.py's moto world later and its promote and copy-in cases went red. The mutation module now stands in for both paths (the clear's two-row case pins the sweep's and the audit's calls in full, the empty case pins neither running, the PROTOTYPE# case pins the clean-up to a prototype's delete only), with an autouse reset of the cached client as a backstop; the company personas world resets it itself. Evidence: the pair red on 29b53bc5b (2 failed, 254 passed: TestPromote::test_an_admin_promotes_a_copy_without_the_notes and TestCopyIn::test_copy_from_another_project_the_caller_is_a_member_of), green after in three orders (mutation then victim, victim then mutation, test_projects.py then victim). Neither module holds an accepted test, so no digest moves.

Agreed. The only files under voc-datalake/lambda the change touches are the two test modules. The rest is the CHANGELOG, the version files, the baseline's template hashes, the registry and this record. No production code changes, so the item adds or changes no product behaviour.
