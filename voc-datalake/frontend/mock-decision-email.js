// Agent decision email mock (8.00.00, G258): GET|PUT /settings/my-decision-email in the
// lambda/shared/agent_decision_mail.py wire shape ({available, enabled, language, updated_at};
// {success: false, error} on 400 and 403). A PUT changes only the fields it names. Stateful for the
// life of the mock process (one mock caller). The mock deployment sends email (`available: true`), so
// Account → Preferences shows the card; start with MOCK_DECISION_EMAIL=off to see it hidden (no
// -c emailFrom: the card is not rendered and a PUT is refused, 403, as the real route refuses it).
// Wired into mock-server.js by handleDomainModules.

const ROUTE = '/settings/my-decision-email';
// shared/briefing_prefs.py LANGUAGES (frontend/src/i18n/languages.ts).
const LANGUAGES = ['en', 'es', 'fr', 'de', 'pt', 'ja', 'zh', 'ko', 'pl'];
const FIELDS = ['enabled', 'language'];
const AVAILABLE = process.env.MOCK_DECISION_EMAIL !== 'off';
const NOT_AVAILABLE = 'Agent decision emails are not available in this deployment';

const choice = { enabled: false, language: 'en', updated_at: null };

function view() {
  return { available: AVAILABLE, enabled: AVAILABLE && choice.enabled, language: choice.language,
    updated_at: choice.updated_at };
}

/** The refusal of a bad body ([status, payload]), or null once the body is stored. */
function save(body) {
  if (!AVAILABLE) return [403, { success: false, error: NOT_AVAILABLE }];
  const unknown = Object.keys(body).filter((name) => !FIELDS.includes(name)).sort((a, b) => a.localeCompare(b));
  if (unknown.length > 0) return [400, { success: false, error: `Unknown field(s): ${unknown.join(', ')}` }];
  if (!FIELDS.some((name) => name in body)) return [400, { success: false, error: `Give at least one of: ${FIELDS.join(', ')}` }];
  if ('enabled' in body && typeof body.enabled !== 'boolean') {
    return [400, { success: false, error: 'enabled must be true or false' }];
  }
  if ('language' in body && !LANGUAGES.includes(body.language)) {
    return [400, { success: false, error: `language must be one of: ${LANGUAGES.join(', ')}` }];
  }
  if ('enabled' in body) choice.enabled = body.enabled;
  if ('language' in body) choice.language = body.language;
  choice.updated_at = new Date().toISOString();
  return null;
}

/** Handle `/settings/my-decision-email`; returns true when the request was taken. */
export function handleDecisionEmailRoutes(req, res, url, send, shared) {
  if (url.pathname !== ROUTE) return false;
  if (req.method === 'GET') {
    send(200, view());
    return true;
  }
  if (req.method !== 'PUT') {
    send(405, { success: false, error: 'Method not allowed' });
    return true;
  }
  shared.collectJson(req, res, (body) => {
    const refused = save(body ?? {});
    if (refused) send(refused[0], refused[1]);
    else send(200, view());
  });
  return true;
}
