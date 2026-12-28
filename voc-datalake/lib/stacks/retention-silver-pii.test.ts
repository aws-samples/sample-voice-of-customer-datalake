/**
 * (8.00.00, the owner's decision of 2026-12-27; M3b) voc-retention checks each Silver version kept in a pending window
 * strictly on its own text (lambda/jobs/retention/silver_redaction.py), through the recheck's path: Comprehend
 * `DetectPiiEntities` and, for a `pii_llm` source, the enrichment surface's built-in model, pinned. Before M3b the
 * worker held neither (it copied the recheck's texts) and was told neither the entity pass nor the primary language.
 * Both grants live in a policy of their own, `RetentionSilverPassPolicy`, attached to the retention role alone (the
 * role's quota of ten is held in both builds by retention-layout-backfills.test.ts, each policy's 6,144 characters by
 * processing-stack-retention.test.ts; M3b put them in the listings policy, which the merged streams filled).
 */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { beforeAll, describe, expect, it } from 'vitest';
import type { Template } from 'aws-cdk-lib/assertions';

import { SILVER_PII_CLAUDE_SID, SILVER_PII_MODEL_IDS } from './retention-silver-pii';
import { claudeRoleGrantOf, e2eProfileModels, missingModelGrants } from '../test-support/bedrock-grants';
import { sourceStringConstant } from '../test-support/cross-language-invariants';
import { recordAt } from '../test-support/guards';
import { IamPolicySchema, statementActions } from '../test-support/iam-statements';
import { synthProcessingTemplate } from '../test-support/processing-stack-fixture';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { PII_REDACTION_ENV } from '../utils/pii-redaction';

const STACK = 'TestProcessing';
const ROLE_PREFIX = 'RetentionWorkerRetentionRole';
const SILVER_PASS = 'RetentionWorkerRetentionSilverPassPolicy';

let template: Template;
beforeAll(() => {
  template = synthProcessingTemplate({ withIndexes: true });
}, SYNTH_TIMEOUT_MS);

/** The Silver pass policy's statements, and that it is attached to the retention role alone. */
function passStatements() {
  const [, resource] = Object.entries(template.findResources('AWS::IAM::ManagedPolicy'))
    .find(([id]) => id.startsWith(SILVER_PASS)) ?? [];
  const properties = IamPolicySchema.parse(resource).Properties;
  expect(JSON.stringify(properties.Roles)).toMatch(new RegExp(`^\\[\\{"Ref":"${ROLE_PREFIX}[0-9A-F]{8}"\\}\\]$`));
  return properties.PolicyDocument.Statement;
}

/** The worker's environment. */
const environment = () => Object.values(template.findResources('AWS::Lambda::Function'))
  .map((fn) => recordAt(fn, 'Properties', 'Environment', 'Variables'))
  .find((vars) => vars?.POWERTOOLS_SERVICE_NAME === 'voc-retention');

/** The enrichment surface's built-in model, read from the Python the pass pins it with. */
function pinnedModel(): string {
  const surface = sourceStringConstant('MODEL_SURFACE', 'lambda', 'jobs', 'retention', 'silver_redaction.py');
  const source = readFileSync(join(__dirname, '..', '..', 'lambda', 'shared', 'model_config.py'), 'utf-8');
  const name = new RegExp(`^\\s+"${surface}": (_[A-Z0-9]+),$`, 'm').exec(source)?.[1];
  if (name === undefined) throw new Error(`could not read the ${surface} surface's default from model_config.py`);
  return sourceStringConstant(name, 'lambda', 'shared', 'model_config.py');
}

describe('voc-retention\'s strict pass over a pending window\'s Silver versions', () => {
  it('may call DetectPiiEntities, from its Silver pass policy, and turns the entity pass on', () => {
    const detect = passStatements().filter((s) => statementActions(s).includes('comprehend:DetectPiiEntities'));
    expect(detect.map((s) => [s.Effect, statementActions(s), s.Resource])).toStrictEqual([
      ['Allow', ['comprehend:DetectPiiEntities'], '*']]);
    expect(environment()?.PII_COMPREHEND).toBe(PII_REDACTION_ENV.PII_COMPREHEND);
    expect(environment()?.PRIMARY_LANGUAGE).toBeDefined();
  });

  it('may invoke the pinned enrichment model and its line in every part, never stream, and no other model', () => {
    const grant = claudeRoleGrantOf(STACK, template.toJSON(), ROLE_PREFIX);
    expect(missingModelGrants([grant], SILVER_PII_MODEL_IDS, 'global')).toStrictEqual([]);
    expect([...new Set(grant.statements.flatMap((s) => s.actions))]).toStrictEqual(['bedrock:InvokeModel']);
    expect(grant.statements.flatMap((s) => s.resources).filter((arn) => /claude-(sonnet|opus)|\*/.test(arn)))
      .toStrictEqual([]);
  });

  it('holds its Claude statements in its Silver pass policy, and attaches none of the shared Claude policies', () => {
    const sids = passStatements().map((s) => s.Sid ?? '').filter((sid) => sid.startsWith(SILVER_PII_CLAUDE_SID));
    expect(sids).toStrictEqual([`${SILVER_PII_CLAUDE_SID}Profiles`, `${SILVER_PII_CLAUDE_SID}RegionalModels`,
      `${SILVER_PII_CLAUDE_SID}GlobalModels`]);
    // The stack's shared Claude policies (the processor's) exist; none reaches this role.
    const shared = Object.entries(template.findResources('AWS::IAM::ManagedPolicy')).filter(([id]) => id.startsWith('Claude'));
    expect(shared.length).toBeGreaterThan(0);
    expect(shared.filter(([, resource]) => JSON.stringify(recordAt(resource, 'Properties') ?? {})
      .includes(`"Ref":"${ROLE_PREFIX}`))).toStrictEqual([]);
  });

  it('grants the model the Python pins first, then the e2e profile\'s line (LOCKSTEP)', () => {
    expect(SILVER_PII_MODEL_IDS[0]).toBe(pinnedModel());
    expect([...SILVER_PII_MODEL_IDS]).toStrictEqual(e2eProfileModels());
  });
});
