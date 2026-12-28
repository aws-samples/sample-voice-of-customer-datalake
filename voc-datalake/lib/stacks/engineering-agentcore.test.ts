import { Match, type Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { count, functionEnv, policyText, runtimeStack, supervisorEnv } from '../test-support/engineering-runtime-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { DEFAULT_RATES, IDLE_TIMEOUT_SECONDS, MAX_LIFETIME_SECONDS, imageRepositoryBaseName } from './engineering-agentcore';

const DIGEST = `sha256:${'a'.repeat(64)}`;
const byName = (a: string, b: string): number => a.localeCompare(b, 'en');
const NETWORK = { vpcId: 'vpc-0abc1234def567890', subnetIds: ['subnet-0abc1234def567890', 'subnet-0123456789abcdef0'] };
/** Two languages with an image, in a network: their runtimes (one each: no build runtime yet). */
const WITH_RUNTIMES = {
  engineeringAgents: 'true', engineeringImages: { python: DIGEST, rust: 'v7' }, engineeringAgentNetwork: NETWORK,
};

const RuntimeSchema = z.object({
  Properties: z.looseObject({
    AgentRuntimeName: z.string(),
    AgentRuntimeArtifact: z.object({ ContainerConfiguration: z.object({ ContainerUri: z.unknown() }) }),
    ResourceConfigurations: z.array(z.object({ MinimumMemoryInMiB: z.number() })).optional(),
  }),
});

/** The template's AgentCore runtimes, by name. */
function runtimes(template: Template): Map<string, z.infer<typeof RuntimeSchema>['Properties']> {
  return new Map(Object.values(template.findResources('AWS::BedrockAgentCore::Runtime'))
    .map((resource) => RuntimeSchema.parse(resource).Properties)
    .map((properties) => [properties.AgentRuntimeName, properties]));
}

/** The actions of the statement `sid` in the policies of the role whose logical id contains `roleId`. */
function actionsOf(template: Template, roleId: string, sid: string): unknown {
  const policies = template.findResources('AWS::IAM::Policy', {
    Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp(roleId) }]) },
  });
  return Object.values(policies)
    .flatMap((policy) => z.array(z.looseObject({ Sid: z.string().optional(), Action: z.unknown() }))
      .parse(policy.Properties?.PolicyDocument?.Statement))
    .find((statement) => statement.Sid === sid)?.Action;
}

describe('the agents\' sessions on AgentCore Runtime (-c engineeringAgents=true)', () => {
  let bare: Template;
  let wired: Template;
  beforeAll(() => {
    bare = runtimeStack({ engineeringAgents: 'true' }).template;
    wired = runtimeStack(WITH_RUNTIMES).template;
  }, SYNTH_TIMEOUT_MS);

  it('makes one image repository per language, scanned, immutable, expiring only untagged images; and no runtime yet', () => {
    expect(count(bare, 'AWS::ECR::Repository', {
      ImageScanningConfiguration: { ScanOnPush: true }, ImageTagMutability: 'IMMUTABLE',
    })).toBe(4);
    expect(count(bare, 'AWS::ECR::Repository', { RepositoryName: 'voc-eng-rust-kms' })).toBe(1);
    // Only untagged images expire: a runtime's pinned tag (or a tagged image's digest) is never deleted under it.
    const rules = JSON.stringify(bare.findResources('AWS::ECR::Repository'));
    expect([rules.includes('\\"tagStatus\\":\\"untagged\\"'), rules.includes('\\"tagStatus\\":\\"any\\"')]).toStrictEqual([true, false]);
    expect([count(bare, 'AWS::BedrockAgentCore::Runtime'), count(bare, 'AWS::EC2::SecurityGroup')]).toStrictEqual([0, 0]);
  });

  it('encrypts every image repository with the deployment key, under a new name (8.00.00 security L5)', () => {
    // The fixture's key (lib/test-support/engineering-runtime-fixture.ts), the one VocCoreStack passes in a deploy.
    const [keyId] = Object.keys(bare.findResources('AWS::KMS::Key'));
    expect(count(bare, 'AWS::ECR::Repository', {
      EncryptionConfiguration: { EncryptionType: 'KMS', KmsKey: { 'Fn::GetAtt': [keyId, 'Arn'] } },
    })).toBe(4);
    // A repository's encryption is fixed when it is made: the change replaces it, which CloudFormation does for a
    // named resource only under a new name.
    expect(['java', 'node', 'python', 'rust'].map(imageRepositoryBaseName))
      .toStrictEqual(['voc-eng-java-kms', 'voc-eng-node-kms', 'voc-eng-python-kms', 'voc-eng-rust-kms']);
  });

  it('gives the sessions\' role no key permission: ECR decrypts a pull through its own grant on the key', () => {
    const sessionPolicies = JSON.stringify(wired.findResources('AWS::IAM::Policy', {
      Properties: { Roles: Match.arrayWith([{ Ref: Match.stringLikeRegexp('SessionRole') }]) },
    }));
    expect([sessionPolicies.includes('ecr:BatchGetImage'), sessionPolicies.includes('kms:')]).toStrictEqual([true, false]);
  });

  it('runs every agent, the roles that build and test too, at the default size unless 8192 is asked for', () => {
    // A build runtime is opt-in (CloudFormation rolls ResourceConfigurations out region by region): by default no
    // runtime carries the property, which an early validation without it refuses.
    const made = runtimes(wired);
    expect([...made.keys()].sort(byName)).toStrictEqual(['voc_eng_python', 'voc_eng_rust']);
    expect([...made.values()].map((runtime) => runtime.ResourceConfigurations)).toStrictEqual([undefined, undefined]);
    expect(JSON.parse(String(supervisorEnv(wired).ENGINEERING_BUILD_ROLES))).toStrictEqual(['gate-runner']);
  });

  it('with -c engineeringBuildMemoryMiB=8192 adds a build runtime per language that bursts to 32 GB', () => {
    const built = runtimes(runtimeStack({ ...WITH_RUNTIMES, engineeringBuildMemoryMiB: '8192' }).template);
    expect([...built.keys()].sort(byName)).toStrictEqual(
      ['voc_eng_python', 'voc_eng_python_build', 'voc_eng_rust', 'voc_eng_rust_build']);
    expect([built.get('voc_eng_python')?.ResourceConfigurations, built.get('voc_eng_rust_build')?.ResourceConfigurations])
      .toStrictEqual([undefined, [{ MinimumMemoryInMiB: 8192 }]]);
  }, SYNTH_TIMEOUT_MS);

  it('runs platform version V2 over HTTP, ends an idle session after an hour and every session at 8 hours', () => {
    expect(count(wired, 'AWS::BedrockAgentCore::Runtime', {
      PlatformVersion: 'V2', ProtocolConfiguration: 'HTTP',
      LifecycleConfiguration: { IdleRuntimeSessionTimeout: 3600, MaxLifetime: 28800 },
    })).toBe(2);
    expect([IDLE_TIMEOUT_SECONDS, MAX_LIFETIME_SECONDS]).toStrictEqual([3600, 8 * 3600]);
  });

  it('names each language repository\'s URI in a stack output, which `npm run images:build -- … --push` reads', () => {
    const outputs = bare.findOutputs('*');
    expect(Object.keys(outputs).filter((key) => key.startsWith('EngineeringImage')).sort(byName)).toStrictEqual([
      'EngineeringImageRepositoryJava',
      'EngineeringImageRepositoryNode', 'EngineeringImageRepositoryPython', 'EngineeringImageRepositoryRust']);
    expect(JSON.stringify(outputs.EngineeringImageRepositoryPython?.Value)).toMatch(/PythonImages/);
    expect(JSON.stringify(outputs.EngineeringImageRepositoryPython?.Value)).toContain('.dkr.ecr.');
  });

  it('runs the image named for its language, by digest or by tag, from its own repository', () => {
    const uri = (name: string) => JSON.stringify(runtimes(wired).get(name)?.AgentRuntimeArtifact);
    expect(uri('voc_eng_python')).toMatch(new RegExp(`PythonImages.*@${DIGEST}`));
    expect(uri('voc_eng_rust')).toMatch(/RustImages.*:v7/);
  });

  it('runs every session in the deployment\'s subnets, behind a group that lets nothing in and only 443 out', () => {
    expect(count(wired, 'AWS::BedrockAgentCore::Runtime', {
      NetworkConfiguration: { NetworkMode: 'VPC', NetworkModeConfig: {
        SecurityGroups: [{ 'Fn::GetAtt': [Match.stringLikeRegexp('SessionsSecurityGroup'), 'GroupId'] }],
        Subnets: NETWORK.subnetIds,
      } },
    })).toBe(2);
    const [group] = Object.values(wired.findResources('AWS::EC2::SecurityGroup'));
    expect(group?.Properties?.SecurityGroupIngress).toBeUndefined();
    expect(group?.Properties?.SecurityGroupEgress).toStrictEqual([
      { IpProtocol: 'tcp', FromPort: 443, ToPort: 443, CidrIp: '0.0.0.0/0', Description: 'HTTPS only' },
      { IpProtocol: 'tcp', FromPort: 443, ToPort: 443, CidrIpv6: '::/0', Description: 'HTTPS only' }]);
  });

  it('gives the sessions one execution role: pull their images and write their logs, nothing else', () => {
    const role = policyText(wired, 'AgentCoreSessionRole');
    const actions = new Set(role.match(/"(\w+(-\w+)*):[A-Za-z]+"/g)?.filter((name) => !/Source/.test(name)));
    expect([...actions].sort(byName)).toStrictEqual(['"ecr:BatchGetImage"', '"ecr:GetAuthorizationToken"',
      '"ecr:GetDownloadUrlForLayer"', '"logs:CreateLogGroup"', '"logs:CreateLogStream"', '"logs:PutLogEvents"']);
    expect(role).not.toMatch(/s3:|dynamodb:|bedrock:|sts:|events:|lambda:|kms:/);
    wired.hasResourceProperties('AWS::IAM::Role', { AssumeRolePolicyDocument: Match.objectLike({ Statement: [
      Match.objectLike({ Principal: { Service: 'bedrock-agentcore.amazonaws.com' },
        Condition: Match.objectLike({ StringEquals: { 'aws:SourceAccount': '111111111111' } }) })] }) });
  });

  it('lets the supervisor invoke, command and stop sessions on these runtimes only, and the delivery no command', () => {
    expect(actionsOf(wired, 'EngineeringSupervisorRole', 'AgentSessions')).toStrictEqual([
      'bedrock-agentcore:InvokeAgentRuntime', 'bedrock-agentcore:InvokeAgentRuntimeCommand',
      'bedrock-agentcore:StopRuntimeSession']);
    expect(actionsOf(wired, 'EngineeringDeliveryRole', 'AgentSessions')).toStrictEqual([
      'bedrock-agentcore:InvokeAgentRuntime', 'bedrock-agentcore:StopRuntimeSession']);
    expect(policyText(wired, 'EngineeringSupervisorRole')).toMatch(/PythonStandardRuntime\w*","AgentRuntimeArn"\]\},"\/runtime-endpoint\/DEFAULT"/);
    expect(policyText(wired, 'EngineeringStartRole')).not.toMatch(/bedrock-agentcore/);
  });

  it('lets no role but the supervisor\'s and the delivery\'s invoke a session (7.51.00: steering adds none)', () => {
    const holders = new Set<string>();
    for (const type of ['AWS::IAM::Policy', 'AWS::IAM::ManagedPolicy']) {
      for (const policy of Object.values(wired.findResources(type))) {
        const text = JSON.stringify(policy);
        if (!text.includes('bedrock-agentcore:InvokeAgentRuntime')) continue;
        for (const role of text.match(/"Ref":"(\w+?Role)[0-9A-F]{8}"/g) ?? []) holders.add(role.replace(/[0-9A-F]{8}"$/, '"'));
      }
    }
    expect([...holders].map((role) => role.replace(/^"Ref":"EngineeringRuntime/, '')).sort(byName))
      .toStrictEqual(['EngineeringDeliveryRole"', 'EngineeringSupervisorRole"']);
  });

  it('hands the runtime its runtimes, sizes, rates and session ceiling; the board the languages it may launch', () => {
    const env = supervisorEnv(wired);
    // One standard runtime per language, no build one (the default).
    expect(JSON.stringify(env.ENGINEERING_AGENT_RUNTIMES)).toMatch(/^(?!.*build).*python.*standard.*rust.*standard/);
    expect([env.ENGINEERING_BUILD_MEMORY_MIB, env.ENGINEERING_MAX_SESSIONS]).toStrictEqual(['0', '5000']);
    expect(JSON.parse(String(env.ENGINEERING_SESSION_RATES))).toStrictEqual(DEFAULT_RATES);
    expect(functionEnv(wired, 'voc-engineering-delivery').ENGINEERING_AGENT_RUNTIMES).toStrictEqual(env.ENGINEERING_AGENT_RUNTIMES);
  });
});

describe('the sessions\' deployment settings', () => {
  it('takes its own sizes, rates and ceiling: 0 named, the roles named, lower rates', () => {
    const template = runtimeStack({
      ...WITH_RUNTIMES, engineeringBuildMemoryMiB: '0', engineeringMaxSessions: '200',
      engineeringSessionRates: JSON.stringify({ ...DEFAULT_RATES, vcpuHour: '0.05' }),
    }).template;
    expect([...runtimes(template).keys()].sort(byName)).toStrictEqual(['voc_eng_python', 'voc_eng_rust']);
    expect(supervisorEnv(template).ENGINEERING_MAX_SESSIONS).toBe('200');
    expect(JSON.parse(String(supervisorEnv(template).ENGINEERING_SESSION_RATES)).vcpuHour).toBe('0.05');
    const roles = runtimeStack({ ...WITH_RUNTIMES, engineeringBuildRoles: '["fixer","gate-runner"]' }).template;
    expect(supervisorEnv(roles).ENGINEERING_BUILD_ROLES).toBe('["fixer","gate-runner"]');
    // Two synths in one test: the synth allowance, not the 5 s default (it timed out under a loaded machine).
  }, SYNTH_TIMEOUT_MS);

  it.each([
    ['an image without a network', { engineeringImages: { python: 'v1' } }, /engineeringAgentNetwork/],
    ['an unknown language', { engineeringImages: { go: 'v1' } }, /engineeringImages/],
    ['an image that is not a tag or digest', { engineeringImages: { python: 'v1 latest' } }, /engineeringImages/],
    ['images that are not JSON', { engineeringImages: '{python:' }, /engineeringImages/],
    ['a network without a subnet', { engineeringAgentNetwork: { vpcId: NETWORK.vpcId, subnetIds: [] } }, /engineeringAgentNetwork/],
    ['a network that is not a VPC', { engineeringAgentNetwork: { vpcId: 'my-vpc', subnetIds: NETWORK.subnetIds } }, /engineeringAgentNetwork/],
    ['the 4096 configuration (below the floor)', { engineeringBuildMemoryMiB: '4096' }, /floor/],
    ['an unknown build role', { engineeringBuildRoles: '["admin"]' }, /engineeringBuildRoles/],
    ['a missing rate', { engineeringSessionRates: { vcpuHour: '0.1' } }, /engineeringSessionRates/],
    ['a rate that is not one', { engineeringSessionRates: { ...DEFAULT_RATES, gbHour: '1e-3' } }, /engineeringSessionRates/],
    ['more sessions than the quota', { engineeringMaxSessions: '5001' }, /engineeringMaxSessions/],
    ['no session', { engineeringMaxSessions: '0' }, /engineeringMaxSessions/],
    ['too few sessions for one run the Agents API starts', { engineeringMaxSessions: '100' }, /engineeringMaxSessions/],
  ])('refuses %s at synth', (_case, context, message) => {
    expect(() => runtimeStack({ engineeringAgents: 'true', ...context })).toThrow(message);
  });

  it.each([
    ['engineeringImageArns', { python: 'arn:aws:lambda:us-east-1:111111111111:microvm-image/python:3' }, /use engineeringImages .* and engineeringAgentNetwork/],
    ['engineeringMicrovmUsdPerSecond', '0.0000166', /use engineeringSessionRates/],
  ])('fails the synth on the removed -c %s, naming its replacement, with the agents on or off', (key, value, message) => {
    expect(() => runtimeStack({ engineeringAgents: 'true', [key]: value })).toThrow(message);
    expect(() => runtimeStack({ [key]: value })).toThrow(/was removed in 6\.26\.00/);
  });
});
