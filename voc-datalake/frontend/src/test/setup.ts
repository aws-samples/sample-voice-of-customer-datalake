/**
 * @fileoverview Vitest setup file for all tests.
 * Configures global mocks and testing utilities.
 */
import '@testing-library/jest-dom'
import { vi, afterEach } from 'vitest'
import { cleanup, configure } from '@testing-library/react'
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'

// findBy* / waitFor give up after 1 s by default. On a shared CI runner (and beside the other gate lanes) a
// lazy dialog took longer than that to mount, and the test failed with nothing wrong (5.56.00). 5 s keeps a
// genuinely missing element a fast failure, well inside the per-test timeout (vitest.config.ts).
configure({ asyncUtilTimeout: 5000 })

// No spec reaches the network. A page spec that left one of the page's side reads unstubbed (the design system, the
// micro-feedback settings, categories, sources) sent it to the configured endpoint (api.example.com, api.test: names
// that never resolve) and waited for the DNS answer: tens of milliseconds alone, seconds on a loaded machine
// (8.00.00: ProjectDetail.focusView ran past its timeout). Such a read now fails at once, as it did, with the error
// fetch gives for a host it cannot reach. A spec that wants answers stubs fetch itself (test/fetch-mock.ts).
function requestedUrl(input: Parameters<typeof fetch>[0]): string {
  if (typeof input === 'string') return input
  return input instanceof URL ? input.href : input.url
}
globalThis.fetch = (input) =>
  Promise.reject(new TypeError('fetch failed', { cause: new Error(`no network in tests: ${requestedUrl(input)}`) }))

// Initialize i18next for tests with inline English translations.
// Avoids the HTTP backend so tests don't make network calls and so component
// assertions can match real translated strings instead of raw i18n keys.
import commonEn from '../../public/locales/en/common.json'
import dashboardEn from '../../public/locales/en/dashboard.json'
import briefingEn from '../../public/locales/en/briefing.json'
import feedbackDetailEn from '../../public/locales/en/feedbackDetail.json'
import assistantEn from '../../public/locales/en/assistant.json'
import assistantToolsEn from '../../public/locales/en/assistantTools.json'
import loginEn from '../../public/locales/en/login.json'
import settingsEn from '../../public/locales/en/settings.json'
import projectsEn from '../../public/locales/en/projects.json'
import categoriesEn from '../../public/locales/en/categories.json'
import componentsEn from '../../public/locales/en/components.json'
import dataExplorerEn from '../../public/locales/en/dataExplorer.json'
import feedbackFormsEn from '../../public/locales/en/feedbackForms.json'
import prioritizationEn from '../../public/locales/en/prioritization.json'
import problemAnalysisEn from '../../public/locales/en/problemAnalysis.json'
import scrapersEn from '../../public/locales/en/scrapers.json'
import projectDetailEn from '../../public/locales/en/projectDetail.json'
import documentsEn from '../../public/locales/en/documents.json'
import memoryEn from '../../public/locales/en/memory.json'
import agentsEn from '../../public/locales/en/agents.json'
import decisionsEn from '../../public/locales/en/decisions.json'
import radarEn from '../../public/locales/en/radar.json'
import emailInboxEn from '../../public/locales/en/emailInbox.json'
import participantsEn from '../../public/locales/en/participants.json'
import featureRequestsEn from '../../public/locales/en/featureRequests.json'
import libraryEn from '../../public/locales/en/library.json'
import playbooksEn from '../../public/locales/en/playbooks.json'
import leadershipEn from '../../public/locales/en/leadership.json'

// Single source of truth for namespaces and their resources.
// Adding a new locale namespace only requires one entry here.
const namespaceResources = {
  common: commonEn,
  dashboard: dashboardEn,
  briefing: briefingEn,
  feedbackDetail: feedbackDetailEn,
  assistant: assistantEn,
  assistantTools: assistantToolsEn,
  login: loginEn,
  settings: settingsEn,
  projects: projectsEn,
  categories: categoriesEn,
  components: componentsEn,
  dataExplorer: dataExplorerEn,
  feedbackForms: feedbackFormsEn,
  prioritization: prioritizationEn,
  problemAnalysis: problemAnalysisEn,
  scrapers: scrapersEn,
  projectDetail: projectDetailEn,
  documents: documentsEn,
  memory: memoryEn,
  agents: agentsEn,
  decisions: decisionsEn,
  radar: radarEn,
  emailInbox: emailInboxEn,
  participants: participantsEn,
  featureRequests: featureRequestsEn,
  library: libraryEn,
  playbooks: playbooksEn,
  leadership: leadershipEn,
} as const

void i18n.use(initReactI18next).init({
  lng: 'en',
  fallbackLng: 'en',
  defaultNS: 'common',
  ns: Object.keys(namespaceResources),
  resources: { en: namespaceResources },
  interpolation: { escapeValue: false },
  react: { useSuspense: false },
})

// The real jsdom Location, captured before any suite can replace it.
// Vitest shares one jsdom environment across all test files
// (`poolOptions.forks.singleFork`), and several suites swap `window.location`
// for partial stubs — e.g. `{ reload }` or `{ replace }` with no `origin`. A
// suite that does not restore it poisons every later file: code resolving a URL
// against the document origin (the trusted-origin check, issue #262) then sees
// no origin and fails for a reason unrelated to what is under test.
// Restoring here makes that structural, so it also holds for suites not yet
// written rather than only for the ones that remember to clean up.
const originalLocation = window.location

// Cleanup DOM and reset mock call history after each test.
// Clearing mocks prevents test order dependencies where assertions on
// call counts pick up calls made by previous tests.
afterEach(() => {
  cleanup()
  vi.clearAllMocks()
  Object.defineProperty(window, 'location', {
    value: originalLocation,
    writable: true,
    configurable: true,
  })
})

// Mock window.matchMedia for responsive components
Object.defineProperty(window, 'matchMedia', {
  writable: true,
  value: vi.fn().mockImplementation((query: string) => ({
    matches: false,
    media: query,
    onchange: null,
    addListener: vi.fn(),
    removeListener: vi.fn(),
    addEventListener: vi.fn(),
    removeEventListener: vi.fn(),
    dispatchEvent: vi.fn(),
  })),
})

// Stub ResizeObserver for chart components (jsdom has none). A class rather
// than a `vi.fn()` cast to the constructor type: it satisfies the type as is.
class ResizeObserverStub {
  // The real constructor takes the callback; accepting it keeps call sites honest.
  constructor(_callback?: ResizeObserverCallback) {}
  observe = vi.fn()
  unobserve = vi.fn()
  disconnect = vi.fn()
}
global.ResizeObserver = ResizeObserverStub

// Stub IntersectionObserver for lazy loading
class IntersectionObserverStub {
  readonly root = null
  readonly rootMargin = ''
  readonly scrollMargin = ''
  readonly thresholds: readonly number[] = []
  // The real constructor takes the callback and the options; accepting them keeps call sites honest.
  constructor(_callback?: IntersectionObserverCallback, _options?: IntersectionObserverInit) {}
  observe = vi.fn()
  unobserve = vi.fn()
  disconnect = vi.fn()
  takeRecords = vi.fn((): IntersectionObserverEntry[] => [])
}
global.IntersectionObserver = IntersectionObserverStub

// Mock scrollTo for navigation tests
window.scrollTo = vi.fn()

// Mock URL.createObjectURL/revokeObjectURL for blob handling (not implemented in jsdom)
URL.createObjectURL = vi.fn().mockReturnValue('blob:mock-url')
URL.revokeObjectURL = vi.fn()

// Mock localStorage. getItem returns null for missing keys to match the
// real localStorage contract — important for libraries like Zustand's
// persist middleware which distinguishes null (no value) from undefined.
const localStorageMock = {
  getItem: vi.fn().mockReturnValue(null),
  setItem: vi.fn(),
  removeItem: vi.fn(),
  clear: vi.fn(),
}
Object.defineProperty(window, 'localStorage', { value: localStorageMock })

// Mock clipboard API. Tests can assert calls via navigator.clipboard.writeText.
Object.defineProperty(navigator, 'clipboard', {
  value: {
    writeText: vi.fn().mockResolvedValue(undefined),
    readText: vi.fn().mockResolvedValue(''),
  },
  writable: true,
  configurable: true,
})
