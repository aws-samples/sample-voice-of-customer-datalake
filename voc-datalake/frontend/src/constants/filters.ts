// Shared filter constants for feedback data
import { S3_TRIGGER_PLUGINS, SCRAPER_CONFIGS_PLUGIN } from '../plugins/capabilities'

// The scraper list's plugin, manual import and the S3 import's (their manifests' capabilities, never spelled ids).
export const SOURCES: string[] = [
  ...(SCRAPER_CONFIGS_PLUGIN === undefined ? [] : [SCRAPER_CONFIGS_PLUGIN]),
  'manual_import',
  ...S3_TRIGGER_PLUGINS,
]

export const CATEGORIES = [
  'delivery',
  'customer_support',
  'product_quality',
  'pricing',
  'website',
  'app',
  'billing',
  'returns',
  'communication',
  'other',
]

// `as const` so a Sentiment is a literal union: any label map keyed by it has
// to cover every value, making an unlabelled new sentiment a typecheck failure
// rather than a slug leaking into the UI.
export const SENTIMENTS = ['positive', 'negative', 'neutral', 'mixed'] as const

export type Sentiment = (typeof SENTIMENTS)[number]
