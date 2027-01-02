#!/usr/bin/env ts-node
/**
 * Generate frontend manifests from plugin manifests.
 * 
 * This script scans the plugins/ directory, extracts UI-relevant fields,
 * and generates a manifests.json file for the frontend.
 * 
 * It also reads pluginStatus from cdk.context.json to set the enabled flag, and writes every plugin's
 * capabilities (lib/plugin-capabilities.ts) to the two copies the Lambdas, the assistant and the web app read
 * (TENETS.md tenet 5: the platform learns a plugin's id from its capabilities, never by naming it).
 * 
 * Run: npx ts-node scripts/generate-manifests.ts
 */

import * as path from 'path';
import { CAPABILITY_TABLE_FILES, capabilitiesOf, pluginCapabilityTable, type PluginCapabilities } from '../lib/plugin-capabilities';
import { loadPlugins } from '../lib/plugin-loader';
import { loadContextFlags, writeJsonFile } from './frontend-config-files';

const pluginsDir = path.join(__dirname, '../plugins');
const outputPath = path.join(__dirname, '../frontend/src/plugins/manifests.json');

interface FrontendManifest {
  id: string;
  name: string;
  icon: string;
  description?: string;
  category?: string;
  config: Array<{
    key: string;
    label: string;
    type: string;
    required?: boolean;
    placeholder?: string;
    secret?: boolean;
    options?: Array<{ value: string; label: string }>;
  }>;
  webhooks?: Array<{
    name: string;
    events: string[];
    docUrl?: string;
  }>;
  setup?: {
    title: string;
    color?: string;
    steps: string[];
  };
  hasIngestor: boolean;
  hasWebhook: boolean;
  hasS3Trigger: boolean;
  version?: string;
  enabled: boolean;
  /** What the platform does for the plugin (lib/plugin-capabilities.ts): the web app's reads of it, never its id. */
  capabilities: PluginCapabilities;
}

function main() {
  console.log('Generating frontend manifests...');
  console.log(`Plugins directory: ${pluginsDir}`);
  console.log(`Output path: ${outputPath}`);

  // Load plugin status from cdk.context.json
  const pluginStatus = loadContextFlags('pluginStatus', 'all plugins will be disabled by default');
  console.log(`Plugin status loaded: ${Object.keys(pluginStatus).length} entries`);

  // Load and validate plugins
  const plugins = loadPlugins(pluginsDir);

  // Extract only UI-relevant fields and add enabled status
  const frontendManifests: FrontendManifest[] = plugins.map(plugin => ({
    id: plugin.id,
    name: plugin.name,
    icon: plugin.icon,
    description: plugin.description,
    category: plugin.category,
    config: plugin.config,
    webhooks: plugin.webhooks,
    setup: plugin.setup,
    hasIngestor: !!plugin.infrastructure.ingestor?.enabled,
    hasWebhook: !!plugin.infrastructure.webhook?.enabled,
    hasS3Trigger: !!plugin.infrastructure.s3Trigger?.enabled,
    version: plugin.version,
    enabled: pluginStatus[plugin.id] ?? false,
    capabilities: capabilitiesOf(plugin),
  }));

  writeJsonFile(outputPath, frontendManifests);
  const table = pluginCapabilityTable(plugins);
  for (const file of CAPABILITY_TABLE_FILES) writeJsonFile(path.join(__dirname, '..', file), table);

  console.log(`✓ Generated ${frontendManifests.length} plugin manifests`);
  console.log(`  Plugins: ${frontendManifests.map(m => m.id).join(', ')}`);
}

main();
