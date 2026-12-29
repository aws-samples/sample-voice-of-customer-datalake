/**
 * The app user pool and web client (core-auth.ts):
 * - opt-in passkeys (WA SEC02): a passkey is a first factor next to the password, on the Essentials
 *   plan, with the SPA's own site as the relying party; the client carries the USER_AUTH flow passkey
 *   sign-in uses. MFA stays off: a passkey is offered, never required.
 * - OAuth redirect URLs (IAM-8): production redirects only to its own site; the Vite dev server on
 *   localhost is added for `-c environment=dev` alone.
 */
import { beforeAll, describe, expect, it } from 'vitest';
import { Match, type Template } from 'aws-cdk-lib/assertions';
import { z } from 'zod';
import { synthCoreTemplate } from '../test-support/core-stack-fixture';
import { itemAt } from '../test-support/guards';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';

const APP_POOL = { UserPoolName: Match.objectLike({ 'Fn::Join': ['', Match.arrayWith(['voc-user-pool-'])] }) };
const APP_CLIENT = { ClientName: Match.objectLike({ 'Fn::Join': ['', Match.arrayWith(['voc-web-client-'])] }) };

/** The one resource matching `properties` (the board pool and client are other resources). */
function onlyProperties(template: Template, type: string, properties: Record<string, unknown>): Record<string, unknown> {
  const found = Object.values(template.findResources(type, { Properties: properties }));
  expect(found).toHaveLength(1);
  return itemAt(found, 0).Properties;
}

describe('app user pool passkeys', () => {
  let template: Template;
  beforeAll(() => { template = synthCoreTemplate(); }, SYNTH_TIMEOUT_MS);

  it('allows a passkey as a first factor next to the password, on the Essentials plan, verifying the user', () => {
    expect(onlyProperties(template, 'AWS::Cognito::UserPool', APP_POOL)).toMatchObject({
      UserPoolTier: 'ESSENTIALS',
      Policies: { SignInPolicy: { AllowedFirstAuthFactors: ['PASSWORD', 'WEB_AUTHN'] } },
      WebAuthnUserVerification: 'required',
    });
  });

  it('names the site the SPA is served from as the relying party', () => {
    const siteDomain = template.findOutputs('DistributionDomainName').DistributionDomainName?.Value;
    expect(siteDomain).toBeDefined();
    expect(onlyProperties(template, 'AWS::Cognito::UserPool', APP_POOL).WebAuthnRelyingPartyID).toStrictEqual(siteDomain);
  });

  it('gives the web client SRP and the USER_AUTH flow, never plain-password sign-in (8.00.00)', () => {
    // The SPA signs in with SRP or USER_AUTH (frontend/src/services/auth.ts); the scripts use SRP too
    // (frontend/scripts/cognito-id-token.mjs). No client of the app pool may offer a plain-password flow.
    expect(onlyProperties(template, 'AWS::Cognito::UserPoolClient', APP_CLIENT).ExplicitAuthFlows).toStrictEqual(
      ['ALLOW_USER_SRP_AUTH', 'ALLOW_USER_AUTH', 'ALLOW_REFRESH_TOKEN_AUTH'],
    );
    for (const client of Object.values(template.findResources('AWS::Cognito::UserPoolClient'))) {
      expect(client.Properties.ExplicitAuthFlows ?? []).not.toContain('ALLOW_USER_PASSWORD_AUTH');
      expect(client.Properties.ExplicitAuthFlows ?? []).not.toContain('ALLOW_ADMIN_USER_PASSWORD_AUTH');
    }
  });

  it('names no localhost OAuth URL in a production deployment', () => {
    const { CallbackURLs, LogoutURLs } = onlyProperties(template, 'AWS::Cognito::UserPoolClient', APP_CLIENT);
    expect(JSON.stringify([CallbackURLs, LogoutURLs])).not.toContain('localhost');
  });

  it('lets a person write their own name and address through either client, the address only once verified (8.00.00, G64)', () => {
    // Cognito refuses write attributes that leave out the required `email` (a live deploy failed on it), so the address
    // stays writable; both pools keep the original active until the new one is verified.
    const clients = Object.values(template.findResources('AWS::Cognito::UserPoolClient'));
    expect(clients).toHaveLength(2);
    for (const client of clients) expect(client.Properties.WriteAttributes).toStrictEqual(['email', 'name']);
    const pools = Object.values(template.findResources('AWS::Cognito::UserPool'));
    for (const pool of pools) {
      expect(pool.Properties.UserAttributeUpdateSettings).toStrictEqual({ AttributesRequireVerificationBeforeUpdate: ['email'] });
    }
  });

  it('keeps every required attribute of a pool writable on its clients, as Cognito demands of a client update', () => {
    // The root cause of the 8.00.00 deploy rollback: Cognito refuses a client whose write attributes leave out one of
    // its pool's required attributes ("Invalid write attributes specified while updating a client"). Any future
    // required attribute must be writable too. (CDK names the pool's standard attributes in Schema.)
    const pools = template.findResources('AWS::Cognito::UserPool');
    const clients = Object.values(template.findResources('AWS::Cognito::UserPoolClient'));
    const required = (poolId: string): string[] => z.array(z.object({ Name: z.string(), Required: z.boolean().optional() }))
      .parse(pools[poolId]?.Properties.Schema ?? []).filter((attribute) => attribute.Required === true).map((attribute) => attribute.Name);
    for (const client of clients) {
      const poolId = z.object({ Ref: z.string() }).parse(client.Properties.UserPoolId).Ref;
      expect(required(poolId).length).toBeGreaterThan(0);
      expect(client.Properties.WriteAttributes).toStrictEqual(expect.arrayContaining(required(poolId)));
    }
  });
});

describe('app client OAuth URLs in a dev deployment', () => {
  it('adds the Vite dev server', () => {
    const { CallbackURLs, LogoutURLs } = onlyProperties(synthCoreTemplate({ environment: 'dev' }), 'AWS::Cognito::UserPoolClient', APP_CLIENT);
    expect(JSON.stringify([CallbackURLs, LogoutURLs])).toContain('http://localhost:5173/callback');
  }, SYNTH_TIMEOUT_MS);
});
