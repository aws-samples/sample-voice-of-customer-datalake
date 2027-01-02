/**
 * VocApiStack's async job Lambdas (persona/document generation, merge, import)
 * and the PRD/PR-FAQ document workflow, wired into the Projects API.
 * Resources are created on the stack itself — see api-context.ts.
 */
import * as cdk from 'aws-cdk-lib';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';
import { grantClaudeModels } from '../utils/claude-model-grant';
import { grantSharedMemoryRecall } from '../utils/memory-recall-grant';
import { grantInvokeByName } from '../utils/worker-lambda';
import {
  PY_LAMBDA_ASSET_EXCLUDES,
  VERIFICATION_FIXTURE_PROVIDER_ASSET_EXCLUDES,
  WORKER_TREE_ASSET_EXCLUDES,
} from '../utils/lambda-asset-excludes';
import {
  grantExactReads, grantKeyScopedWrites, grantWrites, type TableRead, type TableWrite,
} from '../utils/table-write-grants';
import { grantWorkspaceObjects } from '../utils/workspace-object-deletes';
import { WORKSPACE_AUDIT_PARTITION, grantPinFormLookup } from '../utils/workspace-resolution-grants';
import { wireFeatureRequestEvidence } from '../utils/feature-request-evidence-grant';
import { pythonLambdaAsset } from '../utils/python-lambda-asset';
import type { ApiStackContext } from './api-context';
import { createDocumentStateMachine } from './api-document-workflow';
import { grantMarketplaceSubscription } from './api-marketplace';
import type { ProjectsLambda } from './api-projects-lambda';
import {
  WORKSPACE_AVATAR_OBJECTS, WORKSPACE_DATA_PREFIX, WORKSPACE_ID_PATTERN, WORKSPACE_PROTOTYPE_OBJECTS,
} from './core-buckets';

/** Every job updates its own job row (shared/jobs.py: put + update); none deletes one. */
const JOB_ROW_WRITES: readonly TableWrite[] = ['PutItem', 'UpdateItem'];
/** (8.00.00, G148) What a job reads of voc-jobs: its own row, by key (shared/jobs.py get_scoped_item, the claim and its
 *  recovery; shared/job_notices.py); no job lists jobs. */
const JOB_ROW_READS: readonly TableRead[] = ['GetItem'];
/** (8.00.00, G148) What the persona generator and the two document jobs read of voc-projects: the project's META by key
 *  (shared/persona_save.py require_writable_project, shared/document_versions.py), the project's partition (Query) and
 *  the project-writable ConditionCheck of META in their transactions (shared/project_writes.py
 *  project_writable_condition: put_project_item, a document version's); no batch read, no Scan. */
const JOB_PROJECT_READS: readonly TableRead[] = ['GetItem', 'Query', 'ConditionCheckItem'];
/** What a job writes in voc-projects: new artifacts and their counters. */
const JOB_PROJECT_WRITES: readonly TableWrite[] = ['PutItem', 'UpdateItem'];
/** The persona generator's replace mode also deletes the personas it replaces. */
const JOB_PROJECT_WRITES_WITH_DELETE: readonly TableWrite[] = [...JOB_PROJECT_WRITES, 'DeleteItem'];
/** (8.00.00, G185) The forms partitions a build closes a moved Validate card in, and every attribute that update names
 *  (lambda/shared/prototype_validation.py CLOSE_CARD_ATTRIBUTES: its key, its condition, the open flag and its stamps):
 *  no other attribute of any form can change. */
const CLOSE_CARD_PARTITIONS = ['FEEDBACK_FORM', `WS#${WORKSPACE_ID_PATTERN}#FEEDBACK_FORM`];
const CLOSE_CARD_ATTRIBUTES = ['form_type', 'pk', 'sk', 'updated_at', 'updated_by', 'validation_open', 'write_count'];

/** What the document generator reads of a project's product sources (7.104.00): every source's text, and an image upload. */
export const PRODUCT_SOURCE_TEXT_READ = 'projects/*/product_docs/extracted/*';
export const PRODUCT_SOURCE_IMAGE_READ = 'projects/*/product_docs/raw/*';
/** The text of a workspace's projects' sources, `ws/{one workspace id}/projects/…` (3h-S8: the extract runs in its
 *  job's workspace), beside the deployment's `PRODUCT_SOURCE_TEXT_READ`: each scope by its own key shape, one id
 *  segment, never a leading `*` (voc-eval2's note on 7.194.00: that reached any prefix ending in `projects/…`). */
export const WORKSPACE_PRODUCT_SOURCE_TEXT_READ = `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/${PRODUCT_SOURCE_TEXT_READ}`;
/** An image a workspace's project uploaded, `ws/{one workspace id}/projects/…/raw/…` (8.00.00: a workspace takes an
 *  image upload as the deployment does, and its extract sends that image), beside the deployment's
 *  `PRODUCT_SOURCE_IMAGE_READ`, by the same one-id-segment shape. */
export const WORKSPACE_PRODUCT_SOURCE_IMAGE_READ = `${WORKSPACE_DATA_PREFIX}${WORKSPACE_ID_PATTERN}/${PRODUCT_SOURCE_IMAGE_READ}`;

export interface JobLambdas {
  /** Builds prototypes too, so it holds the pin-form submit base URL (wired once the RestApi exists). */
  documentGeneratorLambda: lambda.Function;
  /** Every project job Lambda: each tells the job's starter when it ends (shared/jobs.py job_handler, docs/realtime.md). */
  projectJobLambdas: lambda.Function[];
}

export function createJobLambdas(ctx: ApiStackContext, projects: ProjectsLambda): JobLambdas {
  const { stack, apiLayer } = ctx;
  const { projectsLambda, projectsAssistWorker, projectsRole, projectTablesEnvironment } = projects;
  // The assist twin is the same function as the Projects API (api-assist-workers.ts),
  // so every variable added below goes to both.
  const projectsFunctions = [projectsLambda, projectsAssistWorker];
  const {
    feedbackTable, aggregatesTable, projectsTable, jobsTable, kmsKey, rawDataBucket, memoryTable, featureRequestsTable,
    companyLogoReadPolicy,
  } = ctx.props;
  // Company memories for the shared generators (lambda/shared/job_knowledge.py).
  const memoryRecall = { memoryTable, kmsKey, region: stack.region };

  // ── Async job Lambdas (persona/document generation) invoked by the Projects API ──
  const createJobLambdaCode = (jobFolder: string): lambda.Code => {
    return pythonLambdaAsset('lambda', {
      // Stages only jobs/ + api/ (projects.py, product_context.py, prompts) + shared/.
      // The private provider is not part of any ordinary job payload.
      exclude: [
        ...PY_LAMBDA_ASSET_EXCLUDES, ...WORKER_TREE_ASSET_EXCLUDES,
        ...VERIFICATION_FIXTURE_PROVIDER_ASSET_EXCLUDES,
        '/aggregator/',
        '/processor/',
        '/research/',
      ],
      copy: [
        'mkdir -p /asset-output/api',
        `cp /asset-input/jobs/${jobFolder}/handler.py /asset-output/`,
        'cp -r /asset-input/shared /asset-output/',
        'cp /asset-input/api/projects.py /asset-output/api/',
        // document_generator's handle_job() does `from api.product_context import ...`
        // for both the product_report doc_type and the PRD/PR-FAQ product-context
        // injection — this file must ship in the bundle or both paths fail/degrade.
        'cp /asset-input/api/product_context.py /asset-output/api/',
        // INVARIANT: prompts land at the bundle ROOT (/var/task/prompts) —
        // shared/prompts.py::get_prompts_dir resolves that path first.
        'cp -r /asset-input/api/prompts /asset-output/prompts',
      ],
    });
  };

  // Every allowlisted model (issue #96, grantClaudeModels) so any AI surface can be
  // repointed via the picker. Single source of truth kept in lockstep with
  // lambda/shared/model_config.py and lambda/stream/src/bedrock/model-override.ts.
  // Persona avatar image model — see model-allowlist.ts for its EOL deadline.
  const avatarImageModelResource = ctx.avatarImageModelArn;

  // Every job Lambda below is invoked with InvocationType='Event' (see
  // shared/aws.py::invoke_lambda_async), and AWS re-drives a FAILED async
  // invocation twice more by default, silently. That default is what turned one
  // prototype click into ~45 minutes: the function was killed at its own 15-min
  // ceiling, then re-run twice from scratch, each attempt re-writing the same
  // job row's progress so the UI looked like one job making no headway. Measured
  // live — a second START with the SAME request id is the signature.
  //
  // Zero, because an LLM generation is neither cheap nor idempotent and a retry
  // here buys nothing: the work restarts from the beginning with the same inputs
  // that just failed, and shared/jobs.py already records the job `failed` for
  // the UI to render, so the user can retry deliberately and see why. A hidden
  // retry only multiplies cost and delays the diagnosis.
  //
  // NOT a substitute for a failure destination — exhausted async invocations
  // land in ctx.asyncFailureDestination (#253). This only stops
  // the multiplier. And it does not affect the Step Functions path for PRD/PR-FAQ:
  // an EventInvokeConfig governs async invocations only, so createDocumentStateMachine's
  // own explicit, VISIBLE retries below are untouched.
  //
  // Scoped to these four on purpose. The other async targets in this app keep the
  // AWS default, because for them a re-drive is a benefit rather than a repeated
  // bill: `voc-manual-import-processor` re-does bounded, content-keyed work that
  // the processor's idempotency records already de-duplicate, and the scraper and
  // integration invocations are watermark-driven, so repeating one fetches from
  // where it left off. What sets these four apart is that ONE invocation is ONE
  // large generation: a re-drive re-pays for it in full and cannot succeed for a
  // reason the first attempt failed on.
  const JOB_ASYNC_RETRY_ATTEMPTS = 0;

  // One shape for the four: Python 3.15 on Graviton, the jobs asset, the API
  // layer, no async retry, a failure destination (ctx.asyncFailureDestination),
  // and Powertools named after the function.
  const createJobLambda = (
    id: string,
    job: {
      baseName: string;
      jobFolder: string;
      role: iam.Role;
      timeout: cdk.Duration;
      memorySize: number;
      environment: Record<string, string>;
    },
  ): lambda.Function => new lambda.Function(stack, id, {
    functionName: ctx.uniqueName(job.baseName),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: 'handler.lambda_handler',
    code: createJobLambdaCode(job.jobFolder),
    role: job.role,
    timeout: job.timeout,
    memorySize: job.memorySize,
    retryAttempts: JOB_ASYNC_RETRY_ATTEMPTS,
    onFailure: ctx.asyncFailureDestination,
    environment: {
      ...job.environment,
      POWERTOOLS_SERVICE_NAME: job.baseName,
      LOG_LEVEL: 'INFO',
    },
    layers: [apiLayer],
    logGroup: ctx.logGroup(`${id}Logs`, ctx.uniqueName(job.baseName)),
  });

  // Persona Generator Job Lambda
  const personaGeneratorRole = ctx.role('PersonaGeneratorRole');
  // (8.00.00, G148) a job's feedback reads: the window's projected Query and the sample's BatchGetItem
  // (shared/feedback.py query_feedback_by_date, shared/feedback_sampling.py), a cited review's GetItem; never a Scan.
  grantExactReads(feedbackTable, personaGeneratorRole, ['GetItem', 'Query', 'BatchGetItem']);
  // Personas (Put + Update) and, in replace mode, the personas it replaces (DeleteItem one by one,
  // shared/persona_replace.py clear_personas). No batch.
  grantExactReads(projectsTable, personaGeneratorRole, JOB_PROJECT_READS, JOB_PROJECT_WRITES_WITH_DELETE);
  grantExactReads(jobsTable, personaGeneratorRole, JOB_ROW_READS, JOB_ROW_WRITES);
  // (G148) the settings rows (GetItem), a scope's rows (Query) and the cache versions (BatchGetItem); never a Scan.
  grantExactReads(aggregatesTable, personaGeneratorRole, ['GetItem', 'Query', 'BatchGetItem']);
  kmsKey.grantEncryptDecrypt(personaGeneratorRole);
  grantClaudeModels(personaGeneratorRole, 'stream');
  personaGeneratorRole.addToPolicy(new iam.PolicyStatement({
    actions: ['bedrock:InvokeModel'],
    resources: [avatarImageModelResource],
  }));
  grantMarketplaceSubscription(personaGeneratorRole);
  // Its avatars: read, write, and in replace mode delete every version of a replaced persona's avatar
  // (lib/utils/workspace-object-deletes.ts); the deployment's avatars/* and one workspace id's ws/{id}/avatars/*
  // (3h-S6: a job in a workspace writes its personas' avatars there).
  grantWorkspaceObjects(rawDataBucket, personaGeneratorRole, ['avatars/*', WORKSPACE_AVATAR_OBJECTS]);
  // (8.00.00, G18) In a workspace, the replaced personas' delete records are also copied into that workspace's own
  // audit, AUDIT#WS#{ws} in voc-workspaces (lambda/shared/delete_audit.py workspace_twin): a new row's put there only.
  grantKeyScopedWrites(ctx.props.workspacesTable, personaGeneratorRole, ['PutItem'], [WORKSPACE_AUDIT_PARTITION]);

  const personaGeneratorLambda = createJobLambda('PersonaGeneratorJob', {
    baseName: 'voc-job-persona-generator',
    jobFolder: 'persona_generator',
    role: personaGeneratorRole,
    timeout: cdk.Duration.minutes(15),
    memorySize: 1024,
    environment: {
      ...projectTablesEnvironment,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      WORKSPACES_TABLE: ctx.props.workspacesTable.tableName,
    },
  });
  grantSharedMemoryRecall(personaGeneratorLambda, personaGeneratorRole, memoryRecall);
  // Board requests as a separate evidence source (opt-in per generation, read-only).
  wireFeatureRequestEvidence(featureRequestsTable, personaGeneratorRole, [personaGeneratorLambda]);

  // Document Generator Job Lambda (PRD/PRFAQ)
  const documentGeneratorRole = ctx.role('DocumentGeneratorRole');
  grantExactReads(feedbackTable, documentGeneratorRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148, as the persona generator's)
  // New document versions (transactions of Put + Update, shared/document_versions.py); never a delete.
  grantExactReads(projectsTable, documentGeneratorRole, JOB_PROJECT_READS, JOB_PROJECT_WRITES);
  grantExactReads(jobsTable, documentGeneratorRole, JOB_ROW_READS, JOB_ROW_WRITES);
  // Model picker: read per-surface overrides (documents/prototype) from aggregates.
  grantExactReads(aggregatesTable, documentGeneratorRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148)
  // Prototype pin feedback (§6.2): each built prototype gets ONE `prototype_pin`
  // feedback form, created by a conditional put (attribute_not_exists), born carrying the project's Validate card
  // (G185). shared/prototype_pins.py::ensure_pin_form. No Delete. Its one Update closes the card on the version the
  // build left (shared/prototype_validation.py close_card): the forms partitions and that update's attributes only.
  aggregatesTable.grant(documentGeneratorRole, 'dynamodb:PutItem');
  grantKeyScopedWrites(aggregatesTable, documentGeneratorRole, ['UpdateItem'], CLOSE_CARD_PARTITIONS,
    CLOSE_CARD_ATTRIBUTES, { noReturnValues: true });
  kmsKey.grantEncryptDecrypt(documentGeneratorRole);
  // Opus 5.5 (the prototype-builder default) is part of the allowlist,
  // so the Claude grant already covers it — no separate grant needed. `stream`
  // (7.104.00): the Product tab's extract reads its answer over ConverseStream
  // (lambda/shared/product_extract_model.py), which is
  // bedrock:InvokeModelWithResponseStream on the same allowlisted models.
  grantClaudeModels(documentGeneratorRole, 'stream');
  // Product context, read only: the extracted text of every product source (PRD/PR-FAQ generation, the product
  // report, the extract's text sources, under extracted/) and, since 7.104.00, an uploaded image itself, which the
  // extract sends (owner decision 8: the copy the browser resized before its upload, under raw/;
  // lambda/shared/product_extract.py derives both keys and reads no other object). Never an upload under source/ (a
  // PDF, DOCX or PPTX, read on the projects API's twin). No ListBucket anywhere on this role (8.00.00), so a missing key
  // answers 403, not 404: a ClientError either way, and product_extract reads no source it has no row for. ONE statement with
  // the two object patterns, GetObject only: a second statement put this role's inline policy past 70% of its quota
  // (api-stack-mcp.test.ts). raw/* stays whole (it holds Markdown and text uploads too,
  // whose text extracted/* already grants): naming the four image extensions instead (raw/*.png, *.jpg, *.gif,
  // *.webp, lambda/shared/image_limits.py) puts three more resources in this statement and the policy at 7,451 of
  // 10,240 characters, past that 70% (7,168), and the code reads raw/ only by a key it derives with an image's
  // extension (product_doc_raw_key). Since 3h-S8 a workspace's projects' text too, by its own pattern
  // (WORKSPACE_PRODUCT_SOURCE_TEXT_READ: the extract runs in its job's workspace), and since 8.00.00 a workspace's
  // image upload (WORKSPACE_PRODUCT_SOURCE_IMAGE_READ: the key product_doc_raw_key derives under ws/{ws}/).
  documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject'],
    resources: [
      PRODUCT_SOURCE_TEXT_READ, WORKSPACE_PRODUCT_SOURCE_TEXT_READ,
      PRODUCT_SOURCE_IMAGE_READ, WORKSPACE_PRODUCT_SOURCE_IMAGE_READ,
    ].map((key) => rawDataBucket.arnForObjects(key)),
  }));
  // Prototype HTML: write new prototypes + read prior ones (feedback-driven
  // regeneration reads the prior prototype's HTML back out of S3). The object reads and puts are scoped to
  // these prefixes. No delete: the job never removes a prototype (a document delete is the projects API's).
  // Since 3h-S7's drafts part 2 a workspace's too: one workspace id's ws/{id}/prototypes/* (a draft job reads its base
  // and writes its draft object there, keys built from its job's scope only). One statement for both prefixes
  // (GetObject, PutObject; the key's encrypt and decrypt above): the role's inline policy is near its quota
  // (api-stack-mcp.test.ts).
  // No s3:ListBucket (8.00.00, TENETS.md tenet 6): the job lists nothing, and a bucket-wide ListBucket let it list every
  // key name of the raw bucket, every workspace's included. An s3:prefix condition would not keep the 404 a missing key
  // answers (a GetObject carries no prefix), so the job reads a 403 on a key it is granted as missing
  // (lambda/jobs/document_generator/handler.py `_s3`, shared/aws.py is_unlisted_missing_s3_object).
  documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject', 's3:PutObject'],
    resources: ['prototypes/*', WORKSPACE_PROTOTYPE_OBJECTS].map((key) => rawDataBucket.arnForObjects(key)),
  }));
  // The company logo (Company → Design system), inlined into a prototype as a data: URL
  // (lambda/shared/company_logo.py): VocCoreStack's read-only managed policy (KMS decrypt is granted above).
  documentGeneratorRole.addManagedPolicy(companyLogoReadPolicy);
  // A workspace prototype build's pin form lookup row (3h-S7's build, lambda/shared/workspace_routing.py hold_lookup):
  // the stack's one PinFormLookupPolicy, the projects API's too (put and get on FORM#pf_ only, no delete), attached by
  // the role, and the workspaces table key's write actions; no new resource and nothing inline.
  const pinFormLookupEnv = grantPinFormLookup(documentGeneratorRole, ctx.props.workspacesTable);

  const documentGeneratorLambda = createJobLambda('DocumentGeneratorJob', {
    baseName: 'voc-job-document-generator',
    jobFolder: 'document_generator',
    role: documentGeneratorRole,
    timeout: cdk.Duration.minutes(15),
    memorySize: 1024,
    environment: {
      ...projectTablesEnvironment,
      ...pinFormLookupEnv,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
      // No PROTOTYPES_CDN_URL: this job writes prototype HTML to S3 but no
      // longer builds its URL. That moved to the projects API, which signs it
      // per request (issue #229).
    },
  });
  // (its table grants above decrypt with the same key: no second kms:Decrypt statement, which put its inline policy
  // past 70% once the product sources' read named the deployment's and a workspace's patterns apart)
  grantSharedMemoryRecall(documentGeneratorLambda, documentGeneratorRole, { ...memoryRecall, keyDecryptGranted: true });
  // Board requests as a separate evidence source (`data_sources.feature_requests`, read-only).
  wireFeatureRequestEvidence(featureRequestsTable, documentGeneratorRole, [documentGeneratorLambda]);

  // Document Merger Job Lambda
  const documentMergerRole = ctx.role('DocumentMergerRole');
  grantExactReads(feedbackTable, documentMergerRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148, as the persona generator's)
  // The merged document (shared/project_writes.py create_counted_project_child: Put + Update); never a delete.
  grantExactReads(projectsTable, documentMergerRole, JOB_PROJECT_READS, JOB_PROJECT_WRITES);
  grantExactReads(jobsTable, documentMergerRole, JOB_ROW_READS, JOB_ROW_WRITES);
  // Model picker: read the documents-surface override from aggregates.
  grantExactReads(aggregatesTable, documentMergerRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148)
  kmsKey.grantEncryptDecrypt(documentMergerRole);
  grantClaudeModels(documentMergerRole, 'invoke');

  const documentMergerLambda = createJobLambda('DocumentMergerJob', {
    baseName: 'voc-job-document-merger',
    jobFolder: 'document_merger',
    role: documentMergerRole,
    timeout: cdk.Duration.minutes(10),
    memorySize: 1024,
    environment: {
      ...projectTablesEnvironment,
    },
  });
  // Board requests (8.00.00): as the merge names them, or when what it merges was made from them (read-only).
  wireFeatureRequestEvidence(featureRequestsTable, documentMergerRole, [documentMergerLambda]);

  // Persona Importer Job Lambda
  const personaImporterRole = ctx.role('PersonaImporterRole');
  // Imported personas (put_project_item_and_increment: Put + Update); it never replaces or deletes one. (8.00.00, G148)
  // and reads nothing of voc-projects: that one transaction is its only call there (the persona's conditional Put and
  // META's conditional count, no ConditionCheck), so the grant is write-only, on the table alone.
  grantWrites(projectsTable, personaImporterRole, JOB_PROJECT_WRITES);
  grantExactReads(jobsTable, personaImporterRole, JOB_ROW_READS, JOB_ROW_WRITES);
  // Model picker: read the documents-surface override from aggregates.
  grantExactReads(aggregatesTable, personaImporterRole, ['GetItem', 'Query', 'BatchGetItem']);   // (G148)
  kmsKey.grantEncryptDecrypt(personaImporterRole);
  grantClaudeModels(personaImporterRole, 'invoke');
  personaImporterRole.addToPolicy(new iam.PolicyStatement({
    actions: ['bedrock:InvokeModel'],
    resources: [avatarImageModelResource],
  }));
  grantMarketplaceSubscription(personaImporterRole);
  // A new avatar per imported persona (put) and the owner check reads (get, list); it deletes none. The deployment's
  // avatars/* and one workspace id's ws/{id}/avatars/* (3h-S6: an import in a workspace writes its avatar there).
  for (const avatars of ['avatars/*', WORKSPACE_AVATAR_OBJECTS]) {
    rawDataBucket.grantRead(personaImporterRole, avatars);
    rawDataBucket.grantPut(personaImporterRole, avatars);
  }

  const personaImporterLambda = createJobLambda('PersonaImporterJob', {
    baseName: 'voc-job-persona-importer',
    jobFolder: 'persona_importer',
    role: personaImporterRole,
    timeout: cdk.Duration.minutes(5),
    memorySize: 512,
    environment: {
      PROJECTS_TABLE: projectsTable.tableName,
      AGGREGATES_TABLE: aggregatesTable.tableName,
      JOBS_TABLE: jobsTable.tableName,
      RAW_DATA_BUCKET: rawDataBucket.bucketName,
    },
  });

  // A lease loser self-redelivers once before its own budget becomes too
  // small (shared/jobs.py recover_job_execution_claim), so an owner crash
  // still has a durable post-expiry attempt. Grant by deterministic physical
  // name instead of Function.grantInvoke: the function already depends on its
  // role, and a role policy that GetAtts the function creates a CloudFormation
  // cycle. grantInvokeByName writes the colon-form `function:<name>` ARN; a
  // slash-form `function/<name>` matches no function and denied the requeue.
  grantInvokeByName(stack, personaGeneratorRole, [ctx.uniqueName('voc-job-persona-generator')]);
  grantInvokeByName(stack, documentGeneratorRole, [ctx.uniqueName('voc-job-document-generator')]);
  grantInvokeByName(stack, documentMergerRole, [ctx.uniqueName('voc-job-document-merger')]);
  grantInvokeByName(stack, personaImporterRole, [ctx.uniqueName('voc-job-persona-importer')]);

  // Wire job Lambda function names into the Projects API + grant invoke
  for (const fn of projectsFunctions) {
    fn.addEnvironment('PERSONA_GENERATOR_FUNCTION', personaGeneratorLambda.functionName);
    fn.addEnvironment('DOCUMENT_GENERATOR_FUNCTION', documentGeneratorLambda.functionName);
    fn.addEnvironment('DOCUMENT_MERGER_FUNCTION', documentMergerLambda.functionName);
    fn.addEnvironment('PERSONA_IMPORTER_FUNCTION', personaImporterLambda.functionName);
  }
  personaGeneratorLambda.grantInvoke(projectsRole);
  documentGeneratorLambda.grantInvoke(projectsRole);
  documentMergerLambda.grantInvoke(projectsRole);
  personaImporterLambda.grantInvoke(projectsRole);

  // PRD/PR-FAQ generation runs as a Step Functions workflow: each LLM step is
  // its own Lambda invocation, so a long CJK document (whose steps auto-continue
  // past maxTokens and can run minutes each) never overruns the single 15-min
  // Lambda budget. Intermediate step text is stashed in S3 (claim-check) under
  // scratch/document_jobs/* — SF state stays well under its 256KB ceiling. The object actions the job calls there
  // (get, put, and the batch delete of its own scratch once saved), never CDK's grantReadWrite, whose s3:List* on the
  // bucket is a bucket-wide ListBucket (8.00.00: the role lists nothing).
  documentGeneratorRole.addToPrincipalPolicy(new iam.PolicyStatement({
    actions: ['s3:GetObject', 's3:PutObject', 's3:DeleteObject'],
    resources: [rawDataBucket.arnForObjects('scratch/document_jobs/*')],
  }));
  const documentStateMachine = createDocumentStateMachine(ctx, documentGeneratorLambda);
  documentStateMachine.grantStartExecution(projectsRole);
  for (const fn of projectsFunctions) fn.addEnvironment('DOCUMENT_STATE_MACHINE_ARN', documentStateMachine.stateMachineArn);
  return {
    documentGeneratorLambda,
    projectJobLambdas: [personaGeneratorLambda, documentGeneratorLambda, documentMergerLambda, personaImporterLambda],
  };
}
