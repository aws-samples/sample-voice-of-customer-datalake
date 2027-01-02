/**
 * Test support: every name in a synthesized template that the deployment
 * prefix is supposed to reach.
 *
 * This is the surface `-c deploymentPrefix=<p>` has to cover completely, and
 * the surface it must leave untouched when unset. Extracting it as data lets
 * one guard state both halves, and — when the byte-identity hash moves — makes
 * the failure legible: a name-level diff instead of "the sha changed".
 */

import { isRecord } from './guards';
import { byCodeUnit } from '../utils/compare';

/**
 * A physical-name-bearing property, spelled AS CLOUDFORMATION EMITS IT.
 *
 * The CFN property name and the CDK L2 construct property name differ for four
 * of the resources here — `AliasName`/`alias`, `ClientName`/`userPoolClientName`,
 * `Domain`/`domainPrefix`, `Name`/`restApiName` — and this list is matched
 * against a synthesized template, so an L2 spelling produces an entry that can
 * never match and silently leaves that name uninventoried. It did: `Alias`,
 * `DomainPrefix`, `RestApiName` and `UserPoolClientName` were listed while the
 * KMS alias, the Cognito hosted-UI domain (the name `uniqueDnsName()` exists
 * for), the user-pool client name and the API usage plan went uncovered by both
 * the readable half of the byte-identity guard and the exhaustive prefix
 * mapping.
 *
 * `unlistedNameProperties` below is what keeps the list honest from here on: a
 * resource whose name property is missing fails a test instead of going
 * unexamined.
 */
const NAME_PROPERTIES = [
  'AgentRuntimeName', // AWS::BedrockAgentCore::Runtime — the voice personas' relay (voice-relay.ts)
  'AlarmName', // AWS::CloudWatch::Alarm
  'AliasName', // AWS::KMS::Alias
  'BucketName', // AWS::S3::Bucket
  'ClientName', // AWS::Cognito::UserPoolClient
  'DesignParameterName', // Custom::CdnSigningKeys — the design-tool tokens' SSM parameter its handler copies into (core-cdn-signing.ts)
  'DigestParameterName', // Custom::CdnSigningKeys — the deployment's digest key, the SSM parameter its handler mints once (G79)
  'Domain', // AWS::Cognito::UserPoolDomain — the hosted-UI prefix
  'FunctionName', // AWS::Lambda::Function
  'IdentityPoolName', // AWS::Cognito::IdentityPool
  'LogGroupName', // AWS::Logs::LogGroup
  'Name', // AWS::Events::Rule, AWS::ApiGateway::RestApi, AWS::SecretsManager::Secret, …
  'ParameterName', // Custom::RadarExaKeyCleanup, Custom::CdnSigningKeys — the SSM parameter each handler deletes or writes
  'QueueName', // AWS::SQS::Queue
  'recordParameter', // Custom::FablePrice — the SSM parameter its handler writes (engineering-fable-price.ts)
  'RepositoryName', // AWS::ECR::Repository — the engineering agents' images (engineering-agentcore.ts)
  'RoleName', // AWS::IAM::Role — only a role named on purpose (7.71.00: the trials' scheduler role)
  'StateMachineName', // AWS::StepFunctions::StateMachine
  'TableName', // AWS::DynamoDB::Table
  'TopicName', // AWS::SNS::Topic
  'UsagePlanName', // AWS::ApiGateway::UsagePlan
  'UserPoolName', // AWS::Cognito::UserPool
] as const;

export interface NameInventory {
  /** `Type ResourceProperty = name`, sorted. Physical names. */
  physicalNames: string[];
  /** CloudFormation `Outputs[*].Export.Name`, sorted. */
  exportNames: string[];
  /** Every literal string in an IAM policy `Resource` that names a VoC resource. */
  policyResources: string[];
  /** Lambda environment entries whose value looks like a VoC resource name. */
  environmentNames: string[];
}

/**
 * Render a template value that may be an `Fn::Join` of literals and tokens
 * (which is how CDK emits `${base}-${Aws.ACCOUNT_ID}-${Aws.REGION}`) into a
 * comparable string. Tokens become `<AWS::AccountId>` / `<AWS::Region>` so the
 * literal part — the part naming carries — is what gets compared.
 */
function renderName(value: unknown): string | undefined {
  if (typeof value === 'string') return value;
  if (!isRecord(value)) return undefined;
  const join = value['Fn::Join'];
  if (Array.isArray(join) && join.length === 2 && typeof join[0] === 'string' && Array.isArray(join[1])) {
    const parts = join[1].map((part) => renderName(part));
    if (parts.some((part) => part === undefined)) return undefined;
    return parts.join(join[0]);
  }
  const ref = value['Ref'];
  if (typeof ref === 'string') return `<${ref}>`;
  const getAtt = value['Fn::GetAtt'];
  if (Array.isArray(getAtt) && getAtt.every((part) => typeof part === 'string')) {
    return `<${getAtt.join('.')}>`;
  }
  return undefined;
}

/** `value` rendered as a name, when that name is a VoC one; otherwise `undefined`. */
function vocName(value: unknown): string | undefined {
  const rendered = renderName(value);
  return rendered?.includes('voc') ? rendered : undefined;
}

/** Add each VoC name among a statement's `Resource` (a single value or a list). */
function addResourceNames(resource: unknown, into: Set<string>): void {
  for (const entry of Array.isArray(resource) ? resource : [resource]) {
    const name = vocName(entry);
    if (name !== undefined) into.add(name);
  }
}

/** Collect every `Resource` string reachable from a policy document. */
function collectPolicyResources(node: unknown, into: Set<string>): void {
  if (Array.isArray(node)) {
    for (const item of node) collectPolicyResources(item, into);
    return;
  }
  if (!isRecord(node)) return;
  for (const [key, value] of Object.entries(node)) {
    if (key === 'Resource') addResourceNames(value, into);
    collectPolicyResources(value, into);
  }
}

/** A resource's Lambda-style `Environment.Variables`, or `{}`. */
function environmentVariables(props: Record<string, unknown>): Record<string, unknown> {
  const environment = isRecord(props.Environment) ? props.Environment : undefined;
  return environment && isRecord(environment.Variables) ? environment.Variables : {};
}

/** Every rendered `Export.Name` among the template's outputs. */
function exportedNames(template: Record<string, unknown>): Set<string> {
  const names = new Set<string>();
  const outputs = isRecord(template.Outputs) ? template.Outputs : {};
  for (const output of Object.values(outputs)) {
    const exported = isRecord(output) && isRecord(output.Export) ? renderName(output.Export.Name) : undefined;
    if (exported) names.add(exported);
  }
  return names;
}

/** Each resource of a template as its `Type` (`?` when missing) and `Properties` (`{}` when missing). */
function* templateResources(
  template: Record<string, unknown>,
): Generator<{ type: string; props: Record<string, unknown> }> {
  const resources = isRecord(template.Resources) ? template.Resources : {};
  for (const resource of Object.values(resources)) {
    if (!isRecord(resource)) continue;
    const type = typeof resource.Type === 'string' ? resource.Type : '?';
    const props = isRecord(resource.Properties) ? resource.Properties : {};
    yield { type, props };
  }
}

export function nameInventory(template: Record<string, unknown>): NameInventory {
  const physicalNames = new Set<string>();
  const policyResources = new Set<string>();
  const environmentNames = new Set<string>();

  for (const { type, props } of templateResources(template)) {

    for (const property of NAME_PROPERTIES) {
      const name = vocName(props[property]);
      if (name !== undefined) physicalNames.add(`${type} ${property} = ${name}`);
    }

    // Cognito nests the hosted-UI domain prefix, and DynamoDB/Lambda nest
    // nothing — but the environment block is where resolved names reach
    // runtime code, which is exactly where a missed prefix goes unnoticed.
    for (const [key, value] of Object.entries(environmentVariables(props))) {
      const name = vocName(value);
      if (name !== undefined) environmentNames.add(`${key} = ${name}`);
    }

    collectPolicyResources(props.PolicyDocument, policyResources);
    collectPolicyResources(props.Policies, policyResources);
  }

  const sorted = (values: Set<string>): string[] => [...values].sort(byCodeUnit);
  return {
    physicalNames: sorted(physicalNames),
    exportNames: sorted(exportedNames(template)),
    policyResources: sorted(policyResources),
    environmentNames: sorted(environmentNames),
  };
}

/**
 * Resource properties that render to a VoC name but are NOT in
 * {@link NAME_PROPERTIES} — i.e. names the inventory is silently missing.
 *
 * The guard on the guard. {@link nameInventory} is only as exhaustive as its
 * list of property names, and a list that is wrong in the "too narrow"
 * direction fails OPEN: the missing name simply never appears, so the
 * byte-identity comparison and the exhaustive prefix mapping both pass while
 * saying nothing about it. Four names were in that state.
 *
 * Only TOP-LEVEL properties are considered, because that is where
 * CloudFormation puts a physical name — always. Nested VoC strings are ARNs in
 * policy documents, Lambda environment values and inline handler source, and
 * the first two have their own inventories above.
 *
 * @param exempt properties established NOT to be physical names, even though
 * their value mentions `voc` — a `Description`, a tag, an inline literal. The
 * escape hatch matters: without one, the only way to quiet this guard is to add
 * the property to {@link NAME_PROPERTIES}, which would then feed a non-name into
 * both the baseline inventory and the exhaustive prefix mapping. It is empty for
 * the app as it stands, so the parameter is exercised by a unit case rather than
 * by a standing list nobody can verify.
 */
export function unlistedNameProperties(
  template: Record<string, unknown>,
  exempt: readonly string[] = [],
): string[] {
  const listed: readonly string[] = [...NAME_PROPERTIES, ...exempt];
  const unlisted = new Set<string>();
  for (const { type, props } of templateResources(template)) {
    for (const [property, value] of Object.entries(props)) {
      if (listed.includes(property)) continue;
      const rendered = renderName(value);
      if (rendered?.includes('voc')) unlisted.add(`${type} ${property} = ${rendered}`);
    }
  }
  return [...unlisted].sort(byCodeUnit);
}
