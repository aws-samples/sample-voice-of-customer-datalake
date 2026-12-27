/**
 * The learning loop's and a flow's memory steps' keys in voc-engineering, and their grants on the runtime's role
 * (lambda/engineering/learning/, lambda/engineering/runtime/flow_steps.py), each statement held to its partitions by
 * `dynamodb:LeadingKeys`; never a delete. (8.00.00: out of engineering-runtime.ts, whose `grantLearning` calls
 * `grantLearningTables`.)
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import * as iam from 'aws-cdk-lib/aws-iam';

/**
 * The learning loop's keys (lambda/engineering/learning/): the skills' partitions, which the coach reads and proposes
 * a version in (skills/store.py: `WS#<ws>#SKILL#<connection>#<role>`), the roles' lessons in agent memory, where it
 * drafts one (agent_memory/model.py: `WS#<ws>#AMEM#ROLE#<connection>#<role>`), and the scorecards, one create-only
 * row per version per run (learning/scorecard.py: `WS#<ws>#SCORE#<connection>#<role>#<version>`).
 */
export const SKILL_PARTITIONS = 'WS#*#SKILL#*';
const ROLE_MEMORY_PARTITIONS = 'WS#*#AMEM#ROLE#*';
/**
 * (8.00.00) The repositories' memories in agent memory (agent_memory/model.py: `WS#<ws>#AMEM#REPO#<connection>`): a
 * flow's memory read recalls them, and (the owner's decision of 2026-12-26) a flow's memory write of scope `repo` saves
 * what the run learned there (lambda/engineering/runtime/repo_memory.py).
 */
export const REPOSITORY_MEMORY_PARTITIONS = 'WS#*#AMEM#REPO#*';
/**
 * (8.00.00) The agent memory a flow's memory read recalls beside the roles' lessons, read only
 * (lambda/engineering/runtime/flow_steps.py): a repository's memories and a person's (the run starter's own).
 */
export const RECALL_MEMORY_PARTITIONS = [REPOSITORY_MEMORY_PARTITIONS, 'WS#*#AMEM#PERSON#*'];
const SCORECARD_PARTITIONS = 'WS#*#SCORE#*';
/** A role's reaction failures read after their run's retrospective, carried to its next run (learning/late_reactions.py). */
const LATE_REACTION_PARTITIONS = 'WS#*#REACTFAIL#*';

/**
 * The runtime's grants on voc-engineering for its learning and its flows' memory steps:
 * - the skills' partitions: the coach's reads (`GetItem`) and its proposal (`UpdateItem` of the version counter,
 *   `PutItem` of the create-only version and its `RUN#` guard);
 * - the roles' lessons in agent memory: the scope's bounded read (`Query`, `GetItem`) and the draft or its
 *   confirmation (`PutItem`, `UpdateItem` of the memory's count);
 * - (8.00.00) a flow's memory read: the repositories' memories and the persons' (a run starter's own), `Query` only
 *   (`FlowMemoryReads`);
 * - (8.00.00, the owner's decision of 2026-12-26) a flow's memory write of scope `repo`: the repositories' memories,
 *   `PutItem` (each version, log and first confirmation row create-only) and `UpdateItem` (the memory's head, moved up
 *   on the revision it was read at), never a person's agent memory (`FlowRepositoryMemoryWrites`); a person's note goes
 *   through the memory API instead;
 * - the scorecards: `PutItem` only (each row is create-only; nothing here reads them back);
 * - (8.00.00) the late reaction failures: a reaction read after its run's retrospective, carried create-only to the
 *   next run of the role, and that run's create-only claim (`GetItem`, `Query`, `PutItem`; never an update).
 */
export function grantLearningTables(role: iam.Role, engineeringTable: dynamodb.ITable): void {
  const keyed = (sid: string, actions: string[], partitions: string[]): iam.PolicyStatement => new iam.PolicyStatement({
    sid, actions, resources: [engineeringTable.tableArn],
    conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': partitions } },
  });
  role.addToPrincipalPolicy(keyed('LearningCoachSkills',
    ['dynamodb:GetItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem'], [SKILL_PARTITIONS]));
  role.addToPrincipalPolicy(keyed('LearningRoleLessons',
    ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem', 'dynamodb:UpdateItem'], [ROLE_MEMORY_PARTITIONS]));
  role.addToPrincipalPolicy(keyed('FlowMemoryReads', ['dynamodb:Query'], RECALL_MEMORY_PARTITIONS));
  role.addToPrincipalPolicy(keyed('FlowRepositoryMemoryWrites', ['dynamodb:PutItem', 'dynamodb:UpdateItem'],
    [REPOSITORY_MEMORY_PARTITIONS]));
  role.addToPrincipalPolicy(keyed('LearningScorecards', ['dynamodb:PutItem'], [SCORECARD_PARTITIONS]));
  role.addToPrincipalPolicy(keyed('LearningLateReactions',
    ['dynamodb:GetItem', 'dynamodb:Query', 'dynamodb:PutItem'], [LATE_REACTION_PARTITIONS]));
}
