/**
 * The voice personas (7.69.00; lib/stacks/voice-relay.ts, lib/utils/voice-personas.ts): on by default in the voice
 * Regions; off (outside them or with -c voicePersonas=false) nothing in any stack and the SPA's headers unchanged, and
 * on, one AgentCore Runtime of
 * direct code in PUBLIC mode whose role is pinned EXACTLY, statement by statement, with its negative pins; the
 * projects role's presign and stop grants on that runtime alone, with no new VocApiStack resource; the CSP and the
 * Permissions-Policy; every synth refusal (Region, model id, minutes, a companion setting without the flag); and the
 * bundle itself: the asset's `relay.js`, built as a deploy builds it, answers `/ping` and a `/ws` handshake.
 */
import { spawn } from 'node:child_process';
import type { ChildProcess } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { join } from 'node:path';

import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import * as kms from 'aws-cdk-lib/aws-kms';
import { beforeAll, describe, expect, it } from 'vitest';
import { z } from 'zod';

import { pkSkTable } from '../test-support/api-stack-fixture';
import { claudeRoleGrantOf, missingModelGrants } from '../test-support/bedrock-grants';
import { synthApiTemplate } from '../test-support/api-stack-template';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { fixtureBucket } from '../test-support/fixture-resources';
import { itemAt } from '../test-support/guards';
import { IamPolicySchema } from '../test-support/iam-statements';
import type { IamStatement } from '../test-support/iam-statements';
import { SYNTH_TIMEOUT_MS, committedFeatureFlags } from '../test-support/synth-app';
import { attachedStatements } from '../test-support/worker-function';
import { ALLOWED_MODEL_IDS } from '../utils/model-allowlist';
import { VOICE_REGIONS, voiceSettings } from '../utils/voice-personas';
import { addVoiceRelay } from './voice-relay';

const ON = { voicePersonas: 'true' };
const OFF = { voicePersonas: 'false' };
const RUNTIME_TYPE = 'AWS::BedrockAgentCore::Runtime';

const RuntimeSchema = z.object({ Properties: z.object({
  AgentRuntimeName: z.string(),
  AgentRuntimeArtifact: z.object({ CodeConfiguration: z.object({ EntryPoint: z.array(z.string()), Runtime: z.string() }) }),
  NetworkConfiguration: z.object({ NetworkMode: z.string() }),
  LifecycleConfiguration: z.object({ IdleRuntimeSessionTimeout: z.number(), MaxLifetime: z.number() }),
  RequestHeaderConfiguration: z.object({ RequestHeaderAllowlist: z.array(z.string()) }),
  EnvironmentVariables: z.record(z.string(), z.unknown()),
  RoleArn: z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) }),
}) });
type Statement = IamStatement;

function voiceRuntimes(template: Template): z.infer<typeof RuntimeSchema>[] {
  return Object.values(template.findResources(RUNTIME_TYPE)).map((resource) => RuntimeSchema.parse(resource))
    .filter((runtime) => runtime.Properties.AgentRuntimeName.includes('persona_voice'));
}

/** The role's statements as written, without the audit-row guard's Denies. */
const roleStatements = (template: Template, roleId: string): Statement[] => attachedStatements(template, roleId);

const text = (value: unknown): string => JSON.stringify(value);

/** The relay as bin/voc-datalake.ts adds it to VocProcessingStack, on a stack of its own with VocCoreStack's kinds of
 *  table, bucket and key; its ARN (or undefined), the stack's template and the assembly's directory (the staged
 *  assets, bundled only when `context` asks for it). */
function synthRelay(context: Record<string, unknown>, region = 'us-east-1'): {
  arn: string | undefined; template: Template; outdir: string;
} {
  const app = new cdk.App({ context: { 'aws:cdk:bundling-stacks': [], ...context } });
  const stack = new cdk.Stack(app, 'Relay', { env: { account: '111111111111', region } });
  const kmsKey = new kms.Key(stack, 'Key');
  const arn = addVoiceRelay(stack, {
    projectsTable: pkSkTable(stack, 'Projects'), aggregatesTable: pkSkTable(stack, 'Aggregates'),
    rawDataBucket: fixtureBucket(stack, 'Raw'), kmsKey,
  });
  return { arn, template: Template.fromStack(stack), outdir: app.outdir };
}

// Loads the relay bundle (CommonJS: main.ts's `relay`, its server) and prints the port the server bound.
const PORT_WRAPPER = "const { relay } = require(process.argv[1]); const say = () => console.log('RELAY_PORT ' + relay.address().port); "
  + "if (relay.listening) say(); else relay.once('listening', say);";

/**
 * The relay bundle started in a node of its own on a port it picks itself (PORT=0), and the port its server bound:
 * the same relay.js, loaded by PORT_WRAPPER, which names it. No port is chosen here and bound later, a gap in which
 * another process could take it (7.217.00; the relay names no port itself, and this needs no change to it).
 */
function startRelayBundle(bundle: string, env: Record<string, string>): Promise<{ relay: ChildProcess; port: number }> {
  const relay = spawn(process.execPath, ['-e', PORT_WRAPPER, bundle], { stdio: ['ignore', 'pipe', 'pipe'], env: { ...env, PORT: '0' } });
  return new Promise((resolve, reject) => {
    let out = '';
    let err = '';
    const timer = setTimeout(() => { relay.kill(); reject(new Error('the relay named no port within 20 s')); }, 20_000);
    relay.stdout.on('data', (chunk: Buffer) => {
      out += String(chunk);
      const named = /RELAY_PORT (\d+)/.exec(out);
      if (named) { clearTimeout(timer); resolve({ relay, port: Number(named[1]) }); }
    });
    relay.stderr.on('data', (chunk: Buffer) => { err += String(chunk); });
    relay.once('exit', (code) => { clearTimeout(timer); reject(new Error(`the relay exited (${String(code)}) before it named its port:\n${err}`)); });
  });
}

/** `/ping`'s answer, retried for at most 20 s (startRelayBundle resolves once the relay listens). */
async function pingWhenUp(port: number, deadline = Date.now() + 20_000): Promise<unknown> {
  try {
    return await (await fetch(`http://127.0.0.1:${port}/ping`)).json();
  } catch (error) {
    if (Date.now() > deadline) throw error;
    await new Promise((resolve) => { setTimeout(resolve, 100); });
    return pingWhenUp(port, deadline);
  }
}

/** A WebSocket on `/ws` with none of AgentCore's headers: what it heard and how it closed. */
function refusedSession(port: number): Promise<{ opened: boolean; messages: unknown[]; code: number }> {
  const socket = new WebSocket(`ws://127.0.0.1:${port}/ws`);
  const seen: { opened: boolean; messages: unknown[] } = { opened: false, messages: [] };
  socket.addEventListener('open', () => { seen.opened = true; });
  socket.addEventListener('message', (event) => { seen.messages.push(JSON.parse(String(event.data))); });
  return new Promise((resolve) => { socket.addEventListener('close', (event) => { resolve({ ...seen, code: event.code }); }); });
}

describe('voice personas: on by default where Nova Sonic runs, off with -c voicePersonas=false', () => {
  it('builds the relay by default in a voice Region, and none by default elsewhere', () => {
    expect(voiceRuntimes(synthRelay({}).template)).toHaveLength(1);
    const elsewhere = synthRelay({}, 'eu-west-1');
    expect([elsewhere.arn, Object.keys(elsewhere.template.findResources(RUNTIME_TYPE))]).toStrictEqual([undefined, []]);
  }, SYNTH_TIMEOUT_MS);

  it('builds no relay, no voice grant and no voice output with -c voicePersonas=false', () => {
    const relay = synthRelay(OFF);
    expect([relay.arn, Object.keys(relay.template.findResources(RUNTIME_TYPE))]).toStrictEqual([undefined, []]);
    const api = synthApiTemplate(OFF);
    expect(text(api.toJSON())).not.toContain('bedrock-agentcore:InvokeAgentRuntimeWithWebSocketStream');
    expect(Object.keys(api.toJSON().Outputs ?? {})).not.toContain('VoiceAvailable');
  }, SYNTH_TIMEOUT_MS);

  it('leaves the SPA without the microphone and without the AgentCore host with -c voicePersonas=false', () => {
    const core = text(synthCoreTemplate(OFF).findResources('AWS::CloudFront::ResponseHeadersPolicy'));
    expect(core).not.toContain('bedrock-agentcore');
    expect(core).not.toContain('microphone=(self)');
  }, SYNTH_TIMEOUT_MS);
});

describe('voice personas on: the relay', () => {
  let template: Template;
  let statements: Statement[];
  beforeAll(() => {
    ({ template } = synthRelay(ON));
    const runtime = itemAt(voiceRuntimes(template), 0);
    statements = roleStatements(template, runtime.Properties.RoleArn['Fn::GetAtt'][0]);
  }, SYNTH_TIMEOUT_MS);

  it('is one runtime of direct Node code in PUBLIC mode with a short lifecycle', () => {
    const runtimes = voiceRuntimes(template);
    expect(runtimes).toHaveLength(1);
    const { Properties: props } = itemAt(runtimes, 0);
    expect([props.AgentRuntimeArtifact.CodeConfiguration, props.NetworkConfiguration, props.LifecycleConfiguration])
      .toStrictEqual([{ EntryPoint: ['relay.js'], Runtime: 'NODE_22' }, { NetworkMode: 'PUBLIC' },
        { IdleRuntimeSessionTimeout: 120, MaxLifetime: 1200 }]);
    expect(props.RequestHeaderConfiguration.RequestHeaderAllowlist)
      .toStrictEqual(['X-Amzn-Bedrock-AgentCore-Runtime-Custom-Voc-Scope']);
  });

  it('runs no container: no ECR repository, image or VPC', () => {
    expect(Object.keys(template.findResources('AWS::ECR::Repository'))).toStrictEqual([]);
    expect(text(voiceRuntimes(template))).not.toMatch(/ContainerConfiguration|NetworkModeConfig/);
  });

  it('names the model, Region, tables and bucket in its environment', () => {
    const env = itemAt(voiceRuntimes(template), 0).Properties.EnvironmentVariables;
    expect(Object.keys(env).sort((a, b) => a.localeCompare(b, 'en'))).toStrictEqual(
      ['AGGREGATES_TABLE', 'PROJECTS_TABLE', 'RAW_DATA_BUCKET', 'VOICE_MODEL_ID', 'VOICE_REGION']);
    expect([env.VOICE_MODEL_ID, env.VOICE_REGION]).toStrictEqual(['amazon.nova-2-5-sonic', 'us-east-1']);
  });

  it('invokes the Claude allowlist for its citations through the shared model policies, which also hold the deployment\'s own models: invoke only (7.627.00)', () => {
    const role = String(itemAt(voiceRuntimes(template), 0).Properties.RoleArn['Fn::GetAtt'][0]);
    const grant = claudeRoleGrantOf('Relay', template.toJSON(), role);
    expect([missingModelGrants([grant], ALLOWED_MODEL_IDS, 'global'),
      grant.statements.flatMap((s) => s.resources).filter((arn) => arn.includes('*')),
      [...new Set(grant.statements.flatMap((s) => s.actions))]]).toStrictEqual([[], [], ['bedrock:InvokeModel']]);
  });

  it('holds exactly its seven statements', () => {
    expect(statements.map((statement) => [statement.Sid ?? '', [statement.Action].flat()])).toStrictEqual([
      ['SpeakWithNovaSonic', ['bedrock:InvokeModel']],
      ['TheSessionRow', ['dynamodb:UpdateItem']],
      ['TheVoiceUsage', ['dynamodb:UpdateItem']],
      ['ReadTheEvidence', ['s3:GetObject']],
      ['WriteTheTranscript', ['s3:PutObject', 's3:PutObjectTagging']],
      ['', ['kms:Decrypt', 'kms:GenerateDataKey']],
      ['RuntimeLogs', ['logs:CreateLogGroup', 'logs:CreateLogStream', 'logs:PutLogEvents']],
    ]);
  });

  it('invokes the one Nova Sonic model in its own Region, nothing else', () => {
    const bedrock = statements.filter((statement) => text(statement.Action).includes('bedrock'));
    expect(bedrock.map((statement) => statement.Resource))
      .toStrictEqual([{ 'Fn::Join': ['', ['arn:', { Ref: 'AWS::Partition' }, ':bedrock:us-east-1::foundation-model/amazon.nova-2-5-sonic']] }]);
    expect(text(statements)).not.toMatch(/InvokeModelWithResponseStream|inference-profile|bedrock-agentcore:/);
  });

  it('updates only a session partition and the voice usage rows, only their listed attributes', () => {
    const [session, usage] = ['TheSessionRow', 'TheVoiceUsage'].map((sid) => statements.find((s) => s.Sid === sid)?.Condition);
    expect(session).toStrictEqual({
      'ForAllValues:StringLike': { 'dynamodb:LeadingKeys': ['VOICE#*'] },
      'ForAllValues:StringEquals': { 'dynamodb:Attributes': ['pk', 'sk', 'status', 'connected_at', 'ended_at',
        'end_reason', 'seconds', 'tokens', 'cost_microusd', 'transcript_parts', 'streams', 'connect_by',
        'evidence_prefix'] },
      StringEqualsIfExists: { 'dynamodb:ReturnValues': ['NONE', 'UPDATED_NEW'] },
      Null: { 'dynamodb:LeadingKeys': 'false' },
    });
    expect(text(usage)).toContain('"dynamodb:LeadingKeys":["VOICEUSE#*"]');
    expect(text(usage)).toContain('"dynamodb:Attributes":["pk","sk","seconds","cost_microusd","live","updated_at"]');
  });

  it('reads only a session\'s evidence and writes only its transcript parts, in the deployment\'s scratch or a workspace\'s', () => {
    const s3 = statements.filter((statement) => text(statement.Action).includes('s3:'));
    const ws = `/ws/ws_${'?'.repeat(26)}/scratch/voice/*`;
    expect(s3.map((statement) => [statement.Resource].flat().map((resource) => text(resource)))).toStrictEqual([
      [expect.stringContaining('"/scratch/voice/*/evidence.json"'), expect.stringContaining(`"${ws}/evidence.json"`)],
      [expect.stringContaining('"/scratch/voice/*/transcript/*"'), expect.stringContaining(`"${ws}/transcript/*"`)],
    ]);
    expect(text(statements)).not.toMatch(/s3:(DeleteObject|ListBucket)|dynamodb:(GetItem|PutItem|Query|Scan|DeleteItem|BatchWriteItem)/);
  });

  it('writes a transcript part only with the voice scratch tag, and no other tag', () => {
    const write = statements.find((statement) => statement.Sid === 'WriteTheTranscript');
    expect(write?.Condition).toStrictEqual({
      StringEquals: { 's3:RequestObjectTag/voc-scratch': 'voice' },
      'ForAllValues:StringEquals': { 's3:RequestObjectTagKeys': ['voc-scratch'] },
    });
    expect(statements.find((statement) => statement.Sid === 'ReadTheEvidence')?.Condition).toBeUndefined();
  });

  it('never reaches the feedback table, SSM, secrets, Lambda, ECR or another project\'s rows', () => {
    const all = text(statements);
    expect(all).not.toMatch(/Feedback|ssm:|secretsmanager:|lambda:|ecr:|PROJECT#/);
    expect(all).not.toContain('"Resource":"*"');
  });
});

describe('voice personas on: the relay bundle', () => {
  it('answers /ping and completes a /ws handshake as the asset\'s relay.js (refusing a session without its headers)', async () => {
    const { outdir } = synthRelay({ ...ON, 'aws:cdk:bundling-stacks': ['**'] });
    const bundle = readdirSync(outdir).map((name) => join(outdir, name, 'relay.js')).find((file) => existsSync(file));
    expect(bundle).toBeDefined();
    const { relay, port } = await startRelayBundle(bundle ?? '', {
      VOICE_MODEL_ID: 'amazon.nova-2-5-sonic', VOICE_REGION: 'us-east-1', PROJECTS_TABLE: 'p', AGGREGATES_TABLE: 'a',
      RAW_DATA_BUCKET: 'b',
    });
    try {
      expect(port).toBeGreaterThan(0);
      expect(await pingWhenUp(port)).toMatchObject({ status: 'Healthy' });
      expect(await refusedSession(port)).toStrictEqual({ opened: true, messages: [{ type: 'ended', reason: 'refused' }], code: 1008 });
    } finally {
      relay.kill();
    }
  }, SYNTH_TIMEOUT_MS);
});

describe('voice personas on: the projects API and the SPA', () => {
  let api: Template;
  beforeAll(() => { api = synthApiTemplate(ON); }, SYNTH_TIMEOUT_MS);

  it('presigns and stops sessions of the relay runtime alone', () => {
    const voice = Object.values(api.findResources('AWS::IAM::Policy')).map((resource) => IamPolicySchema.parse(resource))
      .flatMap((policy) => policy.Properties.PolicyDocument.Statement).filter((statement) => statement.Sid === 'VoiceSessions');
    const arn = 'arn:aws:bedrock-agentcore:us-east-1:111111111111:runtime/voc_persona_voice-Fixture000';
    expect(voice.map((statement) => [statement.Action, statement.Resource])).toStrictEqual([[
      ['bedrock-agentcore:InvokeAgentRuntimeWithWebSocketStream', 'bedrock-agentcore:StopRuntimeSession'],
      [arn, `${arn}/runtime-endpoint/DEFAULT`]]]);
  });

  it('may tag the evidence it writes in either voice scratch place, in its workspace-objects statement', () => {
    // (7.587.00's landing review) A PutObject that sends `x-amz-tagging` needs s3:PutObjectTagging: without it every
    // voice start's tagged evidence write is refused. Only with the voice personas (with them off the role holds none).
    const tagging = (template: Template) => Object.entries(template.findResources('AWS::IAM::Policy'))
      .filter(([id]) => id.startsWith('ProjectsLambdaRoleDefaultPolicy'))
      .flatMap(([, resource]) => IamPolicySchema.parse(resource).Properties.PolicyDocument.Statement)
      .filter((statement) => [statement.Action].flat().includes('s3:PutObjectTagging'));
    const [statement, ...others] = tagging(api);
    expect(others).toStrictEqual([]);
    expect(text(statement?.Resource)).toContain('/scratch/voice/*"');
    expect(text(statement?.Resource)).toContain(`/ws/ws_${'?'.repeat(26)}/scratch/voice/*"`);
    expect(tagging(synthApiTemplate(OFF))).toStrictEqual([]);
  });

  it('hands the projects API and its assist twin the voice settings in one variable', () => {
    const settings = Object.values(api.findResources('AWS::Lambda::Function'))
      .filter((fn) => text(fn).includes('projects_handler.lambda_handler'))
      .map((fn) => text(z.object({ Properties: z.object({ Environment: z.object({
        Variables: z.record(z.string(), z.unknown()) }) }) }).parse(fn).Properties.Environment.Variables.VOICE_PERSONAS));
    expect(settings).toHaveLength(2);
    expect(new Set(settings).size).toBe(1);
    expect(itemAt(settings, 0)).toMatch(/runtime_arn.*voc_persona_voice-Fixture000.*model_id.*amazon\.nova-2-5-sonic.*monthly_minutes.*3000.*session_minutes.*15.*max_concurrent.*8/);
  });

  it('adds no VocApiStack resource (its ceiling, api-engagement-budget.test.ts) and outputs VoiceAvailable', () => {
    expect(Object.keys(api.toJSON().Resources)).toHaveLength(Object.keys(synthApiTemplate().toJSON().Resources).length);
    expect(api.toJSON().Outputs?.VoiceAvailable?.Value).toBe('true');
  });

  it('splits no role into an overflow policy as deployed, the projects role\'s inline policy under 70% of its quota', () => {
    // The deployed shape: cdk.json's feature flags (minimizePolicies merges statements), as api-stack-mcp.test.ts
    // measures it with voice off. An overflow policy is a VocApiStack resource; the projects role's inline policy was
    // the one at the edge (7.558.00's participant links kept their DeleteItem there).
    const deployed = synthApiTemplate({ ...committedFeatureFlags(), ...ON });
    expect(Object.keys(deployed.toJSON().Resources).filter((id) => /OverflowPolicy\d+/.test(id))).toStrictEqual([]);
    const inline = Object.entries(deployed.findResources('AWS::IAM::Policy'))
      .find(([id]) => id.startsWith('ProjectsLambdaRoleDefaultPolicy'))?.[1];
    expect(inline, 'no projects role inline policy').toBeDefined();
    expect(JSON.stringify(IamPolicySchema.parse(inline).Properties.PolicyDocument).length).toBeLessThan(10_240 * 0.7);
  }, SYNTH_TIMEOUT_MS);

  it('allows the microphone on the SPA\'s own origin and connects to the AgentCore host, the widget unchanged', () => {
    const policies = synthCoreTemplate(ON).findResources('AWS::CloudFront::ResponseHeadersPolicy');
    const spa = text(Object.entries(policies).find(([id]) => id.startsWith('SecurityHeadersPolicy'))?.[1]);
    const widget = text(Object.entries(policies).find(([id]) => id.startsWith('WidgetHeadersPolicy'))?.[1]);
    expect(spa).toContain('microphone=(self)');
    expect(spa).toMatch(/connect-src [^;]*wss:\/\/bedrock-agentcore\.us-east-1\.amazonaws\.com;/);
    expect(widget).toContain('microphone=()');
  });
});

describe('the synth refuses what the relay could not honour', () => {
  const settingsIn = (region: string, context: Record<string, unknown> = {}) => () => voiceSettings(
    new cdk.Stack(new cdk.App({ context: { ...ON, ...context } }), 'S', { env: { account: '111111111111', region } }));

  it('takes the four Regions with the model and refuses an EU deployment\'s', () => {
    for (const region of VOICE_REGIONS) expect(settingsIn(region)()?.modelId).toBe('amazon.nova-2-5-sonic');
    expect(settingsIn('eu-central-1')).toThrow(/us-east-1, us-west-2, eu-north-1, ap-northeast-1/);
    expect(settingsIn('eu-west-1')).toThrow(/eu-west-1/);
  });

  it('takes Nova 2 Sonic as a pin and refuses any other id or a profile', () => {
    expect(settingsIn('us-west-2', { voiceModelId: 'amazon.nova-2-sonic-v1:0' })()?.modelId).toBe('amazon.nova-2-sonic-v1:0');
    expect(settingsIn('us-west-2', { voiceModelId: 'us.amazon.nova-2-5-sonic' })).toThrow(/voiceModelId/);
    expect(settingsIn('us-west-2', { voiceModelId: 'amazon.nova-sonic-v1:0' })).toThrow(/voiceModelId/);
  });

  it('keeps the approved defaults and bounds the minutes', () => {
    expect(settingsIn('us-west-2')()).toStrictEqual(
      { modelId: 'amazon.nova-2-5-sonic', monthlyMinutes: 3000, sessionMinutes: 15, maxConcurrent: 8 });
    expect(settingsIn('us-west-2', { voiceSessionMinutes: '16' })).toThrow(/voiceSessionMinutes must be from 1 to 15/);
    expect(settingsIn('us-west-2', { voiceMaxConcurrent: '21' })).toThrow(/voiceMaxConcurrent/);
    expect(settingsIn('us-west-2', { voiceMonthlyMinutes: '0' })).toThrow(/voiceMonthlyMinutes/);
  });

  it('refuses a companion setting with the voice personas off, by the flag or by the Region', () => {
    const off = new cdk.Stack(new cdk.App({ context: { ...OFF, voiceMonthlyMinutes: '60' } }), 'S', { env: { region: 'us-west-2' } });
    expect(() => voiceSettings(off)).toThrow(/voiceMonthlyMinutes need -c voicePersonas=true/);
    const elsewhere = new cdk.Stack(new cdk.App({ context: { voiceMonthlyMinutes: '60' } }), 'S', { env: { region: 'eu-west-1' } });
    expect(() => voiceSettings(elsewhere)).toThrow(/voiceMonthlyMinutes need -c voicePersonas=true/);
  });
});
