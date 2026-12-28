/**
 * A VocApiStack domain Lambda in its usual shape (api-context.ts: created on the stack, logical ids unchanged): Python
 * 3.15 on ARM64, `api/<handler file>` with shared/ on the API layer, 30 s, its own `<id>Logs` log group, and the
 * environment every API Lambda ends with (the CORS origin, the Powertools service name, the log level). The Radar API
 * (api-radar-lambda.ts) and the Data Explorer API (api-data-explorer-lambda.ts) are built here.
 */
import * as cdk from 'aws-cdk-lib';
import type * as iam from 'aws-cdk-lib/aws-iam';
import * as lambda from 'aws-cdk-lib/aws-lambda';

import type { ApiStackContext } from './api-context';

/** What differs per function. */
interface ApiPythonFunctionProps {
  /** The construct id (`<id>Logs` is its log group's). */
  readonly id: string;
  /** The function's base name (made unique per deployment) and its Powertools service name. */
  readonly baseName: string;
  /** `api/<file>`; its `lambda_handler` is the handler. */
  readonly handlerFile: string;
  readonly role: iam.IRole;
  /** MB (lib/sizing/policy.ts). */
  readonly memorySize: number;
  /** The function's own variables, before the ones every API Lambda ends with. */
  readonly environment: Readonly<Record<string, string>>;
}

/** The function (the module comment). */
export function createApiPythonFunction(ctx: ApiStackContext, props: ApiPythonFunctionProps): lambda.Function {
  if (!props.handlerFile.endsWith('.py')) throw new Error(`createApiPythonFunction: ${props.handlerFile} is no .py file`);
  return new lambda.Function(ctx.stack, props.id, {
    functionName: ctx.uniqueName(props.baseName),
    runtime: lambda.Runtime.PYTHON_3_15,
    architecture: lambda.Architecture.ARM_64,
    handler: `${props.handlerFile.slice(0, -'.py'.length)}.lambda_handler`,
    code: ctx.apiCode(props.handlerFile),
    role: props.role,
    timeout: cdk.Duration.seconds(30),
    memorySize: props.memorySize,
    environment: {
      ...props.environment,
      ALLOWED_ORIGIN: ctx.allowedOrigin,
      POWERTOOLS_SERVICE_NAME: props.baseName,
      LOG_LEVEL: 'INFO',
    },
    layers: [ctx.apiLayer],
    logGroup: ctx.logGroup(`${props.id}Logs`, ctx.uniqueName(props.baseName)),
  });
}
