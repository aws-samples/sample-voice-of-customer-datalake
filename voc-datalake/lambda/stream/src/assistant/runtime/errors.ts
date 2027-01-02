/**
 * Error → AG-UI RUN_ERROR mapping for the assistant runtime.
 *
 * Client-caused errors (4xx) keep their message — it is written for the
 * caller. Everything else is reported with a fixed, generic message: internal
 * text (stack traces, SDK messages, table names) never reaches the stream.
 */
import { NO_MODEL } from '../../bedrock/model-pick.js';
import { MODEL_UNAVAILABLE_CODE, WORKSPACE_TOKEN_CAP_CODE } from '../contract.js';
import { ApiError, isApiError } from '../../lib/errors.js';
import { WorkspaceTokenCapError } from '../../lib/workspace-token-cap.js';

/** The caller's identity is missing or unusable (fail closed). */
export class UnauthorizedError extends ApiError {
  constructor(message: string) {
    super(message, 401);
    this.name = 'UnauthorizedError';
  }
}

/**
 * No model of the chat's walk passes the model check: the run is refused before any model call, in the check's words,
 * with its own code (contract.ts MODEL_UNAVAILABLE_CODE) so the chat can show its own words and a link to the AI
 * models page.
 */
export class NoModelAvailableError extends ApiError {
  constructor() {
    super(NO_MODEL, 503);
    this.name = 'NoModelAvailableError';
  }
}

export interface RunErrorPayload {
  message: string;
  code: 'invalid_request' | 'unauthorized' | 'forbidden' | 'throttled' | 'service_error' | typeof MODEL_UNAVAILABLE_CODE
    | typeof WORKSPACE_TOKEN_CAP_CODE;
}

const GENERIC_MESSAGE = 'The assistant is temporarily unavailable. Please try again.';
const THROTTLED_MESSAGE = 'The AI model is busy right now. Please try again in a moment.';

export function toRunError(err: unknown): RunErrorPayload {
  if (err instanceof NoModelAvailableError) return { message: NO_MODEL, code: MODEL_UNAVAILABLE_CODE };
  // The workspace's daily token cap (8.00.00, lib/workspace-token-cap.ts): its own code, so the chat says it in the
  // person's language.
  if (err instanceof WorkspaceTokenCapError) return { message: err.message, code: WORKSPACE_TOKEN_CAP_CODE };
  if (isApiError(err) && err.statusCode < 500) {
    if (err.statusCode === 401) return { message: err.message, code: 'unauthorized' };
    if (err.statusCode === 403) return { message: err.message, code: 'forbidden' };
    return { message: err.message, code: 'invalid_request' };
  }
  if (err instanceof Error && err.name === 'ThrottlingException') {
    return { message: THROTTLED_MESSAGE, code: 'throttled' };
  }
  return { message: GENERIC_MESSAGE, code: 'service_error' };
}

/** True for errors the caller caused (logged at warn, not error). */
export function isClientError(err: unknown): boolean {
  return isApiError(err) && err.statusCode < 500;
}
