/**
 * A policy document's size as IAM counts it AFTER CloudFormation resolves its intrinsics, each to the string it becomes
 * in the synth's account and Region: a table's ARN with its real name, an S3 object ARN with its bucket and key, an
 * import followed to the exporting stack's resource. policy-size.ts's estimate counts every token as 90 characters; a
 * role near IAM's 10,240-character inline quota (the sum of its inline policies) is judged by this measure instead,
 * across the WHOLE app's templates (lib/stacks/retention-inline-quota.test.ts).
 *
 * A physical name CloudFormation generates (no name property) is written as CloudFormation writes one:
 * `<stack>-<logical id, cut at 30>-<13 characters>`, 64 at most. An intrinsic this module does not know (a condition's
 * `Fn::If`, an attribute without an ARN form) counts as policy-size.ts's 90 characters.
 */
import { isRecord } from './guards';

/** policy-size.ts's per-token estimate, for what this module cannot resolve. */
const UNRESOLVED = 'x'.repeat(90);
/** CloudFormation's generated name suffix (13 characters). */
const GENERATED_SUFFIX = 'ABCDEFGHIJKLM';
/** A KMS key id (a UUID) and a user pool id's random part, at their real lengths. */
const KEY_ID = '0123abcd-0123-4567-89ab-0123456789ab';
const POOL_SUFFIX = 'AbCdEfGhI';

/** The property that names a resource of each type, when the template sets it. */
const NAME_PROPERTY: Readonly<Record<string, string>> = {
  'AWS::DynamoDB::Table': 'TableName', 'AWS::S3::Bucket': 'BucketName', 'AWS::Lambda::Function': 'FunctionName',
  'AWS::SQS::Queue': 'QueueName', 'AWS::IAM::Role': 'RoleName', 'AWS::SNS::Topic': 'TopicName',
  'AWS::StepFunctions::StateMachine': 'StateMachineName', 'AWS::Events::EventBus': 'Name',
  'AWS::Logs::LogGroup': 'LogGroupName', 'AWS::IAM::ManagedPolicy': 'ManagedPolicyName',
};

/** A resource's ARN from its physical name, per type (`{n}` the name, `{r}` the Region, `{a}` the account). */
const ARN_FORM: Readonly<Record<string, string>> = {
  'AWS::DynamoDB::Table': 'arn:aws:dynamodb:{r}:{a}:table/{n}', 'AWS::S3::Bucket': 'arn:aws:s3:::{n}',
  'AWS::Lambda::Function': 'arn:aws:lambda:{r}:{a}:function:{n}', 'AWS::SQS::Queue': 'arn:aws:sqs:{r}:{a}:{n}',
  'AWS::IAM::Role': 'arn:aws:iam::{a}:role/{n}', 'AWS::KMS::Key': 'arn:aws:kms:{r}:{a}:key/{n}',
  'AWS::Cognito::UserPool': 'arn:aws:cognito-idp:{r}:{a}:userpool/{n}', 'AWS::SNS::Topic': 'arn:aws:sns:{r}:{a}:{n}',
  'AWS::StepFunctions::StateMachine': 'arn:aws:states:{r}:{a}:stateMachine:{n}',
  'AWS::Events::EventBus': 'arn:aws:events:{r}:{a}:event-bus/{n}', 'AWS::IAM::ManagedPolicy': 'arn:aws:iam::{a}:policy/{n}',
  'AWS::Logs::LogGroup': 'arn:aws:logs:{r}:{a}:log-group:{n}:*',
};

/** The app's templates, by stack artifact id, and where the resolved strings live. */
export interface ResolveScope {
  readonly templates: Readonly<Record<string, unknown>>;
  readonly account: string;
  readonly region: string;
}

/** Resolves the intrinsics of one stack's values. */
class Resolver {
  private readonly exports = new Map<string, { readonly stack: string; readonly value: unknown }>();
  private readonly pseudoParameters: Readonly<Record<string, string>>;

  constructor(private readonly scope: ResolveScope) {
    this.pseudoParameters = {
      'AWS::Partition': 'aws', 'AWS::Region': scope.region, 'AWS::AccountId': scope.account, 'AWS::URLSuffix': 'amazonaws.com',
    };
    for (const [stack, template] of Object.entries(scope.templates)) {
      const outputs = isRecord(template) && isRecord(template.Outputs) ? Object.values(template.Outputs) : [];
      for (const output of outputs) {
        const name = isRecord(output) && isRecord(output.Export) ? output.Export.Name : undefined;
        if (typeof name === 'string' && isRecord(output)) this.exports.set(name, { stack, value: output.Value });
      }
    }
  }

  /** `value` with every intrinsic it holds replaced by its resolved string. */
  resolve(stack: string, value: unknown): unknown {
    if (Array.isArray(value)) return value.map((item) => this.resolve(stack, item));
    if (!isRecord(value)) return value;
    const [only] = Object.keys(value);
    if (only !== undefined && Object.keys(value).length === 1 && (only === 'Ref' || only.startsWith('Fn::'))) {
      return this.intrinsic(stack, only, value[only]);
    }
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, this.resolve(stack, item)]));
  }

  private intrinsic(stack: string, name: string, argument: unknown): string {
    if (name === 'Ref' && typeof argument === 'string') return this.ref(stack, argument);
    if (name === 'Fn::GetAtt' && Array.isArray(argument)) {
      const [logicalId, attribute] = argument;
      if (typeof logicalId === 'string' && typeof attribute === 'string') return this.getAtt(stack, logicalId, attribute);
    }
    if (name === 'Fn::Join' && Array.isArray(argument)) return this.join(stack, argument);
    if (name === 'Fn::ImportValue') return this.importValue(stack, argument);
    if (name === 'Fn::Sub' && typeof argument === 'string') return this.sub(stack, argument);
    return UNRESOLVED;
  }

  private join(stack: string, argument: readonly unknown[]): string {
    const [separator, parts] = argument;
    if (typeof separator !== 'string' || !Array.isArray(parts)) return UNRESOLVED;
    return parts.map((part) => this.text(stack, part)).join(separator);
  }

  private importValue(stack: string, argument: unknown): string {
    const exported = this.exports.get(this.text(stack, argument));
    return exported === undefined ? UNRESOLVED : this.text(exported.stack, exported.value);
  }

  private sub(stack: string, text: string): string {
    return text.replace(/\$\{([^}]+)\}/g, (_match, variable: string) => {
      const [logicalId, attribute] = variable.split('.', 2);
      if (logicalId === undefined) return UNRESOLVED;
      return attribute === undefined ? this.ref(stack, logicalId) : this.getAtt(stack, logicalId, attribute);
    });
  }

  private text(stack: string, value: unknown): string {
    const resolved = this.resolve(stack, value);
    return typeof resolved === 'string' ? resolved : UNRESOLVED;
  }

  private pseudo(stack: string, name: string): string | undefined {
    if (name === 'AWS::StackName') return stack;
    return this.pseudoParameters[name];
  }

  private resource(stack: string, logicalId: string): Record<string, unknown> | undefined {
    const resource = resourcesOf(this.scope, stack)[logicalId];
    return isRecord(resource) ? resource : undefined;
  }

  private ref(stack: string, name: string): string {
    const pseudo = this.pseudo(stack, name);
    if (pseudo !== undefined) return pseudo;
    const type = this.resource(stack, name)?.Type;
    if (type === 'AWS::SQS::Queue') {
      return `https://sqs.${this.scope.region}.amazonaws.com/${this.scope.account}/${this.physicalName(stack, name)}`;
    }
    if (type === 'AWS::SNS::Topic') return this.getAtt(stack, name, 'Arn');
    return this.physicalName(stack, name);
  }

  private physicalName(stack: string, logicalId: string): string {
    const resource = this.resource(stack, logicalId);
    const type = typeof resource?.Type === 'string' ? resource.Type : '';
    if (type === 'AWS::KMS::Key') return KEY_ID;
    if (type === 'AWS::Cognito::UserPool') return `${this.scope.region}_${POOL_SUFFIX}`;
    const property = NAME_PROPERTY[type];
    const named = property === undefined ? undefined : recordValue(resource?.Properties, property);
    if (named !== undefined) return this.text(stack, named);
    return `${stack}-${logicalId.slice(0, 30)}-${GENERATED_SUFFIX}`.slice(0, 64);
  }

  private getAtt(stack: string, logicalId: string, attribute: string): string {
    const type = this.resource(stack, logicalId)?.Type;
    const form = typeof type === 'string' ? ARN_FORM[type] : undefined;
    const name = this.physicalName(stack, logicalId);
    if (attribute === 'QueueName') return name;
    if (form === undefined) return UNRESOLVED;
    const arn = form.replace('{n}', name).replace('{r}', this.scope.region).replace('{a}', this.scope.account);
    if (attribute === 'StreamArn') return `${arn}/stream/2026-12-29T00:00:00.000`;
    return ['Arn', 'TopicArn', 'KeyArn'].includes(attribute) ? arn : UNRESOLVED;
  }
}

/** `stack`'s resources, by logical id (none when the stack is absent). */
function resourcesOf(scope: ResolveScope, stack: string): Record<string, unknown> {
  const template = scope.templates[stack];
  return isRecord(template) && isRecord(template.Resources) ? template.Resources : {};
}

/** `record[key]` when `record` is an object. */
function recordValue(record: unknown, key: string): unknown {
  return isRecord(record) ? record[key] : undefined;
}

/** One inline policy of a role: its logical id, its resolved size and the resources it waits for. */
export interface InlinePolicySize {
  readonly logicalId: string;
  readonly size: number;
  readonly dependsOn: readonly string[];
}

/** Every `AWS::IAM::Policy` of `stack` attached to the role `roleLogicalId`, each measured resolved. */
export function resolvedInlinePolicies(scope: ResolveScope, stack: string, roleLogicalId: string): InlinePolicySize[] {
  const resolver = new Resolver(scope);
  return Object.entries(resourcesOf(scope, stack)).flatMap(([logicalId, resource]) => {
    if (!isRecord(resource) || resource.Type !== 'AWS::IAM::Policy') return [];
    const roles = recordValue(resource.Properties, 'Roles');
    const attached = Array.isArray(roles) && roles.some((role) => isRecord(role) && role.Ref === roleLogicalId);
    if (!attached) return [];
    const document = resolver.resolve(stack, recordValue(resource.Properties, 'PolicyDocument'));
    const dependsOn = [resource.DependsOn ?? []].flat().filter((id): id is string => typeof id === 'string');
    return [{ logicalId, size: JSON.stringify(document).replace(/\s/g, '').length, dependsOn }];
  });
}
