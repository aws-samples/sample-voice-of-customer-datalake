/**
 * Types for cdn_signing_keys.js.
 *
 * The handler stays plain CommonJS JavaScript because nothing transpiles it:
 * core-cdn-signing.ts ships this directory to Lambda as an asset (`Code.fromAsset`),
 * which copies files verbatim. This declaration file exists so the CDK project's
 * tests can import it with real types instead of an `any`.
 *
 * Making the handler TypeScript would need a `NodejsFunction` (esbuild), and
 * would retire both this file and the `.gitignore` negation that keeps it
 * tracked. Deliberately not done: that is more build machinery than a small
 * custom resource warrants.
 */

export interface CdnSigningKeyPair {
  publicKeyPem: string;
  privateKeyPem: string;
}

/** The SSM SecureStrings the handler reads, creates (never overwrites) and, on a data-deleting stack delete, removes. */
export interface CdnSigningParametersClient {
  get(name: string): Promise<string | undefined>;
  create(name: string, value: string, keyId: string): Promise<void>;
  remove(name: string): Promise<void>;
}

/** The old Secrets Manager secrets the upgrade step copies from (read only). */
export interface CdnSigningLegacySecretsClient {
  get(secretId: string): Promise<string | undefined>;
}

export interface CdnSigningKeysDeps {
  parameters?: CdnSigningParametersClient;
  secrets?: CdnSigningLegacySecretsClient;
  generateKeyPair?: () => CdnSigningKeyPair;
  /** (8.01.00, G79) The digest key's minting: 32 random bytes, hex. */
  generateDigestKey?: () => string;
}

export interface CdnSigningKeysResponse {
  PhysicalResourceId: string;
  Data?: { PublicKeyPem: string };
}

export interface CdnSigningKeysProperties {
  /** The key pair's parameter, `/[<prefix>-]voc/cdn/signing-key`. */
  ParameterName?: string;
  /** The customer-managed key both parameters are encrypted with. */
  KeyId?: string;
  /** The old key pair secret's name (`voc-cdn-signing-key-<account>-<region>`): copied once. */
  LegacySecretName?: string;
  /** The design-tool tokens' parameter, `/[<prefix>-]voc/design/integrations`. */
  DesignParameterName?: string;
  /** The old design secret's name (`voc/design-integrations-<account>-<region>`): copied once. */
  LegacyDesignSecretName?: string;
  /** (8.01.00, G79) The deployment's digest key's parameter, `/[<prefix>-]voc/digest/key`: minted once. */
  DigestParameterName?: string;
  /** 'true' with `-c protectData=false`: the stack's delete removes every parameter. */
  RemoveOnDelete?: string;
}

export interface CdnSigningKeysEvent {
  RequestType?: string;
  ResourceProperties?: CdnSigningKeysProperties;
}

/**
 * CloudFormation entry point. Single-parameter BY DESIGN: the Node 24+ Lambda
 * runtimes treat a 3-arity handler as the removed callback style and refuses to
 * start. Tests should call `onEvent` instead.
 */
export declare function handler(event: CdnSigningKeysEvent): Promise<CdnSigningKeysResponse>;

export declare function onEvent(
  event: CdnSigningKeysEvent,
  deps?: CdnSigningKeysDeps,
): Promise<CdnSigningKeysResponse>;

export declare function generateKeyPair(): CdnSigningKeyPair;

/** A fresh digest key: 32 random bytes as 64 hex characters. */
export declare function generateDigestKey(): string;

/** Returns null when the stored value holds no usable keypair. */
export declare function readKeyMaterial(stored?: string): CdnSigningKeyPair | null;

/** The old design secret's JSON text when it holds at least one token, else null. */
export declare function readTokens(stored?: string): string | null;

export declare const PHYSICAL_RESOURCE_ID: string;
