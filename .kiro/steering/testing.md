---
inclusion: auto
name: testing
description: Testing patterns, anti-patterns, the test suites and their commands, and the production e2e traffic tag for this project.
---

# Writing Tests

How to write tests that catch bugs, document behavior, and remain maintainable for the VoC Data Lake project.

> Based on [BugMagnet](https://github.com/gojko/bugmagnet-ai-assistant) by Gojko Adzic. Adapted with attribution.

## Test Locations & Commands

### Running Tests

```bash
# Frontend tests (TypeScript/React, vitest, jsdom)
cd voc-datalake/frontend
npm test -- --run                         # One run of every spec (`npm test` alone is `vitest`: watch mode in a terminal)
npx vitest run src/components/MetricCard  # One folder or file
npm run test:coverage                     # With the v8 coverage report

# Lambda and plugin tests (Python, pytest; config in voc-datalake/pytest.ini)
cd voc-datalake
bash ../scripts/pinned.sh python -m pytest                       # Every test under lambda/ and plugins/
bash ../scripts/pinned.sh python -m pytest lambda/api/test/      # One directory
bash ../scripts/pinned.sh python -m pytest -n 8 --dist loadgroup -m "not timing"   # In parallel, as scripts/validate.sh runs it
bash ../scripts/pinned.sh python -m pytest -p no:xdist --no-cov -m timing         # The timing tests, apart and untraced

# From the repo root
npm run test:cdk       # CDK suite (voc-datalake/vitest.config.ts, node); needs a built SPA: npm run build first
npm run test:stream    # AI assistant stream Lambda (voc-datalake/lambda/stream, node)
npm run test:backend   # The whole pytest suite with voc-datalake/.venv
```

`pytest.ini`'s `addopts` already turn on `-v`, `--strict-markers` and coverage of `lambda/` and `plugins/`, so a plain
run prints the coverage table. Python commands go through `bash scripts/pinned.sh`, which picks the tree's
`voc-datalake/.venv` and, on a shared big machine, pins the run to NUMA node 0 and caps its workers (pytest 32,
eslint 8). Run it by its path from the folder the command runs in, e.g. `bash ../../scripts/pinned.sh npx vitest run`
in `voc-datalake/frontend` (CONTRIBUTING.md, "On a big machine").

### Test File Locations

| Location | Type | Environment |
|----------|------|-------------|
| `lambda/<area>/test/` (`api/`, `shared/`, `processor/`, `jobs/<job>/`, `agents/`, `engineering/…`) | Lambda unit tests | Python/pytest |
| `plugins/<plugin>/ingestor/test_*.py`, `plugins/<plugin>/test/`, `plugins/_shared/test/` | Plugin and shared plugin tests | Python/pytest |
| `frontend/src/**/*.test.ts(x)` (`components/<Name>/`, `pages/<Page>/`, `store/`, `api/`, `assistant/`, …) | Frontend specs | vitest, jsdom |
| `lib/**/*.test.ts`, `scripts/**/*.test.ts` (in `voc-datalake/`) | CDK and script tests | vitest, node |
| `lambda/stream/src/**/*.test.ts` | Assistant stream Lambda | vitest, node |
| `frontend/e2e/` | Playwright e2e suite against a deployed stack | Playwright |

### Test File Naming Conventions

| Suffix | Use Case |
|--------|----------|
| `*.test.ts` | Logic, services, helpers, stores, the API client |
| `*.test.tsx` | Components and hooks rendered with React Testing Library |
| `*.component.test.tsx` | Optional: a component's larger rendering suites split out of its `*.test.tsx` |
| `test_*.py` | Python tests |
| `*_test.py` | Alternative Python test naming (`python_files` in `pytest.ini`) |

Every frontend spec runs in the same jsdom environment (`frontend/vitest.config.ts` has one `test` block, no
projects); the suffix does not change it.

---

## Python Lambda Testing (pytest)

### Setup

The test tools live in `voc-datalake/requirements-dev.txt` (pytest, pytest-cov, pytest-mock, pytest-xdist,
hypothesis, time-machine, moto, and the gate tools). Install them with the Lambda layers into `voc-datalake/.venv`:

```bash
cd voc-datalake && python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt \
  -r lambda/layers/ingestion-deps/requirements.txt -r lambda/layers/processing-deps/requirements.txt \
  -r lambda/layers/signing-deps/requirements.txt -r lambda/layers/email-intake-deps/requirements.txt \
  -r lambda/layers/engineering-ci-deps/requirements.txt \
  -r lambda/layers/bedrock-sdk-deps/requirements.txt
```

### Project Structure for Tests

```
voc-datalake/
├── conftest.py                 # Moves the clock to 12:00 UTC of today for the whole run
├── pytest.ini                  # testpaths lambda + plugins, markers, coverage
├── lambda/
│   ├── conftest.py             # Env vars, fake AWS credentials, strict DynamoDB/IAM checks (autouse)
│   ├── api/
│   │   ├── metrics_handler.py
│   │   └── test/
│   │       ├── conftest.py     # api_gateway_event, lambda_context, sample_feedback_item(s), …
│   │       ├── handler_events_fixtures.py   # call_route, keyed_get_item, …
│   │       └── test_metrics_handler.py
│   ├── processor/
│   │   ├── handler.py
│   │   └── test/
│   └── shared/
│       ├── converse.py
│       └── test/
│           └── test_converse.py
└── plugins/
    └── _shared/
        ├── base_ingestor.py
        └── test/
```

### conftest.py - Shared Fixtures

The conftest files are layered; read them before adding a fixture of your own:

- `voc-datalake/conftest.py` moves the clock to 12:00 UTC of today (time-machine, still ticking), so a run that
  crosses midnight cannot split "today" between a fixture and the handler. `VOC_TEST_MIDDAY_FORCE` replays another day.
- `lambda/conftest.py` sets the environment every handler reads at import (`FEEDBACK_TABLE`, `AGGREGATES_TABLE`,
  `WORKSPACES_TABLE`, `PROJECTS_TABLE`, `ALLOWED_ORIGIN`, …), replaces the AWS credentials with fakes, and installs
  `lambda/shared/test/strict_dynamodb.py` and `strict_iam.py` (autouse): moto then refuses a Query filter on a key
  attribute and a Lambda calling a DynamoDB action its role lacks (every Python Lambda role: the memory, agents and
  brief roles from `lib/stacks/memory-agents-dynamodb-grants.json`, every other from
  `lib/stacks/lambda-dynamodb-grants.json`, which `scripts/audit/lambda_dynamodb_grants.py --write` derives from the
  synthesized stacks and `scripts/audit/test_lambda_dynamodb_grants.py` pins; regenerate it with a grant change).
- `lambda/api/test/conftest.py` adds the API fixtures: `api_gateway_event` (a factory: `method`, `path`,
  `query_params`, `body`, `path_params`, `headers`, `resource`, `claims`; the caller is an admin unless `claims` says
  otherwise), `lambda_context`, `sample_feedback_item(s)`, `existing_project`, `deployment_wide_metrics_request`, and
  autouse resets of the warm-container caches.

```python
"""A fixture beside the shared ones: environment first, then the import."""
import os

os.environ.setdefault('MY_TABLE', 'test-my-table')  # before the handler is imported

import pytest
from unittest.mock import MagicMock


@pytest.fixture
def mock_my_table():
    """A DynamoDB Table double answering an empty page."""
    table = MagicMock()
    table.query.return_value = {'Items': [], 'Count': 0}
    table.get_item.return_value = {}
    return table
```

### Lambda Handler Test Structure

Drive a route through `lambda_handler` with `call_route` (`lambda/api/test/handler_events_fixtures.py`), which builds
the event, runs the handler and decodes the body. Real examples: `lambda/api/test/test_metrics_handler.py`.

```python
"""Tests for metrics_handler.py"""
from unittest.mock import MagicMock, patch

import pytest
from handler_events_fixtures import call_route

from metrics_handler import lambda_handler

# Cases that call the data helpers outside a request run deployment-wide, as the middleware sets it.
pytestmark = pytest.mark.usefixtures('deployment_wide_metrics_request')


class TestListFeedbackEndpoint:
    """Tests for GET /feedback."""

    @patch('metrics_handler.feedback_table')
    @patch('metrics_handler.aggregates_table', new=MagicMock())
    def test_returns_empty_list_when_no_feedback_exists(self, mock_fb_table, api_gateway_event, lambda_context):
        mock_fb_table.query.return_value = {'Items': []}

        response, body = call_route(
            lambda_handler, api_gateway_event, lambda_context,
            method='GET', path='/feedback', query_params={'days': '7'},
        )

        assert response['statusCode'] == 200
        assert body['count'] == 0
        assert body['items'] == []


class TestValidateDays:
    """shared.api.validate_days: 0 (all time) through MAX_FEEDBACK_WINDOW_DAYS (9999)."""

    def test_returns_default_when_value_is_none(self):
        from shared.api import validate_days
        assert validate_days(None, default=30) == 30

    def test_returns_default_when_value_is_invalid_string(self):
        from shared.api import validate_days
        assert validate_days('invalid', default=7) == 7

    def test_clamps_a_negative_to_all_time(self):
        from shared.api import validate_days
        assert validate_days(-5) == 0

    def test_clamps_to_max_value(self):
        from shared.api import validate_days
        assert validate_days(10000) == 9999
        assert validate_days(1000, max_val=90) == 90

    def test_accepts_valid_string_integer(self):
        from shared.api import validate_days
        assert validate_days('30', default=7) == 30
```

### Mocking AWS Services with moto

`moto` 5 (`mock_aws`) gives a realistic in-memory DynamoDB, S3, SQS and Secrets Manager. Start it once per test, in a
fixture or as a decorator, not both:

```python
"""Tests using moto for realistic AWS mocking."""
import boto3
import pytest
from moto import mock_aws


@pytest.fixture
def feedback_table():
    """A moto DynamoDB table with the feedback key layout."""
    with mock_aws():
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.create_table(
            TableName='test-feedback',
            KeySchema=[
                {'AttributeName': 'pk', 'KeyType': 'HASH'},
                {'AttributeName': 'sk', 'KeyType': 'RANGE'},
            ],
            AttributeDefinitions=[
                {'AttributeName': 'pk', 'AttributeType': 'S'},
                {'AttributeName': 'sk', 'AttributeType': 'S'},
            ],
            BillingMode='PAY_PER_REQUEST',
        )
        yield table


def test_stores_feedback_item_under_its_source_partition(feedback_table):
    feedback_table.put_item(Item={
        'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#123', 'feedback_id': '123', 'text': 'Great product!',
    })

    item = feedback_table.get_item(Key={'pk': 'SOURCE#webscraper', 'sk': 'FEEDBACK#123'})['Item']
    assert item['feedback_id'] == '123'
    assert item['text'] == 'Great product!'
```

### Testing Bedrock Integration

Text generation goes through `shared/converse.py` (`converse`, `converse_detailed`, `converse_chain`), so a test
doubles ONE seam: `shared.converse.get_bedrock_client`. Model ids are resolved inside the code under test
(`shared.model_config.get_active_model_id(surface=...)`); never hardcode one in a test either. A module that calls a
Bedrock client itself (embeddings, persona avatars, the image model, design vision, the engineering runtime) is
doubled at its own client getter. The real examples live in `lambda/shared/test/test_converse.py`.

```python
"""Tests for a feature that asks Bedrock through shared.converse."""
from unittest.mock import patch, MagicMock
from botocore.exceptions import ClientError


def _reply(text: str) -> dict:
    """A Converse response carrying one text block."""
    return {'output': {'message': {'content': [{'text': text}]}}}


class TestConverse:
    @patch('shared.converse.get_bedrock_client')
    def test_returns_the_models_text(self, mock_get_client):
        client = MagicMock()
        client.converse.return_value = _reply('Hello, world!')
        mock_get_client.return_value = client

        from shared.converse import converse
        assert converse('Say hello', surface='utilities') == 'Hello, world!'
        client.converse.assert_called_once()

    @patch('shared.converse.get_bedrock_client')
    def test_retries_a_throttle_then_succeeds(self, mock_get_client):
        client = MagicMock()
        throttle = ClientError({'Error': {'Code': 'ThrottlingException'}}, 'Converse')
        client.converse.side_effect = [throttle, _reply('Success')]
        mock_get_client.return_value = client

        from shared.converse import converse
        assert converse('Test', max_retries=3) == 'Success'
        assert client.converse.call_count == 2
```

A route that calls Bedrock is tested the same way, one layer up: patch
`shared.converse.converse` (or the handler's imported name) with `return_value='...'`, drive the
route through `lambda_handler`, and assert on the response shape plus the prompt the mock received.

### Lambda Test Checklist

**Pre-Test Setup:**
- [ ] Environment variables set before the handler is imported (the conftests set the common ones)
- [ ] AWS clients and tables patched where the handler holds them (`metrics_handler.feedback_table`)
- [ ] Fixtures for common test data reused from the conftest, not copied

**Mocking Strategy:**
- [ ] Use `@patch` for module-level clients and tables
- [ ] Mock at the import boundary (e.g., `shared.converse.get_bedrock_client`)
- [ ] Use `moto` for realistic DynamoDB/S3/SQS testing when needed
- [ ] Return proper response shapes from mocks

**Test Categories:**
- [ ] Happy path: Valid inputs return expected outputs
- [ ] Validation: Invalid inputs are rejected with proper errors
- [ ] Edge cases: Empty results, boundary values
- [ ] Error handling: Service failures handled gracefully
- [ ] Integration: End-to-end handler tests with mocked AWS

**A new route also passes the suites that classify every route:**
- [ ] `lambda/api/test/test_route_admin_gates.py`: a mutating route is listed as admin-only (or platform-admin /
  workspace-admin only) or open by decision, with its reason
- [ ] `lambda/api/test/test_cross_workspace_routes.py`: the route is in exactly one table (workspace-scoped, by
  design, or behind the projects switch, `cross_workspace_pending.py`)
- [ ] A frontend call to it has a mock route and a `frontend/mock-coverage.json` entry (`npm run check:mock`)

### Property Tests (Hypothesis)

A rule that must hold for every input (who may do what, which version a document gets, where a change applies)
gets a property test beside its example tests: `test_<module>_properties.py` in the module's `test/` directory
(most are in `lambda/shared/test/`).

- State the invariant in words a person would say, in the class docstring.
- Use realistic generators: titles, ids and documents shaped like real ones, plus the odd cases (blank, repeated,
  overlapping, Unicode). Random text alone is not enough.
- Decorate every property with the `@PROPERTY` of its area (each module's docstring says what it sets):
  `shared.test.property_settings` for the documents, prototypes and project export, `shared.test.ws_properties` for
  the workspace layer (no example database), `shared.test.properties` for the engineering agents (its failing-example
  database is `shared/test/hypothesis-regressions/`).
- A case worth keeping goes in as `@example(...)`.
- After the properties are in, run `voc-datalake/scripts/mutate-python.sh <module.py> <tests>` and read every
  survivor. Either kill it with a test, or, for an equivalent mutant (no input can tell it apart from the code), mark
  the line `# pragma: no mutate` with the reason.

---

## Frontend Testing (TypeScript/React)

### Setup

The test dependencies are already in `frontend/package.json`: `vitest` and `@vitest/coverage-v8` 5.1.2 (exact),
`@testing-library/react` 16, `@testing-library/jest-dom` 8, `@testing-library/user-event` 14 and `jsdom` 31.
`npm install` in `voc-datalake/frontend` is all a new checkout needs.

### Vitest Configuration

`frontend/vitest.config.ts` (do not create another) sets, among others:

- `environment: 'jsdom'`, `globals: true`, `setupFiles: ['./src/test/setup.ts']`,
  `include: ['src/**/*.{test,spec}.{ts,tsx}']`, `testTimeout: 10000`;
- `maxWorkers`: one per CPU, at most 32, and `--disable-wasm-trap-handler` for every worker (outside Stryker);
- v8 coverage over every `src/**/*.{ts,tsx}` file, read by the per-file coverage gate (`docs/coverage-gate.md`);
- the aliases `@` (`src/`) and `@test` (`src/test/`), plus the modules shared with the stream Lambda (`@stream`).

### Test Setup Files

`frontend/src/test/setup.ts` is the only `setupFiles` entry. It:

- loads `@testing-library/jest-dom` and sets React Testing Library's `asyncUtilTimeout` to 5 s;
- initialises i18next with the English locale files inline, so a spec asserts the real English copy;
- after each test runs `cleanup()`, `vi.clearAllMocks()` and puts the real `window.location` back;
- stubs what jsdom lacks: `matchMedia`, `ResizeObserver`, `IntersectionObserver`, `window.scrollTo`,
  `URL.createObjectURL` / `revokeObjectURL`, `localStorage` and `navigator.clipboard`.

The shared helpers live beside it in `frontend/src/test/` (import them as `@test/<name>`):

| Helper | What it gives |
|--------|---------------|
| `test-utils.tsx` | `render(ui, { initialEntries })` wrapped in a no-retry QueryClient and the router |
| `TestRouter.tsx` | `TestRouter` (a `MemoryRouter`, the one place to configure every spec's router) and `AllProviders` |
| `query-client.tsx` | `createTestQueryClient` (no retries, `gcTime: 0`), `createQueryWrapper`, `renderWithQueryClient` |
| `fetch-mock.ts` | `installFetchMock`, `mockJsonOnce`, `mockStatusOnce`, `requestUrl`, `requestHeaders`, `expectFetchedWith` |
| `page-mocks.tsx` | Store mocks for page specs (`configStoreHookMock`, …) |

```typescript
import { screen } from '@testing-library/react'
import { render } from '@test/test-utils'

render(<MyComponent />, { initialEntries: ['/dashboard'] })
expect(screen.getByText('Dashboard')).toBeInTheDocument()
```

### Component Test Examples

#### Testing SentimentBadge Component

The badge colours by meaning (design-system tones) and shows the translated label, never the raw stored value
(`src/components/SentimentBadge/SentimentBadge.test.tsx`):

```typescript
// src/components/SentimentBadge/SentimentBadge.test.tsx
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import SentimentBadge from './SentimentBadge'

describe('SentimentBadge', () => {
  it('renders positive sentiment with the ok tone', () => {
    render(<SentimentBadge sentiment="positive" />)

    expect(screen.getByText('Positive')).toHaveClass('bg-ok-subtle', 'text-ok')
  })

  it('renders negative sentiment with the danger tone', () => {
    render(<SentimentBadge sentiment="negative" />)

    expect(screen.getByText('Negative')).toHaveClass('bg-danger-subtle', 'text-danger')
  })

  it('reads an unknown sentiment as neutral, in words and in tone', () => {
    render(<SentimentBadge sentiment="unknown" />)

    expect(screen.getByText('Neutral')).toHaveClass('bg-bg-hover', 'text-muted')
  })

  it('shows a given label instead, keeping the tone of the sentiment', () => {
    render(<SentimentBadge sentiment="negative" label="Mostly negative" />)

    expect(screen.getByText('Mostly negative')).toHaveClass('text-danger')
  })

  it('applies the medium size when asked', () => {
    render(<SentimentBadge sentiment="positive" size="md" />)

    expect(screen.getByText('Positive')).toHaveClass('px-3', 'py-1', 'text-sm')
  })
})
```

#### Testing MetricCard Component

`icon` is required; a number is grouped in the app language and the trend is labelled for assistive tech
(`src/components/MetricCard/MetricCard.test.tsx`):

```typescript
// src/components/MetricCard/MetricCard.test.tsx
import { describe, it, expect } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MessageSquare } from 'lucide-react'
import MetricCard from './MetricCard'

const ICON = <MessageSquare aria-hidden="true" />

describe('MetricCard', () => {
  it('renders title and a numeric value grouped in the app language', () => {
    render(<MetricCard icon={ICON} title="Total Feedback" value={26622} />)

    expect(screen.getByText('Total Feedback')).toBeInTheDocument()
    expect(screen.getByText('26,622')).toBeInTheDocument()
  })

  it('marks an approximate value with a leading "~"', () => {
    render(<MetricCard icon={ICON} title="Total Feedback" value={1234} approximate />)

    expect(screen.getByText('~1,234')).toBeInTheDocument()
  })

  it('displays positive change with up trend', () => {
    render(<MetricCard icon={ICON} title="Feedback" value={100} change={15} trend="up" />)

    expect(screen.getByText('+15%')).toBeInTheDocument()
    expect(screen.getByLabelText(/increased by 15%/i)).toBeInTheDocument()
  })

  it('displays negative change with down trend', () => {
    render(<MetricCard icon={ICON} title="Feedback" value={100} change={-10} trend="down" />)

    expect(screen.getByText('-10%')).toBeInTheDocument()
    expect(screen.getByLabelText(/decreased by 10%/i)).toBeInTheDocument()
  })
})
```

#### Testing Components with API Calls

`vi.mock` is hoisted above every import, and its factory runs before the module's own `const`s are initialised. A
factory may therefore reach a module-level mock only inside a function it returns (called later, at render time), or
through `vi.hoisted`. The full page example is `src/pages/Dashboard/Dashboard.test.tsx`.

```typescript
// src/pages/Dashboard/Dashboard.test.tsx (shortened)
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { screen, waitFor } from '@testing-library/react'
import { renderWithQueryClient } from '@test/query-client'
import { TestRouter } from '@test/TestRouter'

const mockGetSummary = vi.fn<(...args: unknown[]) => unknown>()
const mockGetSentiment = vi.fn<(...args: unknown[]) => unknown>()

// Read lazily: each arrow runs at render time, when the mocks above exist.
vi.mock('../../api/client', () => ({
  api: {
    getSummary: (range: unknown, source?: string) => mockGetSummary(range, source),
    getSentiment: (range: unknown, source?: string) => mockGetSentiment(range, source),
    getCategories: () => Promise.resolve({ categories: {} }),
    getSources: () => Promise.resolve({ sources: {} }),
    getUrgentFeedback: () => Promise.resolve({ items: [] }),
  },
  getDateRangeParams: () => ({ days: 7 }),
}))

// Read eagerly by the factory: declare it with vi.hoisted.
const { mockSetTimeRange } = vi.hoisted(() => ({ mockSetTimeRange: vi.fn() }))
vi.mock('../../store/configStore', () => import('@test/page-mocks').then((m) => m.configStoreHookMock({
  timeRange: '7d',
  customDays: null,
  config: { apiEndpoint: 'https://api.example.com', brandName: 'Example Air' },
  setTimeRange: mockSetTimeRange,
})))
// The full spec also mocks the viewer-scope hook, the feed cards and recharts.

import Dashboard from './Dashboard'

function renderDashboard() {
  return renderWithQueryClient(<TestRouter initialEntries={['/']}><Dashboard /></TestRouter>)
}

describe('Dashboard', () => {
  beforeEach(() => {
    mockGetSummary.mockResolvedValue({ total_feedback: 1234, avg_sentiment: 0.65, urgent_count: 5,
      daily_totals: [], daily_sentiment: [] })
    mockGetSentiment.mockResolvedValue({ breakdown: { positive: 60, negative: 20, neutral: 20 } })
  })

  it('displays the total feedback after loading', async () => {
    renderDashboard()

    await waitFor(() => expect(screen.getByText('1,234')).toBeInTheDocument())
    expect(mockGetSummary).toHaveBeenCalledWith({ days: 7 }, undefined)
  })
})
```

#### Testing Zustand Stores

Reset the store's state in `beforeEach`, then drive it through `getState()`
(`src/store/configStore.test.ts`, `src/store/authStore.test.ts`):

```typescript
// src/store/configStore.test.ts (shortened)
import { describe, it, expect, beforeEach } from 'vitest'
import { useConfigStore } from './configStore'

describe('configStore', () => {
  beforeEach(() => {
    useConfigStore.setState({
      config: {
        apiEndpoint: '',
        brandName: '',
        brandHandles: [],
        hashtags: [],
        urlsToTrack: [],
        sources: { webscraper: { enabled: false, schedule: 'rate(5 minutes)', credentials: {} } },
      },
      timeRange: '7d',
      customDays: null,
      dateBasis: 'imported',
    })
  })

  it('preserves existing config when updating partial config', () => {
    useConfigStore.getState().setConfig({ brandName: 'Example Air' })
    useConfigStore.getState().setConfig({ hashtags: ['#exampleair'] })

    const { config } = useConfigStore.getState()
    expect(config.brandName).toBe('Example Air')
    expect(config.hashtags).toEqual(['#exampleair'])
  })

  it('keeps a rolling custom window in days', () => {
    useConfigStore.getState().setTimeRange('custom')
    useConfigStore.getState().setCustomDays(21)

    expect(useConfigStore.getState()).toMatchObject({ timeRange: 'custom', customDays: 21 })
  })
})
```

`setConfig` discards an `apiEndpoint` outside the trusted-origin allowlist (built from the runtime config), so a spec
that sets one mocks `../runtimeConfig` first, as `configStore.test.ts` does. The auth store's `setUser` sets
`isAuthenticated` from the user, `setTokens` stores the access and ID tokens and marks the session ready, and
`logout` clears all of it:

```typescript
// src/store/authStore.test.ts (shortened)
import { describe, it, expect, beforeEach } from 'vitest'
import { useAuthStore } from './authStore'

describe('authStore', () => {
  beforeEach(() => {
    useAuthStore.getState().logout()
  })

  it('clears authentication on logout', () => {
    const { setUser, setTokens, logout } = useAuthStore.getState()
    setUser({ username: 'test', email: 'test@example.com', groups: [] })
    setTokens({ accessToken: 'access', idToken: 'id' })

    logout()

    expect(useAuthStore.getState()).toMatchObject({
      user: null, accessToken: null, idToken: null, isAuthenticated: false, sessionReady: false,
    })
  })
})
```

#### Testing API Client

Drive the real client against a stubbed `fetch` (`@test/fetch-mock`). The client attaches the Cognito ID token only
for a trusted origin, so mock `../runtimeConfig` as loaded (`src/api/client.test.ts`; the per-endpoint URL, method
and body round-trips are in `src/api/client.endpoints.test.ts`):

```typescript
// src/api/client.test.ts (shortened)
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { expectFetchedWith, installFetchMock, mockJsonOnce, mockStatusOnce } from '@test/fetch-mock'

const { ENDPOINT } = vi.hoisted(() => ({ ENDPOINT: 'https://api.example.com' }))

vi.mock('../store/configStore', () => ({
  useConfigStore: { getState: vi.fn(() => ({ config: { apiEndpoint: ENDPOINT }, dateBasis: 'imported' })) },
}))
vi.mock('../runtimeConfig', () => ({
  isConfigLoaded: vi.fn(() => true),
  getRuntimeConfig: vi.fn(() => ({
    apiEndpoint: ENDPOINT,
    cognito: { userPoolId: 'pool-1', clientId: 'client-1', region: 'us-east-1' },
  })),
}))
vi.mock('../services/auth', () => ({
  authService: {
    isConfigured: vi.fn(() => true),
    getIdToken: vi.fn(() => 'mock-id-token'),
    refreshSession: vi.fn(() => Promise.resolve(undefined)),
    signOut: vi.fn(),
  },
}))

import { api } from './client'

beforeEach(() => {
  installFetchMock()
})

describe('getFeedback', () => {
  it('fetches feedback with correct query parameters', async () => {
    mockJsonOnce({ count: 2, items: [{ feedback_id: '1' }, { feedback_id: '2' }] })

    const result = await api.getFeedback({ days: 7, source: 'webscraper' })

    expectFetchedWith('https://api.example.com/feedback?days=7&source=webscraper', {
      headers: expect.objectContaining({ 'Content-Type': 'application/json', 'Authorization': 'mock-id-token' }),
    })
    expect(result.items.map((i) => i.feedback_id)).toEqual(['1', '2'])
  })

  it('throws error on non-ok response', async () => {
    mockStatusOnce(500)

    await expect(api.getFeedback({ days: 7 })).rejects.toThrow('API Error: 500')
  })
})

describe('getSummary', () => {
  it('fetches summary with the date range and source', async () => {
    mockJsonOnce({})

    await api.getSummary({ days: 7 }, 'webscraper')

    expectFetchedWith('https://api.example.com/metrics/summary?days=7&source=webscraper')
  })
})
```

### Component Test Checklist

**Pre-Test Setup:**
- [ ] Spec beside the component: `<Name>.test.tsx` in its folder
- [ ] Mocks a `vi.mock` factory reads eagerly are declared with `vi.hoisted`; others are read inside functions
- [ ] Component imported after the `vi.mock` calls
- [ ] Per-test mock values set in `beforeEach` (`setup.ts` already clears call history after each test)

**API Mocking:**
- [ ] Mock `../api/client` (or the feature's API module) with every method the component calls
- [ ] Return proper response shapes
- [ ] Mock stores (`authStore`, `configStore`) as needed

**Router Setup:**
- [ ] Wrap in `<TestRouter>` from `@test/TestRouter` with `initialEntries`, or use `render` from `@test/test-utils`
- [ ] Define `<Routes>` with the real path pattern when the component reads `useParams`

**Test Categories:**
- [ ] Rendering: Content displays correctly after load
- [ ] Loading states: Spinner shown while fetching
- [ ] Error states: Error messages for API failures
- [ ] User interactions: Clicks, form inputs, navigation
- [ ] Edge cases: Empty data, missing optional props

---

## Production E2E Traffic and Log Sweeps

Every request the production e2e suite (`voc-datalake/frontend/e2e`) sends is tagged, so a log or error sweep can
tell test traffic from real users. A sharded run makes about 1,000 deliberate 4xx calls (negative auth tests,
fake-id sweeps, GET-after-DELETE proofs); without the tag they drown real errors. CloudWatch cannot delete single
log events, so never try to "clean" logs: filter by the tag.

- **The tag:** User-Agent token `voc-e2e/<run tag>` (`frontend/e2e/lib/trafficTag.ts`). Browser contexts get it
  through `use.userAgent`; every Node-side call MUST go through `e2eFetch` (a bare `fetch(` in `e2e/lib` or
  `e2e/tests` fails `unit/trafficTag.spec.ts`). A User-Agent needs no CORS change; do not add a custom request header.
  `frontend/e2e/scripts/run-sharded.sh` sets one `E2E_TAG_RUN_ID` for all shards.
- **Where it shows:** the API Gateway access log has `userAgent` (plus `resourcePath`, `integrationStatus`,
  `errorMessage`; `lib/stacks/api-access-log.ts`), and every log line of a tagged API Lambda invocation has
  `test_run` (`lambda/shared/e2e_tag.py`, applied by `api_handler`). The TypeScript `voc-chat-stream` and
  `voc-plan-step` Lambdas tag every console line the same way (`lambda/stream/src/lib/log-tags.ts` `withLogTags`,
  with the line's `workspace_id`). An assistant plan carries its approval's tag: `POST /agents/plans` stores the
  request's run id on the plan's META (`test_run`, read from the User-Agent like every API line's, never from the
  body), the plan conductor (`voc-agent-conductor`) puts it on its own lines for that plan and in each step's event,
  and `voc-plan-step` tags its lines from that event (`carriedRunId`, the same token rule; an invalid value is
  dropped). So `filter not ispresent(test_run)` drops an e2e plan's conductor and step lines too.
- **Sweep queries (Logs Insights):**

```
# API access log: real traffic only / one run only
filter isblank(userAgent) or userAgent not like /voc-e2e\//
filter userAgent like /voc-e2e\/<run tag>/
# API Lambda logs
filter not ispresent(test_run)
```

- **Expected refusals:** a call meant to be refused declares its status (`apiCall(..., { expect: [403] })`,
  `e2eFetch(..., { expect })`, `expectRefusal(page, ...)`), sent as `voc-e2e-expect/<status>`;
  `voc-datalake/scripts/ops/log_sweep.py` counts those 4xx and lists every other 4xx, 5xx and Lambda error, e2e
  traffic included.
- **Hand-made probes** against production (curl, scratch scripts) should send the token too
  (`curl -A "node voc-e2e/<label>"`), so they are excluded like the suite.
- **A new API Lambda entry point** that does not use `api_handler` must apply `with_test_run_tag(logger)`
  outermost (a TypeScript one `withLogTags`), or its lines cannot be filtered.
- Anyone can send the token, so it hides traffic only from the DEFAULT sweep; when investigating abuse, include it
  (`filter userAgent like /voc-e2e\//` shows every tagged request by IP).

Details: `voc-datalake/frontend/e2e/README.md` → "Test traffic tag".

---

## Critical Rules

**Test names describe outcomes, not actions.** "returns empty array when input is null" not "test null input". The name IS the specification.

**Assertions must match test titles.** If the test claims to verify "different IDs", assert on the actual ID values—not just count or existence.

**Assert specific values, not types.** `expect(result).toEqual(['First.', ' Second.'])` not `expect(result).toBeDefined()`. Specific assertions catch specific bugs.

**One concept per test.** Each test verifies one behavior. If you need "and" in your test name, split it.

**Bugs cluster together.** When you find one bug, test related scenarios. The same misunderstanding often causes multiple failures.

## Test Naming

**Pattern:** `[outcome] when [condition]`

### Good Names (Describe Outcomes)

```
returns empty array when input is null
throws ValidationError when email format invalid
calculates tax correctly for tax-exempt items
preserves original order when duplicates removed
displays loading spinner while fetching data
filters feedback by source when source param provided
```

### Bad Names (Describe Actions)

```
test null input           // What about null input?
should work               // What does "work" mean?
handles edge cases        // Which edge cases?
email validation test     // What's being validated?
```

## Assertion Best Practices

### Assert Specific Values

```typescript
// WEAK - passes even if completely wrong data
expect(result).toBeDefined()
expect(result.items).toHaveLength(2)
expect(user).toBeTruthy()

// STRONG - catches actual bugs
expect(result).toEqual({ status: 'success', items: ['a', 'b'] })
expect(user.email).toBe('test@example.com')
```

```python
# WEAK - Python
assert result is not None
assert len(items) == 2

# STRONG - Python
assert result == {'status': 'success', 'items': ['a', 'b']}
assert user['email'] == 'test@example.com'
```

### Match Assertions to Test Title

```typescript
// TEST SAYS "different IDs" BUT ASSERTS COUNT
it('generates different IDs for each call', () => {
  const id1 = generateId()
  const id2 = generateId()
  expect([id1, id2]).toHaveLength(2)  // WRONG: doesn't check they're different!
})

// ACTUALLY VERIFIES DIFFERENT IDs
it('generates different IDs for each call', () => {
  const id1 = generateId()
  const id2 = generateId()
  expect(id1).not.toBe(id2)  // RIGHT: verifies the claim
})
```

## Test Structure

### Arrange-Act-Assert

```typescript
it('calculates total with tax for non-exempt items', () => {
  // Arrange: Set up test data
  const item = { price: 100, taxExempt: false }
  const taxRate = 0.1

  // Act: Execute the behavior
  const total = calculateTotal(item, taxRate)

  // Assert: Verify the outcome
  expect(total).toBe(110)
})
```

```python
def test_calculates_total_with_tax_for_non_exempt_items():
    # Arrange
    item = {'price': 100, 'tax_exempt': False}
    tax_rate = 0.1

    # Act
    total = calculate_total(item, tax_rate)

    # Assert
    assert total == 110
```

### One Concept Per Test

```typescript
// MULTIPLE CONCEPTS - hard to diagnose failures
it('validates and processes order', () => {
  expect(validate(order)).toBe(true)
  expect(process(order).status).toBe('complete')
  expect(sendEmail).toHaveBeenCalled()
})

// SINGLE CONCEPT - clear failures
it('accepts valid orders', () => {
  expect(validate(validOrder)).toBe(true)
})

it('rejects orders with negative quantities', () => {
  expect(validate(negativeQuantityOrder)).toBe(false)
})

it('sends confirmation email after processing', () => {
  process(order)
  expect(sendEmail).toHaveBeenCalledWith(order.customerEmail)
})
```


## Edge Case Checklists

When testing a function, systematically consider these edge cases based on input types.

### Numbers

- [ ] Zero
- [ ] Negative numbers
- [ ] Very large numbers (near MAX_SAFE_INTEGER / sys.maxsize)
- [ ] Decimal precision (0.1 + 0.2)
- [ ] NaN / None
- [ ] Infinity / -Infinity
- [ ] Boundary values (off-by-one at limits)

### Strings

- [ ] Empty string `""`
- [ ] Whitespace only `"   "`
- [ ] Very long strings (10K+ characters)
- [ ] Unicode: emojis, RTL text, combining characters
- [ ] Special characters: quotes, backslashes, null bytes
- [ ] SQL/HTML/script injection patterns
- [ ] Leading/trailing whitespace

### Collections (Arrays, Objects, Lists, Dicts)

- [ ] Empty collection `[]`, `{}`
- [ ] Single element
- [ ] Duplicates
- [ ] Nested structures
- [ ] Very large collections (performance)

### Dates and Times

- [ ] Leap years (Feb 29)
- [ ] Daylight saving transitions
- [ ] Timezone boundaries
- [ ] Midnight (00:00:00); the pytest run sits at 12:00 UTC (`voc-datalake/conftest.py`), so a midnight case
  travels there itself
- [ ] Year boundaries (Dec 31 -> Jan 1)
- [ ] Invalid dates (Feb 30, Month 13)

### Null and Undefined

- [ ] `null` / `None` input
- [ ] `undefined` input (TypeScript)
- [ ] Missing optional properties
- [ ] Explicit `undefined` vs missing key

### VoC Domain-Specific

- [ ] Feedback with no text
- [ ] Feedback with very long text (10K+ chars)
- [ ] Invalid sentiment values
- [ ] Missing source_platform
- [ ] Future dates in source_created_at
- [ ] Negative sentiment scores
- [ ] Rating outside 1-5 range
- [ ] Empty category
- [ ] Unicode in feedback text (emojis, RTL)
- [ ] Inside a workspace (`X-Workspace-Id`) and without one; another workspace's id answers the one 404

## Anti-Patterns to Avoid

```typescript
// ❌ Testing implementation details
expect(component.state.isLoading).toBe(true);

// ✅ Test visible behavior
expect(screen.getByText('Loading...')).toBeInTheDocument();

// ❌ Using container queries
const button = container.querySelector('.btn-primary');

// ✅ Use semantic queries
const button = screen.getByRole('button', { name: 'Submit' });

// ❌ Vague assertions
expect(result).toBeDefined();
expect(items).toHaveLength(2);

// ✅ Specific assertions
expect(result).toEqual({ status: 'success', count: 2 });
expect(items).toEqual(['Item 1', 'Item 2']);

// ❌ Multiple concepts per test
it('handles form', () => {
  expect(getError()).toBeInTheDocument();
  expect(mockSubmit).toHaveBeenCalled();
  expect(navigate).toHaveBeenCalledWith('/success');
});

// ✅ Separate tests for each behavior
it('shows validation error for invalid input', () => {});
it('calls submit handler with form data', () => {});
it('navigates to success page after submission', () => {});
```

```python
# ❌ Testing implementation details
assert handler._internal_cache == {}

# ✅ Test observable behavior
assert handler.get_cached_value('key') is None

# ❌ Vague assertions
assert result is not None
assert len(items) > 0

# ✅ Specific assertions
assert result == {'status': 'success', 'count': 2}
assert items == ['Item 1', 'Item 2']
```

## Query Priority (React Testing Library)

| Query | Use Case | Example |
|-------|----------|---------|
| `getByRole` | Semantic elements (preferred) | `getByRole('button', { name: 'Submit' })` |
| `getByLabelText` | Form fields with labels | `getByLabelText('Email Address')` |
| `getByPlaceholderText` | Inputs without labels | `getByPlaceholderText('Enter email...')` |
| `getByText` | Unique text content | `getByText('Welcome back!')` |
| `getAllByText` | Text appearing multiple times | `getAllByText('Home')` |
| `getByTestId` | Last resort for ambiguous elements | `getByTestId('submit-button')` |

## User Interactions

Use `userEvent` instead of `fireEvent`:

```typescript
// ✅ userEvent - simulates real interactions
await userEvent.click(button);
await userEvent.type(input, 'Hello');

// ❌ fireEvent - too low-level
fireEvent.click(button);
```


## Preventing Infinite Loops in Tests

When mocking hooks that return functions used in `useCallback` dependencies:

```typescript
// ❌ BAD - Creates new function on every render, triggers infinite useEffect
vi.mock('../hooks/useItems', () => ({
  useItems: () => ({
    addItem: vi.fn(),  // New function every render!
  }),
}));

// ✅ GOOD - Stable function reference across renders (read inside useItems, at render time)
const mockAddItem = vi.fn();
vi.mock('../hooks/useItems', () => ({
  useItems: () => ({
    addItem: mockAddItem,  // Same reference
  }),
}));
```

## Bug Clustering

When you discover a bug, don't stop—explore related scenarios:

1. **Same function, similar inputs** - If null fails, test undefined, empty string
2. **Same pattern, different locations** - If one endpoint mishandles auth, check others
3. **Same developer assumption** - If off-by-one here, check other boundaries
4. **Same data type** - If dates fail at DST, check other time edge cases

## When Tempted to Cut Corners

- If your test name says "test" or "should work": STOP. What outcome are you actually verifying? Name it specifically.

- If you're asserting `toBeDefined()` or `toBeTruthy()`: STOP. What value do you actually expect? Assert that instead.

- If your assertion doesn't match your test title: STOP. Either fix the assertion or rename the test. They must agree.

- If you're testing multiple concepts in one test: STOP. Split it. Future you debugging a failure will thank you.

- If you found a bug and wrote one test: STOP. Bugs cluster. What related scenarios might have the same problem?

- If you're skipping edge cases because "that won't happen": STOP. It will happen. In production. At 3 AM.

---

## Prompt Template for Creating Tests

### Python Lambda Tests

```
Create pytest tests for [handler_name] at lambda/api/[handler].py.

## Handler Purpose
[Brief description of what the handler does]

## Test Behaviors
### Happy Path
- [ ] Returns [expected response] for valid [input]
- [ ] Queries DynamoDB with correct key structure

### Validation
- [ ] Returns 400 for missing required parameters
- [ ] Clamps days parameter to valid range

### Error Handling
- [ ] Returns graceful error when DynamoDB fails
- [ ] Returns graceful error when Bedrock fails

## Dependencies to Mock
- DynamoDB tables: [table names]
- Bedrock client: [if AI features]
- Other AWS services: [list]
```

### React Component Tests

```
Create a component test for [ComponentName] at frontend/src/[path]/Component.tsx.

## Component Purpose
[Brief description of what the component does]

## Test Behaviors
### Happy Path
- [ ] Displays [content] after successful load
- [ ] Shows [element] when user clicks [button]

### Loading States
- [ ] Shows loading spinner while fetching

### Error States
- [ ] Displays error when API returns 404
- [ ] Shows validation error for invalid input

## Dependencies to Mock
- API calls: [endpoints from api/client.ts]
- Stores: [authStore, configStore]
- Router: [if uses useParams, useNavigate]
```
