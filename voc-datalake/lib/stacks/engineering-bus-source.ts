/**
 * The agent roles' sources on the engineering bus (engineering-runtime.ts's agent roles, engineering-bus.ts's policy):
 * the one source each role may put events with (`eventSource`, its identity policy's own Deny), and how the bus's
 * policy holds it there (`publishAgentRole`).
 *
 * The bus's policy holds every agent role but the coordinator and the coach in ONE statement (7.608.00: EventBridge holds
 * a bus policy to 10,240 characters, and one statement per role no longer fit at 14 roles): its source's role segment
 * is read from the role's own IAM tag (`tagAgentRole`). A session may carry no other tag key than the launcher's (the
 * trust's `aws:TagKeys`, engineering-runtime.ts), so no session tag can stand in for it: the role segment stays the
 * role's own, as when each role had a statement of its own.
 *
 * `-c engineeringBusDrain=true` (7.608.00's upgrade, step 1 of its two deploys) makes no agent role a publisher: the
 * bus's policy then denies every agent role every PutEvents (no own-source statement, and not in the pin), as for a
 * role it never admitted. Nothing else changes: each role, its grants and every other stack's resources are as without
 * it. A deployment already deployed with 7.607.00's bus takes 7.608.00 with it once, then without it (CHANGELOG
 * 7.608.00: 7.607.00's one statement per role and the new shared ones together pass the 10,240 characters).
 */
import * as cdk from 'aws-cdk-lib';
import type * as iam from 'aws-cdk-lib/aws-iam';
import type { Construct } from 'constructs';

import { booleanContextFlag } from '../utils/context-flag';

/** The agent role's own IAM tag naming its role, which the bus policy reads as a principal tag. */
const AGENT_ROLE_TAG = 'agent-role';
/** Step 1 of 7.608.00's upgrade: no agent role is a publisher on the bus. */
const BUS_DRAIN_CONTEXT_KEY = 'engineeringBusDrain';

/** The roles whose source names no role segment: each keeps a statement of its own on the bus. */
const OWN_STATEMENT_ROLES = new Set(['coordinator', 'coach']);

/**
 * The only bus source a session of `agentRole` may put events with (lambda/engineering/bus/senders.py): an agent's
 * own, from the tags only the launcher sets; the run coordinator speaks as its run's conductor, the coach as its run's
 * coach (a run-scoped source: senders.py checks the run and the refs as for an agent).
 */
export function eventSource(agentRole: string): string {
  const run = '${aws:PrincipalTag/ws}/${aws:PrincipalTag/run}';
  if (agentRole === 'coordinator') return `voc.engineering/conductor/${run}`;
  if (agentRole === 'coach') return `voc.engineering/coach/${run}`;
  return `voc.engineering/agent/${agentRole}/${run}/\${aws:PrincipalTag/agent}`;
}

/** The same source as the bus policy holds `agentRole` to: the coordinator's and the coach's as `eventSource`; every
 *  other role's with its role segment read from its own role tag, so they share one statement. */
function busSource(agentRole: string): string {
  return OWN_STATEMENT_ROLES.has(agentRole) ? eventSource(agentRole) : eventSource(`\${aws:PrincipalTag/${AGENT_ROLE_TAG}}`);
}

/** Tag `role` with the agent role it is (`agent-role`), which its shared bus statement reads. */
export function tagAgentRole(role: iam.IRole, agentRole: string): void {
  cdk.Tags.of(role).add(AGENT_ROLE_TAG, agentRole);
}

/**
 * Make `role` a publisher on the bus, held to its own source (`addPublisher`): in the agent roles' shared statement
 * (`Agents`), or by its own `id` for the coordinator and the coach. Under `-c engineeringBusDrain=true`, not at all.
 */
export function publishAgentRole(scope: Construct, publisher: {
  addPublisher: (statementId: string, role: iam.IRole, source: string) => void;
}, agentRole: string, id: string, role: iam.IRole): void {
  const drained = booleanContextFlag(scope.node.tryGetContext(BUS_DRAIN_CONTEXT_KEY), BUS_DRAIN_CONTEXT_KEY, false,
    `Use -c ${BUS_DRAIN_CONTEXT_KEY}=true or false.`);
  if (drained) return;
  publisher.addPublisher(OWN_STATEMENT_ROLES.has(agentRole) ? id : 'Agents', role, busSource(agentRole));
}
