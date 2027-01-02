/**
 * Test support: the named functions a synthesized template's custom resources invoke at deploy time, by physical-name
 * stem (`voc-x`, as lib/sizing/policy.ts keys them). A custom resource reaches its handler either directly (its
 * `ServiceToken` is the function's ARN) or through a CDK Provider, whose framework function names the handler in
 * `USER_ON_EVENT_FUNCTION_ARN`. The Provider framework functions themselves carry no name and are left out.
 */
import { z } from 'zod';

import { byCodeUnit } from '../utils/compare';
import { TemplateResourcesSchema } from './template-resources';

const GetAttArnSchema = z.object({ 'Fn::GetAtt': z.tuple([z.string(), z.literal('Arn')]) });
const FrameworkEnvironmentSchema = z.object({
  Environment: z.object({ Variables: z.object({ USER_ON_EVENT_FUNCTION_ARN: z.unknown() }).loose() }),
}).loose();
/** `voc-x-${AccountId}-${Region}` is synthesized as Fn::Join ['', ['voc-x-', Ref, '-', Ref]]. */
const JoinedNameSchema = z.object({ 'Fn::Join': z.tuple([z.literal(''), z.array(z.unknown()).min(1)]) });

type TemplateResource = z.infer<typeof TemplateResourcesSchema>[string];

/** A function's physical-name stem: the literal name, or the literal head of its joined name; else undefined. */
export function nameStem(functionName: unknown): string | undefined {
  if (typeof functionName === 'string') return functionName;
  const joined = JoinedNameSchema.safeParse(functionName);
  if (!joined.success) return undefined;
  const head = joined.data['Fn::Join'][1][0];
  return typeof head === 'string' ? head.replace(/-$/, '') : undefined;
}

/** The logical id an `{Fn::GetAtt: [id, 'Arn']}` names, else undefined. */
function arnTarget(value: unknown): string | undefined {
  const parsed = GetAttArnSchema.safeParse(value);
  return parsed.success ? parsed.data['Fn::GetAtt'][0] : undefined;
}

/** The logical id of the function a resource hands deploy-time events to: a custom resource's or a Provider's. */
function handlerTarget(resource: TemplateResource): string | undefined {
  if (resource.Type === 'AWS::CloudFormation::CustomResource' || resource.Type.startsWith('Custom::')) {
    return arnTarget(resource.Properties.ServiceToken);
  }
  if (resource.Type !== 'AWS::Lambda::Function') return undefined;
  const framework = FrameworkEnvironmentSchema.safeParse(resource.Properties);
  return framework.success ? arnTarget(framework.data.Environment.Variables.USER_ON_EVENT_FUNCTION_ARN) : undefined;
}

/** Every named function a custom resource of `template` invokes, by stem, sorted. */
export function customResourceHandlerStems(template: unknown): string[] {
  const resources = TemplateResourcesSchema.parse(z.object({ Resources: z.unknown() }).parse(template).Resources);
  const targets = new Set(Object.values(resources).flatMap((resource) => handlerTarget(resource) ?? []));
  return [...targets].flatMap((id) => {
    const handler = resources[id];
    return handler?.Type === 'AWS::Lambda::Function' ? nameStem(handler.Properties.FunctionName) ?? [] : [];
  }).sort(byCodeUnit);
}
