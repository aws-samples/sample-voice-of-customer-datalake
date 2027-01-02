/**
 * A policy document's size as IAM counts it (no whitespace), each CloudFormation reference (`Fn::*`, `Ref`) counted as a
 * resolved ARN of 90 characters (a table's is about 70, a user pool's about 80): the one measure the CDK tests hold an
 * inline or managed policy to.
 */
export const resolvedPolicySize = (document: unknown): number => JSON.stringify(document, (_key, value: unknown) =>
  value !== null && typeof value === 'object' && !Array.isArray(value)
    && Object.keys(value).some((key) => key.startsWith('Fn::') || key === 'Ref') ? 'a'.repeat(90) : value)
  .replace(/\s/g, '').length;
