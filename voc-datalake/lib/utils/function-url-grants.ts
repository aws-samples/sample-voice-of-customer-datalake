/**
 * A role's call of a function through its IAM-authenticated function URL (no resource policy on the function): the
 * URL call, held to `AWS_IAM` auth, and the invoke behind it, only through a function URL. The engineering broker's
 * callers (engineering-start.ts, engineering-reactions.ts) each make it on the broker alone.
 */
import * as iam from 'aws-cdk-lib/aws-iam';
import type * as lambda from 'aws-cdk-lib/aws-lambda';

/** The two statements' sids: the URL call's and the invoke behind it. */
interface FunctionUrlSids {
  readonly url: string;
  readonly throughUrl: string;
}

/** Grant `role` the call of `fn`'s function URL (the module comment). */
export function grantFunctionUrlCall(role: iam.IRole, fn: lambda.IFunction, sids: FunctionUrlSids): void {
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: sids.url, actions: ['lambda:InvokeFunctionUrl'], resources: [fn.functionArn],
    conditions: { StringEquals: { 'lambda:FunctionUrlAuthType': 'AWS_IAM' } },
  }));
  role.addToPrincipalPolicy(new iam.PolicyStatement({
    sid: sids.throughUrl, actions: ['lambda:InvokeFunction'], resources: [fn.functionArn],
    conditions: { Bool: { 'lambda:InvokedViaFunctionUrl': 'true' } },
  }));
}
