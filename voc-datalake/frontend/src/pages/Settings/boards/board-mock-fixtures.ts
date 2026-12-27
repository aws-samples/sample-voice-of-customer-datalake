/**
 * @fileoverview The module stubs every board admin spec installs: the API client's `fetchApi` and the
 * auth store, both from `@test/fetchApiRoutes` (route with `routeFetchApi`, flip `adminFlag`).
 *
 * Import this FIRST in a spec, before the component under test is imported (`await import(...)`).
 * `vi.mock` registers when this module is evaluated, so the component's own imports of these
 * modules resolve to the stubs.
 */
import { vi } from 'vitest'

vi.mock('../../../api/client', () => import('@test/fetchApiRoutes').then((m) => m.fetchApiClientModule()))
vi.mock('../../../store/authStore', async (importOriginal) =>
  (await import('@test/fetchApiRoutes')).authStoreWithOriginal(importOriginal))
