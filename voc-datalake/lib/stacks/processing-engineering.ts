/**
 * The engineering agents' part of VocProcessingStack (docs/autonomous-engineering.md): their connector broker
 * (engineering-broker.ts), their bus, inbox router, board API and report builder (engineering-bus.ts), and their
 * AgentCore runtime (engineering-runtime.ts). On by default; with `-c engineeringAgents=false` nothing is made
 * (addEngineeringRuntime makes nothing either). Moved out of processing-stack-consolidated.ts in 7.35.00 so that stack
 * keeps to its line limit with both the workspace work and the engineering agents in it.
 */
import type * as dynamodb from 'aws-cdk-lib/aws-dynamodb';
import type * as kms from 'aws-cdk-lib/aws-kms';
import type * as lambda from 'aws-cdk-lib/aws-lambda';
import type * as s3 from 'aws-cdk-lib/aws-s3';
import type { Construct } from 'constructs';
import { createEngineeringAppTokens } from './engineering-app-tokens';
import { createEngineeringIssuesConfig, issuesConfigDeployed } from './engineering-issues-config';
import { EngineeringBroker, engineeringAgentsEnabled } from './engineering-broker';
import { EngineeringBus } from './engineering-bus';
import { type EngineeringPeers, addEngineeringRuntime } from './engineering-runtime';
import { grantRealtimePublish, type RealtimePublishing } from '../utils/realtime';

export interface ProcessingEngineeringProps {
  uniqueName: (baseName: string) => string;
  /** The agent roles' IAM role names (the stack's `uniqueNamePattern(ENGINEERING_ROLE_NAME_TEMPLATE)`). */
  roleNamePattern: string;
  layer: lambda.ILayerVersion;
  kmsKey: kms.IKey;
  deploymentPrefix: string | undefined;
  aggregatesTable: dynamodb.ITable;
  agentsTable: dynamodb.ITable;
  rawDataBucket: s3.IBucket;
  /** voc-engineering and voc-eng-workspace (VocCoreStack, made only with the flag). */
  engineeringTable?: dynamodb.ITable;
  engineeringWorkspaceBucket?: s3.IBucket;
  /** voc-workspaces (VocCoreStack): the board's and the broker's freeze reads (engineering/freeze.py). */
  workspacesTable: dynamodb.ITable;
  /** (8.00.00, G246) The web app's domain (VocCoreStack): the broker names a run's report page there. */
  frontendDomainName: string;
  /** The deployment's plugins (pluginStatus): the GitHub Issues settings function exists only with github_issues. */
  enabledSources: readonly string[];
  /** The shared API-credentials secret (VocIngestionStack), for the GitHub Issues settings function. */
  apiSecretsArn?: string;
  /** (8.00.00) The workspaces' parameters' prefixed base path (lib/utils/workspace-secrets.ts): the GitHub Issues
   *  settings function's follow of a workspace's own source. */
  parameterBasePath: string;
  /** VocCoreStack's Event API (core-realtime.ts): (8.00.00) the inbox router tells a run's starter that the run
   *  changed, on `runs` (engineering/bus/notices.py, docs/realtime.md). */
  realtime: RealtimePublishing;
}

/**
 * The broker, the GitHub Apps' token function (7.45.00, engineering-app-tokens.ts: it shares the broker's signing layer)
 * and the bus (with the flag only), then the runtime, which the peers wire to them.
 */
export function addProcessingEngineering(scope: Construct, props: ProcessingEngineeringProps): void {
  const { uniqueName, layer, kmsKey, roleNamePattern } = props;
  let peers: EngineeringPeers | undefined;
  if (engineeringAgentsEnabled(scope)) {
    if (!props.engineeringTable) throw new Error('engineeringAgents needs VocCoreStack\'s voc-engineering table');
    if (!props.engineeringWorkspaceBucket) {
      throw new Error('engineeringAgents needs VocCoreStack\'s voc-eng-workspace bucket');
    }
    const broker = new EngineeringBroker(scope, 'EngineeringBroker', {
      uniqueName, layer, roleNamePattern, kmsKey, deploymentPrefix: props.deploymentPrefix,
      engineeringTable: props.engineeringTable, workspaceBucket: props.engineeringWorkspaceBucket,
      aggregatesTable: props.aggregatesTable, agentsTable: props.agentsTable, workspacesTable: props.workspacesTable,
      frontendDomainName: props.frontendDomainName,
    });
    createEngineeringAppTokens(scope, {
      uniqueName, layer, signingLayer: broker.signingLayer, kmsKey, deploymentPrefix: props.deploymentPrefix,
      agentsTable: props.agentsTable,
    });
    // The GitHub Issues source's settings for the connections (7.50.02, engineering-issues-config.ts), with that plugin.
    if (issuesConfigDeployed(scope, props.enabledSources)) {
      if (!props.apiSecretsArn) throw new Error('the GitHub Issues settings function needs VocIngestionStack\'s secretsArn');
      createEngineeringIssuesConfig(scope, { uniqueName, layer, secretsArn: props.apiSecretsArn,
        parameterBasePath: props.parameterBasePath, kmsKey });
    }
    const bus = new EngineeringBus(scope, 'EngineeringBus', {
      uniqueName, layer, roleNamePattern, kmsKey, engineeringTable: props.engineeringTable,
      workspaceBucket: props.engineeringWorkspaceBucket, workspacesTable: props.workspacesTable,
    });
    // (8.00.00) The run monitor's push: the router, which writes every message of a run's conversation, tells the
    // run's starter on `runs`. Not the runtime's functions: their 4 KB environments have no room for the host.
    grantRealtimePublish(props.realtime, 'runs', [bus.router]);
    peers = {
      deadLetterQueue: bus.dlq, bus: bus.bus, board: bus.board, boardUrl: bus.boardUrl, broker: broker.function,
      brokerUrl: broker.url, connectionParameters: broker.connectionParameters,
      addPublisher: (statementId, role, source) => bus.addPublisher(statementId, role, source),
      admitRuntime: (role, functionName) => broker.admitRuntime(role, functionName),
      admitStart: (role, functionName) => broker.admitStart(role, functionName),
    };
  }
  // The runtime (one AgentCore session per agent; engineering-runtime.ts, engineering-agentcore.ts): its agent roles
  // call the board and the broker and publish on the bus; its supervisor rule's undelivered ticks go to the bus's
  // dead-letter queue.
  addEngineeringRuntime(scope, {
    uniqueName, layer, kmsKey, engineeringTable: props.engineeringTable, agentsTable: props.agentsTable,
    aggregatesTable: props.aggregatesTable, rawDataBucket: props.rawDataBucket, peers, workspaceBucket: props.engineeringWorkspaceBucket,
    workspacesTable: props.workspacesTable,
  });
}
