/**
 * The origin each CORS preflight answers (8.00.00 security, L6; api-gateway.ts `browserPreflight`).
 *
 * A preflight answers the origin its route's Lambda answers: every signed-in route (Cognito, the board authorizer,
 * the MCP token) the site's (`https://<frontend>`, the API Lambdas' ALLOWED_ORIGIN) with `Vary: Origin`; only the
 * feedback widget's four public routes `*`, because widget.js runs on customers' own sites (and a prototype's pin
 * widget posts from `Origin: null`). The ballot page and the unsubscribe page are routes of the SPA, so their public
 * routes answer the site's origin too, as their Lambdas do. Under `-c environment=dev` every preflight answers `*`.
 * The webhook receivers and the MCP OAuth facade carry no preflight (api-stack-cors-preflight.test.ts).
 */
import type { Template } from 'aws-cdk-lib/assertions';
import { beforeAll, describe, expect, it } from 'vitest';

import { apiMethods, apiTemplate, apiTemplateDev, serviceEnvironment } from '../test-support/api-stack-template';
import { SYNTH_TIMEOUT_MS } from '../test-support/synth-app';
import { byCodeUnit } from '../utils/compare';
import { PUBLIC_WIDGET_ORIGIN } from './api-gateway';

beforeAll(() => {
  apiTemplate();
  apiTemplateDev();
}, SYNTH_TIMEOUT_MS * 2);

/** The fixture's frontend (api-stack-fixture.ts `frontendDomainName`). */
const SITE_ORIGIN = 'https://app.example.invalid';
const WIDGET_PATHS = ['config', 'events', 'iframe', 'submit'].map((leaf) => `/feedback-forms/{form_id}/${leaf}`);

/** Each preflight's path → the origin and Vary its mock answers. */
function preflightOrigins(template: Template): Map<string, { origin?: string; vary?: string }> {
  return new Map(apiMethods(template).filter((method) => method.httpMethod === 'OPTIONS').map((method) => [
    method.path,
    { origin: method.integrationResponseHeaders['access-control-allow-origin'],
      vary: method.integrationResponseHeaders.vary },
  ]));
}

describe('the CORS preflight origins (8.00.00)', () => {
  it('answers * on the widget\'s four public routes alone, without Vary', () => {
    const wildcard = [...preflightOrigins(apiTemplate())].filter(([, answer]) => answer.origin === '*');
    expect(wildcard.map(([path]) => path).sort(byCodeUnit)).toStrictEqual(WIDGET_PATHS);
    expect(wildcard.map(([, answer]) => answer.vary)).toStrictEqual(WIDGET_PATHS.map(() => undefined));
  });

  it('answers the site\'s origin with Vary: Origin on every other preflight', () => {
    const others = [...preflightOrigins(apiTemplate())].filter(([path]) => !WIDGET_PATHS.includes(path));
    expect(others).not.toHaveLength(0);
    expect(others.filter(([, answer]) => answer.origin !== SITE_ORIGIN || answer.vary !== 'Origin')
      .map(([path]) => path)).toStrictEqual([]);
  });

  it.each([
    '/voting-sessions/{session_id}/config', '/voting-sessions/{session_id}/submit', '/unsubscribe', '/mcp/global',
    '/connect/{proxy+}', '/feedback-forms', '/feedback-forms/{form_id}', '/chat/stream',
  ])('answers the site\'s origin on %s', (path) => {
    expect(preflightOrigins(apiTemplate()).get(path)?.origin).toBe(SITE_ORIGIN);
  });

  it('agrees with the form Lambda\'s two origins', () => {
    const env = serviceEnvironment(apiTemplate(), 'voc-feedback-form-api');
    expect({ site: env.ALLOWED_ORIGIN, widget: env.PUBLIC_ALLOWED_ORIGIN })
      .toStrictEqual({ site: SITE_ORIGIN, widget: PUBLIC_WIDGET_ORIGIN });
  });

  it('answers * everywhere under -c environment=dev, as the Lambdas do', () => {
    const origins = new Set([...preflightOrigins(apiTemplateDev()).values()].map((answer) => answer.origin));
    expect([...origins]).toStrictEqual(['*']);
    expect(serviceEnvironment(apiTemplateDev(), 'voc-metrics-api').ALLOWED_ORIGIN).toBe('*');
  });
});
