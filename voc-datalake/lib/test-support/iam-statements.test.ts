/** `trustedPrincipals` / `trustsPrincipal`: the names a trust policy names, compared exactly. */
import { describe, expect, it } from 'vitest';

import { trustedPrincipals, trustsPrincipal } from './iam-statements';

describe('trustedPrincipals', () => {
  it('lists Service, Federated and AWS names, single or listed', () => {
    expect(trustedPrincipals({ Statement: [
      { Principal: { Service: 'lambda.amazonaws.com' } },
      { Principal: { Federated: 'cognito-identity.amazonaws.com', AWS: ['arn:aws:iam::111122223333:root', 'x'] } },
    ] })).toStrictEqual(['lambda.amazonaws.com', 'cognito-identity.amazonaws.com', 'arn:aws:iam::111122223333:root', 'x']);
  });

  it('keeps a built name as its JSON, so it equals no plain name, and reads a bare principal string', () => {
    const built = { 'Fn::Join': ['', ['cognito-idp.', { Ref: 'AWS::URLSuffix' }]] };
    expect(trustedPrincipals({ Statement: [{ Principal: { Service: built } }, { Principal: '*' }] }))
      .toStrictEqual([JSON.stringify(built), '*']);
  });

  it('refuses a document without statements', () => {
    expect(() => trustedPrincipals({})).toThrow(/Statement/);
  });
});

describe('trustsPrincipal', () => {
  const trust = { Statement: [{ Principal: { Service: ['lambda.amazonaws.com', 'cognito-idp.amazonaws.com'] } }] };

  it('finds a name the policy names', () => {
    expect(trustsPrincipal(trust, 'cognito-idp.amazonaws.com')).toBe(true);
  });

  it('never matches a longer name that only contains the one asked for', () => {
    const lookAlike = { Statement: [{ Principal: { Service: 'evil-cognito-idp.amazonaws.com.example' } }] };
    expect(trustsPrincipal(lookAlike, 'cognito-idp.amazonaws.com')).toBe(false);
  });
});
