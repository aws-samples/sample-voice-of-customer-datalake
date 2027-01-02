/**
 * `signCloudFrontUrl` end to end, with the signed SSM request doubled (8.00.00: the key pair is an SSM SecureString,
 * read with one SigV4-signed GetParameter, lib/sigv4.ts).
 *
 * The mutation run found that no spec ever reached the key's store: the fail-closed
 * cases stopped at the env check, and each asserted only `undefined` — which every
 * failure path returns. So the read, its validation, the per-container
 * cache, the expiry arithmetic, the TTL override and every warning an operator
 * greps for were unpinned (51 mutants never executed, 16 survived). These cases
 * pin the signed URL exactly, the GetParameter request, and each warning verbatim, since
 * the warning is the only thing telling an operator why avatars vanished.
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { generateKeyPairSync } from 'node:crypto';

const hooks = vi.hoisted(() => ({
  send: vi.fn<() => Promise<Response>>(),
  commands: new Array<unknown>(),
  failSign: { on: false },
}));

vi.mock('./sigv4.js', () => ({
  signedRequest: (request: unknown) => {
    hooks.commands.push(request);
    return hooks.send();
  },
}));

// A signer that throws something that is not an Error (a value from another realm),
// the one way to reach the `'unknown'` branch of the signing-failure warning.
vi.mock('node:crypto', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:crypto')>();
  const { runInNewContext } = await import('node:vm');
  return {
    ...actual,
    createSign: (algorithm: string) => (hooks.failSign.on
      ? { update: () => ({ sign: () => runInNewContext('throw 0') }) }
      : actual.createSign(algorithm)),
  };
});

const KEY_PAIR_ID = 'K2JCJMDEHXQW5F';
const PARAMETER = '/voc/cdn/signing-key';
const REGION = 'eu-west-1';
const URL_TO_SIGN = 'https://d1.cloudfront.net/avatars/p1/a.png';
/** Date.now() is pinned 0.9 s past this second, so the floor is observable. */
const NOW_SECONDS = 1_700_000_000;
const { privateKey: PEM } = generateKeyPairSync('rsa', {
  modulusLength: 2048,
  publicKeyEncoding: { type: 'spki', format: 'pem' },
  privateKeyEncoding: { type: 'pkcs8', format: 'pem' },
});
const CONFIG_WARNING = 'cloudfront-signing: CDN_SIGNING_PARAMETER/CDN_SIGNING_KEY_PAIR_ID not set; '
  + 'refusing to emit an unsigned URL for a private CDN path';
const NO_KEY_WARNING = 'cloudfront-signing: signing parameter holds no usable privateKeyPem; avatars will be omitted';
/** The one request a read sends: a decrypted GetParameter of exactly the configured name, in the Lambda's region. */
const GET_PARAMETER = {
  method: 'POST', url: `https://ssm.${REGION}.amazonaws.com/`, service: 'ssm', region: REGION,
  body: JSON.stringify({ Name: PARAMETER, WithDecryption: true }),
  headers: { 'content-type': 'application/x-amz-json-1.1', 'x-amz-target': 'AmazonSSM.GetParameter' },
  timeoutMs: 5_000,
};

/** SSM's answer to a GetParameter of a parameter holding `value` (JSON-encoded, as the custom resource stores it). */
function parameterHolding(value: unknown): Response {
  return Response.json({ Parameter: { Value: JSON.stringify(value) } });
}

/** SSM's refusal: an HTTP 400 naming the error type, as the AWS JSON 1.1 protocol answers. */
function refused(type: string): Response {
  return Response.json({ __type: type, message: 'refused' }, { status: 400 });
}

/** The module re-imported after resetModules, so every case starts with an empty PEM cache. */
async function freshModule() {
  return import('./cloudfront-signing.js');
}

let warn: ReturnType<typeof vi.spyOn>;

beforeEach(() => {
  vi.resetModules();
  hooks.send.mockReset();
  hooks.commands.length = 0;
  hooks.failSign.on = false;
  vi.stubEnv('CDN_SIGNING_PARAMETER', PARAMETER);
  vi.stubEnv('AWS_REGION', REGION);
  vi.stubEnv('CDN_SIGNING_KEY_PAIR_ID', KEY_PAIR_ID);
  vi.stubEnv('CDN_SIGNED_URL_TTL_SECONDS', undefined);
  vi.spyOn(Date, 'now').mockReturnValue(NOW_SECONDS * 1000 + 900);
  warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

describe('a usable parameter signs the URL', () => {
  it('reads the configured parameter and signs for an hour from the current second', async () => {
    hooks.send.mockResolvedValue(parameterHolding({ privateKeyPem: PEM, publicKeyPem: 'pub' }));
    const { signCloudFrontUrl, signUrlWithKey } = await freshModule();

    await expect(signCloudFrontUrl(URL_TO_SIGN)).resolves.toBe(
      signUrlWithKey(URL_TO_SIGN, PEM, KEY_PAIR_ID, NOW_SECONDS + 3600),
    );
    expect(hooks.commands).toStrictEqual([GET_PARAMETER]);
    expect(warn).not.toHaveBeenCalled();
  });

  it('reads the parameter once per container', async () => {
    hooks.send.mockResolvedValue(parameterHolding({ privateKeyPem: PEM }));
    const { signCloudFrontUrl, signUrlWithKey } = await freshModule();

    const first = await signCloudFrontUrl(URL_TO_SIGN);
    const second = await signCloudFrontUrl(URL_TO_SIGN);

    expect([first, second]).toStrictEqual([
      signUrlWithKey(URL_TO_SIGN, PEM, KEY_PAIR_ID, NOW_SECONDS + 3600),
      signUrlWithKey(URL_TO_SIGN, PEM, KEY_PAIR_ID, NOW_SECONDS + 3600),
    ]);
    expect(hooks.send).toHaveBeenCalledTimes(1);
  });

  it.each([
    ['600', 600],
    ['1', 1],
    ['0', 3600],
    ['-5', 3600],
    ['abc', 3600],
  ])('CDN_SIGNED_URL_TTL_SECONDS=%s signs for %i s', async (raw, ttl) => {
    vi.stubEnv('CDN_SIGNED_URL_TTL_SECONDS', raw);
    hooks.send.mockResolvedValue(parameterHolding({ privateKeyPem: PEM }));
    const { signCloudFrontUrl, signUrlWithKey } = await freshModule();

    await expect(signCloudFrontUrl(URL_TO_SIGN)).resolves.toBe(
      signUrlWithKey(URL_TO_SIGN, PEM, KEY_PAIR_ID, NOW_SECONDS + ttl),
    );
  });
});

describe('every refusal returns undefined and names its cause once', () => {
  /** A fresh module signs nothing and logs exactly `warning`. */
  async function expectRefusedWith(warning: string): Promise<void> {
    const { signCloudFrontUrl } = await freshModule();
    await expect(signCloudFrontUrl(URL_TO_SIGN)).resolves.toBeUndefined();
    expect(warn.mock.calls).toStrictEqual([[warning]]);
  }

  it.each([
    ['no value', Response.json({ Parameter: { Value: '' } }), 'cloudfront-signing: signing parameter has no value; avatars will be omitted'],
    ['an answer without a Parameter', Response.json({}), 'cloudfront-signing: signing parameter has no value; avatars will be omitted'],
    ['a JSON null', Response.json({ Parameter: { Value: 'null' } }), NO_KEY_WARNING],
    ['a key that is not a string', parameterHolding({ privateKeyPem: 123 }), NO_KEY_WARNING],
    ['a string that is not a private key', parameterHolding({ privateKeyPem: 'random-seed-password' }), NO_KEY_WARNING],
    ['only the public half', parameterHolding({ publicKeyPem: 'pub' }), NO_KEY_WARNING],
  ])('a parameter with %s', async (_label, answer, warning) => {
    hooks.send.mockResolvedValue(answer);
    await expectRefusedWith(warning);
  });

  it.each([
    ['a missing parameter, by its error type', refused('ParameterNotFound'), 'ParameterNotFound'],
    ['a namespaced error type, by its last segment', refused('com.amazonaws.ssm#AccessDeniedException'), 'AccessDeniedException'],
    ['an answer without an error type, by its status', new Response('oops', { status: 503 }), 'HTTP503'],
  ])('a refused read reports %s', async (_label, answer, shown) => {
    hooks.send.mockResolvedValue(answer);
    await expectRefusedWith(`cloudfront-signing: could not read the signing parameter (${shown}); avatars will be omitted`);
  });

  it.each([
    ['an Error, by its name', Object.assign(new Error('timed out'), { name: 'TimeoutError' }), 'TimeoutError'],
    ['anything else, as unknown', 'boom', 'unknown'],
  ])('a failed request reports %s', async (_label, failure, shown) => {
    hooks.send.mockRejectedValue(failure);
    await expectRefusedWith(`cloudfront-signing: could not read the signing parameter (${shown}); avatars will be omitted`);
  });

  it('a malformed key fails the signature, named by the error', async () => {
    // Passes the loader's 'PRIVATE KEY' check but is no PEM block, so createSign throws.
    hooks.send.mockResolvedValue(parameterHolding({ privateKeyPem: 'PRIVATE KEY without PEM armour' }));
    await expectRefusedWith('cloudfront-signing: signing failed (Error); avatar will be omitted');
  });

  it('a signer throwing a non-Error is reported as unknown', async () => {
    hooks.failSign.on = true;
    hooks.send.mockResolvedValue(parameterHolding({ privateKeyPem: PEM }));
    await expectRefusedWith('cloudfront-signing: signing failed (unknown); avatar will be omitted');
  });

  // Never a bare URL: /avatars/* requires a signature, and emitting the unsigned
  // form would be handing out an unauthenticated link.
  it.each([
    ['neither variable', undefined, undefined],
    ['only the key pair id', undefined, KEY_PAIR_ID],
    ['only the parameter', PARAMETER, undefined],
  ])('signing configured with %s', async (_label, parameter, keyPairId) => {
    vi.stubEnv('CDN_SIGNING_PARAMETER', parameter);
    vi.stubEnv('CDN_SIGNING_KEY_PAIR_ID', keyPairId);
    const { signCloudFrontUrl } = await freshModule();

    await expect(signCloudFrontUrl(URL_TO_SIGN)).resolves.toBeUndefined();
    expect({ warnings: warn.mock.calls, reads: hooks.commands }).toStrictEqual({ warnings: [[CONFIG_WARNING]], reads: [] });
  });

  it('an empty URL, silently and without reading the parameter', async () => {
    const { signCloudFrontUrl } = await freshModule();

    await expect(signCloudFrontUrl('')).resolves.toBeUndefined();
    expect({ warnings: warn.mock.calls, reads: hooks.commands }).toStrictEqual({ warnings: [], reads: [] });
  });
});
