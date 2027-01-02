/**
 * Test support: a synthesized template's `Resources` block, parsed at the boundary (no `as`).
 * Every resource has a `Type`; an absent `Properties` reads as `{}`. Also the shared shapes of the
 * properties several suites read.
 */
import { z } from 'zod';

export const TemplateResourcesSchema = z.record(z.string(), z.object({
  Type: z.string(),
  Properties: z.record(z.string(), z.unknown()).optional().transform((p) => p ?? {}),
}));

/** One resource with every other key it carries kept (`DependsOn`, `DeletionPolicy`, `Metadata`, …). */
export const LooseTemplateResourceSchema = z.looseObject({ Type: z.string(), Properties: z.record(z.string(), z.unknown()).optional() });

/** An `AWS::Lambda::Function`'s `Environment` property. */
export const LambdaEnvironmentSchema = z.object({ Variables: z.record(z.string(), z.unknown()) });

/** An `AWS::Lambda::Function`'s environment variables. */
export const FunctionVariablesSchema = z.object({ Properties: z.object({ Environment: LambdaEnvironmentSchema }) });

/** An `AWS::Lambda::Function`'s name and environment variables. */
export const FunctionEnvironmentSchema = z.object({
  Properties: z.object({ FunctionName: z.unknown(), Environment: LambdaEnvironmentSchema }),
});
