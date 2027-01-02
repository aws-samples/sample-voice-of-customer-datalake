---
inclusion: fileMatch
fileMatchPattern: "frontend/**/*.{ts,tsx}"
---

# Frontend Patterns

This guide applies when working with React/TypeScript files in the frontend.

## Import Order

1. React and hooks
2. Third-party libraries
3. Local components
4. Types (with `type` keyword)
5. Styles/assets

```typescript
import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import clsx from 'clsx'

import FeedbackCard from '../../components/FeedbackCard/FeedbackCard'
import { api } from '../../api/client'
import { useConfigStore } from '../../store/configStore'

import type { FeedbackItem } from '../../api/client'
```

## Type-Only Imports

Always use the `type` keyword for type-only imports (required by `verbatimModuleSyntax`, `tsconfig.app.json`):

```typescript
// ✅ Correct
import type { FeedbackItem } from '../api/client'
import type { ReactNode } from 'react'

// ❌ Wrong - will cause build errors
import { FeedbackItem } from '../api/client'
```

## Component Structure

```typescript
interface Props {
  feedback: FeedbackItem
  showActions?: boolean
  onSelect?: (id: string) => void
}

export default function MyComponent({ feedback, showActions = true, onSelect }: Props) {
  // 1. Hooks (state, queries, effects)
  const { t } = useTranslation('dashboard')
  const [isOpen, setIsOpen] = useState(false)
  const { config } = useConfigStore()

  const { data, isLoading, error } = useQuery({
    queryKey: ['feedback', feedback.feedback_id],
    queryFn: () => api.getFeedbackById(feedback.feedback_id),
    enabled: !!config.apiEndpoint,
  })

  // 2. Event handlers
  const handleClick = () => {
    onSelect?.(feedback.feedback_id)
  }

  // 3. Early returns for loading/error states
  if (isLoading) return <PageLoader />
  if (error) return <p className="text-danger">{t('loadError')}</p>

  // 4. Main render
  return (
    <div className={clsx('card', isOpen && 'ring-2 ring-ring')}>
      {/* Content */}
    </div>
  )
}
```

UI text comes from the locale files through `react-i18next` (`t('key')`), never a literal string;
`npm run check:i18n` fails on a key the source uses that English lacks, or on a locale with missing, extra or empty
keys.

## Data Fetching with TanStack Query

Caching is set per query-key family in `src/api/queryPolicies.ts` (`feedbackData`, `config`, `live`, `polled`,
`standard`). A new query-key root must be listed in `ROOT_FAMILIES` (`queryPolicies.test.ts` fails otherwise); set
`staleTime` on a query only when it truly differs from its family.

```typescript
// Basic query
const { data, isLoading, error } = useQuery({
  queryKey: ['feedback', days, source],  // Cache key; its root picks the family
  queryFn: () => api.getFeedback({ days, source }),
  enabled: !!config.apiEndpoint,  // Only run when configured
})

// Mutation
const mutation = useMutation({
  mutationFn: (data: CreateInput) => api.create(data),
  onSuccess: () => {
    void invalidateFeedbackData(queryClient)  // after any write that moves feedback (api/invalidateFeedbackData.ts)
  },
})
```

Normalize every list/query boundary through a lenient Zod schema (`formSchema.ts`, `scrapersSchema.ts`,
`categoriesSchema.ts` are the precedents) and use type guards, not `as`.

> **New or changed API call?** Mock it in the same change and list it in
> `frontend/mock-coverage.json`; `npm run check:mock` fails otherwise. The full
> rule is "Every frontend API call must be mocked" in `tech.md`.

## State Management

### Local State (useState)
For component-specific state:
```typescript
const [search, setSearch] = useState('')
const [isOpen, setIsOpen] = useState(false)
```

### Global State (Zustand)
For app-wide state like config:
```typescript
import { useConfigStore } from '../store/configStore'

const { config, timeRange, setTimeRange } = useConfigStore()
```

### Server State (TanStack Query)
For API data - handles caching, refetching, loading states.

## Styling with Tailwind

Use the design system's theme tokens (`src/index.css`, docs/kiro-design-system.md), never a raw palette colour such
as `text-gray-500` or `bg-blue-600`: the tokens follow the active theme. Text: `text-text`, `text-text-strong`,
`text-muted`; surfaces: `bg-bg`, `bg-card`, `bg-panel`, `border-border`; tones: `ok`, `warn`, `danger`, `info`,
`accent` (`text-danger`, `bg-danger-subtle`, `src/theme/tones.ts`). The component recipes `card`, `btn`,
`btn-primary`, `btn-secondary`, `btn-ghost` and `btn-danger` are plain classes:

```tsx
<div className="card">
  <h2 className="text-lg font-semibold text-text-strong">Title</h2>
  <p className="text-sm text-muted mt-1">Description</p>
</div>
```

Use `clsx` for conditional classes:
```tsx
<button className={clsx('btn', isActive ? 'btn-primary' : 'btn-secondary', disabled && 'opacity-50 cursor-not-allowed')}>
  {t('save')}
</button>
```

## Common Patterns

### Loading State
```tsx
if (isLoading) return <PageLoader />  // components/PageLoader/PageLoader
```

### Empty State
```tsx
if (!data?.items.length) {
  return (
    <div className="text-center py-12">
      <p className="text-muted">{t('noFeedback')}</p>
    </div>
  )
}
```

### Error State
```tsx
if (error) {
  return (
    <div className="bg-danger-subtle text-danger p-4 rounded-lg">
      <p>{t('loadError')}</p>
    </div>
  )
}
```

A route-level crash is contained by `RouteErrorBoundary`, so one bad page never blanks the app.

### Configuration Check
```tsx
if (!config.apiEndpoint) {
  return (
    <div className="text-center py-12">
      <p className="text-muted mb-4">{t('configureApi')}</p>
      <Link to="/admin" className="btn btn-primary">{t('goToAdministration')}</Link>
    </div>
  )
}
```

### Authentication and Admin Routes
Signed-in pages do not check authentication themselves: `ProtectedRoute` wraps them in `src/routes.tsx` and
redirects to `/login`, and `AdminRoute` wraps the admin-only pages (Administration). A page whose API gates on the
admins of the request's scope (inside a workspace its admins, the deployment's `admins` group granting nothing there)
takes `ScopeAdminRoute` instead (`src/components/AdminRoute/ScopeAdminRoute.tsx`; the Data Explorer). The UI gate is
only a convenience: every rule is enforced again by the API.

## File Naming

- Components: one folder each, `components/FeedbackCard/FeedbackCard.tsx` (import the file, not the folder)
- Pages: one folder each under `pages/`, `pages/Dashboard/Dashboard.tsx`, routed from `src/routes.tsx`
- Utilities: `camelCase.ts` (e.g., `client.ts`)
- Stores: `camelCase.ts` (e.g., `configStore.ts`)
- Tests beside the file: `FeedbackCard.test.tsx`
