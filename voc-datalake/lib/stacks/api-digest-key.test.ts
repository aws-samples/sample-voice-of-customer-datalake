/**
 * (8.01.00, G79) The deployment's digest key's readers in VocApiStack (lib/utils/deployment-parameters.ts
 * `DIGEST_KEY_PARAMETER_PATH`, lambda/shared/deployment_digest.py): the projects API (a review link's reviewer
 * counters) and the engagement API (an `anyone` board's counters, a +1's delete record) read the one parameter, and
 * the key through SSM for it alone; no one writes it but the `CdnSigningKeys` custom resource (VocCoreStack).
 */
import { beforeAll, describe, expect, it } from 'vitest';

import { apiTemplate, rolePermissionsOf, serviceEnvironment } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { DIGEST_KEY_PARAMETER_ENV, DIGEST_KEY_PARAMETER_PATH } from '../utils/deployment-parameters';

beforeAll(() => {
  apiTemplate();
}, SYNTH_TIMEOUT_MS);

const READERS = [
  { role: 'ProjectsLambdaRole', service: 'voc-projects-api' },
  { role: 'EngagementLambdaRole', service: 'voc-engagement-api' },
] as const;

describe('the digest key (8.01.00, G79)', () => {
  for (const { role, service } of READERS) {
    it(`${role} reads the digest key's one parameter, and never writes it`, () => {
      const permissions = rolePermissionsOf(apiTemplate(), role);
      const ssm = permissions.filter((s) => s.resource.includes(DIGEST_KEY_PARAMETER_PATH));
      expect(ssm.map((s) => s.actions)).toStrictEqual([['ssm:GetParameter']]);
      // The key's statement names the parameter in its encryption-context condition, not in its resource (the key).
      const key = permissions.filter((s) => JSON.stringify(s.condition ?? null).includes(DIGEST_KEY_PARAMETER_PATH));
      expect(key.map((s) => s.actions)).toStrictEqual([['kms:Decrypt']]);
    });

    it(`${service} is told the parameter's name`, () => {
      expect(serviceEnvironment(apiTemplate(), service)[DIGEST_KEY_PARAMETER_ENV]).toBe(`/${DIGEST_KEY_PARAMETER_PATH}`);
    });
  }
});
