/**
 * The learning loop's and a flow's memory steps' keys in voc-engineering, and their grants on the runtime's role
 * (lambda/engineering/learning/, lambda/engineering/runtime/flow_steps.py), each statement held to its partitions by
 * `dynamodb:LeadingKeys`; never a delete. (8.00.00: out of engineering-runtime.ts, whose `grantLearning` calls
 * `grantLearningTables`.) Every write of the skills', the roles' lessons', the scorecards' and the repositories'
 * memories' rows is voc-engineering-proposals' (G155, engineering-proposals.ts), which the runtime invokes: this role
 * only reads them.
 */
import * as cdk from 'aws-cdk-lib';
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

import { MEMORY_API_FUNCTION_BASE_NAME } from '../utils/function-names';
import { engineeringPartitionsOf } from '../utils/engineering-partitions';
import { grantInvokeByName } from '../utils/worker-lambda';
import { ENGINEERING_REPORTS_FUNCTION_BASE_NAME } from './engineering-bus';
import { REPOSITORY_MEMORY_TAIL, ROLE_MEMORY_TAIL, SKILL_TAIL } from './engineering-proposals';
import { addEngineeringWrite } from './engineering-core-writes';

/**
 * (8.00.00) The agent memory a flow's memory read recalls beside the roles' lessons, read only
 * (lambda/engineering/runtime/flow_steps.py): a repository's memories and a person's (the run starter's own); key tails
 * after `WS#<scope>#`, under each scope an engineering grant names (lib/utils/engineering-partitions.ts).
 */
export const RECALL_MEMORY_TAILS = [REPOSITORY_MEMORY_TAIL, 'AMEM#PERSON#*'];
/** A role's reaction failures read after their run's retrospective, carried to its next run (learning/late_reactions.py). */
const LATE_REACTION_TAIL = 'REACTFAIL#*';

/**
 * The runtime's grants on voc-engineering for its learning and its flows' memory steps:
 * - the skills' partitions: the coach's reads (`GetItem`), never a write (8.00.00, G155: its proposal, the version
 *   counter's `ADD` and the create-only version and `RUN#` guard, is the proposal writer's), so nothing it runs can
 *   write over an accepted version or `HEAD`;
 * - the roles' lessons in agent memory: the scope's bounded read (`Query`, `GetItem`), never a write (the draft or its
 *   confirmation is the writer's too);
 * - the scorecards: nothing (their create-only rows are the writer's; nothing here reads them back);
 * - (8.00.00) a flow's memory read: the repositories' memories and the persons' (a run starter's own), `Query` only
 *   (`FlowMemoryReads`); a flow's memory write of scope `repo` (the owner's decision of 2026-12-26) is the writer's
 *   op `repo_memory`, and a person's note goes through the memory API (`FlowMemoryRecall`'s invoke);
 * - (8.00.00) the late reaction failures: a reaction read after its run's retrospective, carried create-only to the
 *   next run of the role, and that run's create-only claim (`GetItem`, `Query`, `PutItem`; never an update).
 */
export function grantLearningTables(role: iam.Role, engineeringTable: dynamodb.ITable): void {
  const keyed = (sid: string, actions: string[], tails: string[]): iam.PolicyStatement => new iam.PolicyStatement({
    sid, actions, resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': {
      'dynamodb:LeadingKeys': tails.flatMap((tail) => engineeringPartitionsOf(role, tail)) } },
  });
  role.addToPrincipalPolicy(keyed('LearningCoachSkills', ['dynamodb:GetItem'], [SKILL_TAIL]));
  role.addToPrincipalPolicy(keyed('LearningRoleLessons', ['dynamodb:GetItem', 'dynamodb:Query'],
    [ROLE_MEMORY_TAIL]));
  role.addToPrincipalPolicy(keyed('FlowMemoryReads', ['dynamodb:Query'], RECALL_MEMORY_TAILS));
  addEngineeringWrite(role, keyed('LearningLateReactions',
    ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem'], [LATE_REACTION_TAIL]));
}

/**
 * (8.00.00) The runtime role's two invokes by name at a run's end and in its flow's memory steps, and the variables
 * that name them:
 * - the report builder (`AskTheReportBuilder`), asked at a run's end and after each lesson
 *   (lambda/engineering/reports/requests.py);
 * - the memory API (`FlowMemoryRecall`): a flow's memory step's company recall, and (the owner's decision of
 *   2026-12-26) a memory write's note in the run starter's own memory, its `POST /memory/retrieve` and `POST /memory`
 *   invoked as the run's agent principal (lambda/engineering/runtime/company_memory.py, person_note.py), as
 *   voc-agent-nodes recall.
 */
export function grantRunEndInvokes(role: iam.IRole, uniqueName: (baseName: string) => string): Record<string, string> {
  const reports = uniqueName(ENGINEERING_REPORTS_FUNCTION_BASE_NAME);
  grantInvokeByName(cdk.Stack.of(role), role, [reports], 'AskTheReportBuilder');
  const memoryApi = uniqueName(MEMORY_API_FUNCTION_BASE_NAME);
  grantInvokeByName(cdk.Stack.of(role), role, [memoryApi], 'FlowMemoryRecall');
  return { ENGINEERING_REPORTS_FUNCTION: reports, MEMORY_FUNCTION: memoryApi };
}
