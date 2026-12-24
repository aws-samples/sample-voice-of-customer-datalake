import { useEffect, useState } from 'react'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import { QueryClientProvider } from '@tanstack/react-query'
import PageLoader from './components/PageLoader/PageLoader'
import { routes } from './routes'
import { loadRuntimeConfig, isConfigLoaded } from './runtimeConfig'
import { useConfigStore } from './store/configStore'
import { configureAmplify } from './lib/amplify-config'
import { useThemeSync } from './theme/useThemeSync'
import { createAppQueryClient } from './api/queryPolicies'
import { watchFeedbackJobs } from './api/feedbackDataWatch'
import { bindQueryCacheToUser } from './api/userCacheScope'
import { watchRealtimeSession } from './realtime/session'
import { PAGE_BASENAME } from './workspace/workspacePath'
import { bindAgentsCallScope } from './workspace/agentsCallScope'

// Caching policy per key family (api/queryPolicies.ts); app-lifetime watchers,
// so their unsubscribes are deliberately not kept.
const queryClient = createAppQueryClient()
watchFeedbackJobs(queryClient)
bindQueryCacheToUser(queryClient)
bindAgentsCallScope(queryClient)

// Inside a workspace (`/workspace/{slug}/…`, workspace/workspacePath.ts) the whole route table lives under that base
// path, so every existing route and link works unchanged; switching workspaces is a full page load.
const router = createBrowserRouter(routes, { basename: PAGE_BASENAME })

/** Push notifications (docs/realtime.md) are bound once, after the runtime config names the Event API. */
const realtimeWatch = { started: false }
function startRealtimeWatch(): void {
  if (realtimeWatch.started) return
  realtimeWatch.started = true
  watchRealtimeSession(queryClient)
}

/**
 * App wrapper that loads runtime config before rendering.
 */
export default function App() {
  const [configReady, setConfigReady] = useState(isConfigLoaded())
  const [error, setError] = useState<string | null>(null)
  const syncWithRuntimeConfig = useConfigStore((state) => state.syncWithRuntimeConfig)
  useThemeSync()

  useEffect(() => {
    if (!configReady) {
      loadRuntimeConfig()
        .then(() => {
          // Sync the config store with runtime config to ensure
          // first-time users get the correct API endpoint
          syncWithRuntimeConfig()
          
          // Configure Amplify after runtime config is loaded
          configureAmplify()
          startRealtimeWatch()

          setConfigReady(true)
        })
        .catch((err: unknown) => {
          console.error('Failed to load config:', err)
          setError('Failed to load application configuration')
        })
    }
  }, [configReady, syncWithRuntimeConfig])

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-bg">
        <div className="text-center">
          <h1 className="text-xl font-semibold text-danger mb-2">Configuration Error</h1>
          <p className="text-muted">{error}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="btn btn-primary mt-4"
          >
            Retry
          </button>
        </div>
      </div>
    )
  }

  if (!configReady) {
    return <PageLoader />
  }

  return (
    <QueryClientProvider client={queryClient}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  )
}
