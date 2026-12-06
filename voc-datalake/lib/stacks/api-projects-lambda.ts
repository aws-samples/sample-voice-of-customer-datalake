/**
 * VocApiStack's Projects API Lambda and the table environment its async jobs share.
 * Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { appVersion } from '../utils/connector-version';
import { PROJECTS_API_FUNCTION_BASE_NAME } from '../utils/function-names';
import type { ApiStackContext } from './api-context';
import { grantMarketplaceSubscription } from './api-marketplace';
import { TABLE_READS, grantKeyScopedWrites, grantReadAndWrites, keyScopedWriteStatement } from '../utils/table-write-grants';
import { embeddingModelArn } from '../utils/model-allowlist';
import { grantWorkspaceObjects } from '../utils/workspace-object-deletes';
import {
  PIN_FORM_LOOKUP_ATTRIBUTES, PIN_FORM_LOOKUP_PARTITION, PIN_FORM_LOOKUP_POLICY_ID, grantWorkspaceResolution,
} from '../utils/workspace-resolution-grants';
import {
  WORKSPACE_AVATAR_OBJECTS, WORKSPACE_ID_PATTERN, WORKSPACE_LIBRARY_PREFIX, WORKSPACE_PRODUCT_DOCS_OBJECTS,
  WORKSPACE_PROTOTYPE_OBJECTS,
} from './core-buckets';
import { grantVoiceSessions } from './api-voice-sessions';
import {
  ASSIST_WORKER_ENV, PROJECTS_ASSIST_FUNCTION_BASE_NAME, assistWorkerName, createAssistWorker, grantAssistWorkerInvoke,
} from './api-assist-workers';

export interface ProjectsLambda {
  projectsLambda: lambda.Function;
  /** Its 15-minute assist twin (api-assist-workers.ts): same role, code and environment. */
  projectsAssistWorker: lambda.Function;
  projectsRole: iam.Role;
  /** The tables the project workflows read or write. */
  projectTablesEnvironment: Record<string, string>;
}

/** CDK's `grantWriteData` writes (its reads but the stream's: lib/utils/table-write-grants.ts TABLE_READS). */
const TABLE_WRITES = ['dynamodb:BatchWriteItem', 'dynamodb:PutItem', 'dynamodb:UpdateItem', 'dynamodb:DeleteItem'] as const;

/**
 * A workspace prototype version's save claims its pin form's lookup row, which the public pin submit finds the form by
 * (shared/prototype_versions.py `version_from_html` through `hold_lookup`): a conditional PutItem of a new row and, when
 * it is already there (a replayed save), one consistent GetItem to check it names the same workspace. Nothing else of
 * the table and no delete (no projects route deletes one; a workspace's hard delete removes its rows by its own role).
 * Since 7.372.00 the put is held to the attributes the claim writes (`PIN_FORM_LOOKUP_ATTRIBUTES`): an overwrite IAM
 * allows carries routing fields only.
 * In a policy of its own (the owner's decision, 7.355.00's Open: one resource of the stack's headroom) because the
 * role's inline policy is at its size check: the audit-row guard then puts its Denies here too, not inline
 * (lib/stacks/api-stack-mcp.test.ts holds the inline size). The document generator's build has no grant yet
 * (CHANGELOG 7.360.00's Open).
 */
function pinFormLookupPolicy(ctx: ApiStackContext): iam.ManagedPolicy {
  const { workspacesTable } = ctx.props;
  return new iam.ManagedPolicy(ctx.stack, PIN_FORM_LOOKUP_POLICY_ID, {
    description: 'The projects API: a workspace prototype pin form\'s lookup row in the workspaces table (put and get, no delete)',
    statements: [
      // Held to the attributes the claim writes (7.372.00), so a put IAM allows over an existing row carries only
      // routing fields (lambda/shared/test/test_workspace_routing.py ties the list to the claim's item).
      keyScopedWriteStatement(workspacesTable, ['PutItem'], [PIN_FORM_LOOKUP_PARTITION], [...PIN_FORM_LOOKUP_ATTRIBUTES]),
      new iam.PolicyStatement({
        actions: ['dynamodb:GetItem'], resources: [workspacesTable.tableArn],
        conditions: { 'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': [PIN_FORM_LOOKUP_PARTITION] } },
      }),
    ],
  });
}

export function createProjectsLambda(ctx: ApiStackContext): ProjectsLambda {
  const { stack, allowedOrigin, apiLayer, apiCode: createApiLambdaCode } = ctx;
  const {
    feedbackTable, aggregatesTable, projectsTable, jobsTable, kmsKey, rawDataBucket, researchStateMachine,
    cdnSigningSecretArn, cdnSigningKeyPairId, avatarsCdnUrl, prototypesCdnUrl, userPool, boardUserPool,
  } = ctx.props;

  // Projects API
  const projectsRole = ctx.role('ProjectsLambdaRole');
  // CDK's read grant without its stream reads: GetRecords and GetShardIterator act on a stream's ARN only, so on the
  // table's and its indexes' they grant nothing and only cost the role's inline quota (api-stack-mcp.test.ts; 7.62.00
  // made the room the Documents Library's grants need). The table's key: kmsKey.grantEncryptDecrypt below.
  feedbackTable.grant(projectsRole, ...TABLE_READS);
  // Prioritization rows, room votes, user flags (Put + Update). Its aggregates deletes are workspace rows only: a
  // Prioritization row with its ballots (PRIORITIZATION) and a closed vote's pointer (VOTING_SESSION_ROW), the
  // deployment's and, since 7.301.00's per-workspace votes, one workspace's (`WS#{one id}#…`: a workspace project's
  // delete closes its board's vote and drops the pointer, 3h-S4; a workspace's row delete drops its row).
  grantReadAndWrites(aggregatesTable, projectsRole, ['PutItem', 'UpdateItem']);
  grantKeyScopedWrites(aggregatesTable, projectsRole, ['DeleteItem'], ['PRIORITIZATION', 'VOTING_SESSION_ROW',
    `WS#${WORKSPACE_ID_PATTERN}#PRIORITIZATION`, `WS#${WORKSPACE_ID_PATTERN}#VOTING_SESSION_ROW`]);
  // Workspace artifacts (owner decision: really deleted when their owner deletes them): every write, batches included
  // (a project delete sweeps its rows and its jobs with batch_writer, lambda/api/projects.py delete_project).
  projectsTable.grant(projectsRole, ...TABLE_READS, ...TABLE_WRITES);
  jobsTable.grant(projectsRole, ...TABLE_READS, ...TABLE_WRITES);
  kmsKey.grantEncryptDecrypt(projectsRole);
  projectsRole.addToPolicy(new iam.PolicyStatement({ actions: ['states:StartExecution'], resources: [researchStateMachine.stateMachineArn] }));
  // Claude models through the stack's shared customer-managed policies (lib/utils/claude-model-grant.ts),
  // not the role's inline policy, which would pass 70% of its 10,240-char quota (api-stack-mcp.test.ts).
  const projectsClaudePolicies = grantClaudeModels(projectsRole, 'stream');
  // Persona avatar image generation: the in-Region image model, exact ARN. Single-sourced in
  // model-allowlist.ts so the grant tracks the model through its EOL migration.
  // With it, the Documents Library's embedder (7.62.00, lambda/shared/library_index.py): Titan Text Embeddings V2,
  // in-Region and invoked directly, its exact ARN; in the same statement, as the inline quota asks (api-stack-mcp.test.ts).
  projectsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['bedrock:InvokeModel'],
    resources: [ctx.avatarImageModelArn, embeddingModelArn(stack.region)],
  }));
  // The image model is a Marketplace listing (issue #274).
  grantMarketplaceSubscription(projectsRole);

  // Avatars, product docs (presigned PUT URLs, extracted text, deletes) and prototypes (a duplicated document copies
  // its HTML, projects.py _copy_prototype_html): read, write and delete, every version of a deleted object, in one
  // statement (lib/utils/workspace-object-deletes.ts).
  // The Documents Library's objects (7.62.00): the deployment's library/ and one workspace id's ws/{id}/library/ (the
  // presigned PUT and GET, the extracted text, every version of a deleted item; lambda/shared/library_objects.py).
  // With -c voicePersonas=true (7.69.00, api-voice-sessions.ts): a voice session's scratch files, and the relay's
  // presign and stop grants; nothing without it.
  // A workspace's projects' product documents (7.106.00, 3h-S3b): one workspace id's ws/{id}/projects/*/product_docs/*,
  // as the deployment's projects/*/product_docs/* (the upload's presigned PUT, the twin's reading and text, the
  // delete; the twin shares this role).
  // A workspace's persona avatars (3h-S6): one workspace id's ws/{id}/avatars/*, as the deployment's avatars/* (the
  // regenerate's new image and its superseded-avatar sweep, a persona copy's avatar copy, the persona deletes, and a
  // workspace project's delete, 3h-S4 part 2: its avatars' HEADs and deletes).
  // A workspace project's delete (3h-S4 part 2) reaches its ws/{id}/prototypes/ since 7.355.00 grants that prefix
  // below; the role's object list pins it beside the product documents' and the avatars' (lib/app-exact-grants.test.ts).
  const voice = grantVoiceSessions(ctx, projectsRole);
  // A workspace's prototypes (3h-S7): one workspace id's ws/{id}/prototypes/*, as the deployment's prototypes/* (a
  // version's save and Back to vN, a duplicate's copy, a delete; lambda/shared/prototype_versions.py, projects.py).
  grantWorkspaceObjects(rawDataBucket, projectsRole, ['avatars/*', 'projects/*/product_docs/*', 'prototypes/*',
    'library/*', `${WORKSPACE_LIBRARY_PREFIX}*`, WORKSPACE_PRODUCT_DOCS_OBJECTS, WORKSPACE_AVATAR_OBJECTS,
    WORKSPACE_PROTOTYPE_OBJECTS,
    ...voice.objectGlobs]);
  // Signs the avatar and prototype URLs returned by GET /projects/{id}.
  // Explicit statement rather than secret.grantRead(): that adds a KMS
  // key-policy entry naming this role, and the key lives in CoreStack, so it
  // would create a CoreStack -> ApiStack cycle. KMS access already comes from
  // kmsKey.grantEncryptDecrypt(projectsRole) above.
  projectsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['secretsmanager:GetSecretValue'],
    resources: [cdnSigningSecretArn],
  }));
  // Member picker / invite resolution for per-project sharing. ListUsers
  // only: the projects Lambda never administers users (that stays with
  // UsersApi), it just resolves a sub/prefix to an enabled user.
  projectsRole.addToPolicy(new iam.PolicyStatement({
    actions: ['cognito-idp:ListUsers'],
    resources: [userPool.userPoolArn],
  }));
  // The Documents Library is a workspace's (7.62.00, lambda/shared/library_routes.py): its routes resolve the request's
  // X-Workspace-Id through the stack's one workspace-resolution policy (an attachment, no new resource) and write a
  // workspace's delete audit row (AUDIT#WS#*) through it. Without a platform admin's elevation (a member's own
  // membership only), so no Cognito Admin* read joins ListUsers above.
  const libraryWorkspaceEnv = grantWorkspaceResolution(ctx.props.workspacesTable, projectsRole);
  // Attached by the role (its ManagedPolicyArns Ref it), so both functions, which use the role, deploy after it: no
  // DependsOn needed, unlike the Claude policies, which attach themselves from the policy's side (attachToRole).
  projectsRole.addManagedPolicy(pinFormLookupPolicy(ctx));

  // The tables the project workflows read or write — the Projects API and the
  // generation jobs it dispatches. The persona importer reads no feedback and
  // lists its own.
  const projectTablesEnvironment = {
    PROJECTS_TABLE: projectsTable.tableName,
    FEEDBACK_TABLE: feedbackTable.tableName,
    AGGREGATES_TABLE: aggregatesTable.tableName,
    JOBS_TABLE: jobsTable.tableName,
  };

  // The 15-minute assist twin (api-assist-workers.ts): it shares this role, so
  // the invoke grant is by name, not grantInvoke().
  const projectsWorkerName = assistWorkerName(ctx, PROJECTS_ASSIST_FUNCTION_BASE_NAME);
  grantAssistWorkerInvoke(ctx, projectsRole, projectsWorkerName);

  const projectsProps: lambda.FunctionProps = {
    // Built from the shared constant: the agent conductor and persona panel
    // (VocProcessingStack) invoke this function by the same deterministic name.
    functionName: ctx.uniqueName(PROJECTS_API_FUNCTION_BASE_NAME),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'projects_handler.lambda_handler',
    code: createApiLambdaCode('projects_handler.py'),
    role: projectsRole,
    timeout: cdk.Duration.seconds(30),
    // Power Tuning 2026-10-06 pinned 1024; superseded 2026-10-18 (82.1 % p95 at 1024 MB → 1536); doubled
    // 2026-10-20 (75.4 % p95 at 1536 MB, lib/sizing/policy.ts)
    memorySize: 1769, // one vCPU 2026-10-23: single-threaded Python gains nothing above it (lib/sizing/policy.ts)
    environment: {
      ...projectTablesEnvironment,
      RESEARCH_STATE_MACHINE_ARN: researchStateMachine.stateMachineArn,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      AVATARS_CDN_URL: avatarsCdnUrl,
      PROTOTYPES_CDN_URL: prototypesCdnUrl,
      CDN_SIGNING_SECRET_ARN: cdnSigningSecretArn,
      CDN_SIGNING_KEY_PAIR_ID: cdnSigningKeyPairId,
      USER_POOL_ID: userPool.userPoolId,
      // The two pools the /review routes' board authorizer accepts (shared/engagement_identity.py
      // tells them apart by the verified `iss`).
      APP_USER_POOL_ID: userPool.userPoolId,
      BOARD_USER_POOL_ID: boardUserPool.userPoolId,
      ALLOWED_ORIGIN: allowedOrigin,
      POWERTOOLS_SERVICE_NAME: 'voc-projects-api',
      LOG_LEVEL: 'INFO',
      [ASSIST_WORKER_ENV]: projectsWorkerName,
      ...libraryWorkspaceEnv,
      ...voice.environment,
      // The release this function runs (7.48.00): the review registries' backfill reads it (with the operator's own
      // credentials) and writes its marker only once every writer of links, threads and projects runs 7.48.0 or later.
      APP_VERSION: appVersion(),
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup('ProjectsApiLogs', ctx.uniqueName('voc-projects-api')),
  };
  const projectsLambda = new lambda.Function(stack, 'ProjectsApi', projectsProps);
  // Like the role's default policy, attached before the function can be invoked.
  projectsLambda.node.addDependency(...projectsClaudePolicies);
  const projectsAssistWorker = createAssistWorker(ctx, 'ProjectsAssistWorker', {
    // The twin keeps its own size: the 2026-10-18 raise was measured on the REST path (lib/sizing/policy.ts).
    baseName: PROJECTS_ASSIST_FUNCTION_BASE_NAME, apiProps: projectsProps, memorySize: 1024,
  });
  projectsAssistWorker.node.addDependency(...projectsClaudePolicies);

  return { projectsLambda, projectsAssistWorker, projectsRole, projectTablesEnvironment };
}
