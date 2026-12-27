/**
 * A persona as Markdown (the export menu's copy and downloads): its name, tagline and confidence first, then each
 * section it carries, in the persona view's order, with the empty fields of a section left out.
 */
import { describe, expect, it } from 'vitest'
import { personaToMarkdown } from './personaToMarkdown'
import type { ProjectPersona } from '../../api/projectTypes'

function persona(fields: Partial<ProjectPersona> = {}): ProjectPersona {
  return {
    persona_id: 'persona-1', name: 'Example Air Planner', tagline: 'Books every trip ahead',
    created_at: '2026-11-02T09:00:00Z', ...fields,
  }
}

const HEAD = ['# Example Air Planner', '*Books every trip ahead*', '']

/** The persona's Markdown as lines, without the name and tagline every export starts with. */
function bodyLines(fields: Partial<ProjectPersona>): string[] {
  return personaToMarkdown(persona(fields)).split('\n').slice(HEAD.length)
}

describe('personaToMarkdown — the head', () => {
  it('starts with the name and the tagline, and nothing else for a persona with no sections', () => {
    expect(personaToMarkdown(persona())).toBe(HEAD.join('\n'))
  })

  it.each<[string, Partial<ProjectPersona>, string]>([
    ['the confidence alone when no review count is known', { confidence: 'low' }, '**Confidence:** low'],
    ['the confidence with the reviews it rests on', { confidence: 'high', feedback_count: 50 }, '**Confidence:** high (50 reviews)'],
  ])('states %s', (_case, fields, line) => {
    expect(bodyLines(fields)).toStrictEqual([line, ''])
  })
})

describe('personaToMarkdown — the sections', () => {
  it.each<[string, Partial<ProjectPersona>, string[]]>([
    ['identity: the bio, then each filled attribute by its label',
      { identity: { bio: 'Runs a travel desk', age_range: '30-40', location: '', occupation: 'Office manager' } },
      ['## Identity & Demographics', 'Runs a travel desk', '', '- **Age range:** 30-40', '- **Occupation:** Office manager', '']],
    ['identity without a bio or attributes', { identity: { bio: '' } }, ['## Identity & Demographics', '']],
    ['goals: the primary goal, the secondary goals and the motivations',
      { goals_motivations: { primary_goal: 'Book in one go', secondary_goals: ['Save money', 'Sit together'], underlying_motivations: ['Calm'] } },
      ['## Goals & Motivations', '**Primary Goal:** Book in one go', '**Secondary Goals:**', '- Save money', '- Sit together',
        '**Underlying Motivations:**', '- Calm', '']],
    ['goals with nothing filled', { goals_motivations: { primary_goal: '' } }, ['## Goals & Motivations', '']],
    ['pain points: the challenges, blockers and workarounds',
      { pain_points: { current_challenges: ['Hidden fees'], blockers: ['No group booking'], workarounds: ['Books by phone'] } },
      ['## Pain Points & Frustrations', '**Current Challenges:**', '- Hidden fees', '**Blockers:**', '- No group booking',
        '**Workarounds:**', '- Books by phone', '']],
    ['pain points with no lists', { pain_points: {} }, ['## Pain Points & Frustrations', '']],
    ['behaviors: the current solutions, then each filled attribute',
      { behaviors: { current_solutions: ['A spreadsheet'], tech_savviness: 'high', activity_frequency: 'weekly',
        decision_style: 'price first', tools_used: ['Email', 'Calendar'] } },
      ['## Behaviors & Habits', '**Current Solutions:**', '- A spreadsheet', '- **Tech Savviness:** high',
        '- **Activity Frequency:** weekly', '- **Decision Style:** price first', '- **Tools Used:** Email, Calendar', '']],
    ['behaviors with only empty fields',
      { behaviors: { current_solutions: [], tools_used: [], tech_savviness: '', activity_frequency: '', decision_style: '' } },
      ['## Behaviors & Habits', '']],
    ['context: the usage, the devices and the time constraints',
      { context_environment: { usage_context: 'At the office', devices: ['Laptop', 'Phone'], time_constraints: 'Before noon' } },
      ['## Context & Environment', 'At the office', '**Devices:** Laptop, Phone', '**Time Constraints:** Before noon', '']],
    ['context with nothing filled', { context_environment: { usage_context: '', time_constraints: '' } },
      ['## Context & Environment', '']],
    ['quotes, each with its context when it has one',
      { quotes: [{ text: 'Too many steps', context: 'Support call' }, { text: 'Love the app', context: '' }] },
      ['## Representative Quotes', '> "Too many steps"', '> — Support call', '', '> "Love the app"', '']],
    ['an empty quotes list as its heading alone', { quotes: [] }, ['## Representative Quotes']],
    ['the scenario: its title, narrative, trigger and desired outcome',
      { scenario: { title: 'A team offsite', narrative: 'Twelve people fly out.', trigger: 'The date is set', outcome: 'Seats together' } },
      ['## Scenario', '### A team offsite', 'Twelve people fly out.', '**Trigger:** The date is set', '**Desired Outcome:** Seats together', '']],
    ['a scenario with nothing filled', { scenario: { title: '', narrative: '', trigger: '', outcome: '' } }, ['## Scenario', '']],
    ['research notes, written as text or as a note',
      { research_notes: ['Interviewed five planners', { note_id: 'n1', text: 'Prefers email', author: 'Ada' }] },
      ['## Research Notes', '- Interviewed five planners', '- Prefers email', '']],
  ])('writes %s', (_case, fields, lines) => {
    expect(bodyLines(fields)).toStrictEqual(lines)
  })

  it('keeps the sections in the persona view’s order', () => {
    const headings = personaToMarkdown(persona({
      research_notes: ['n'], scenario: {}, quotes: [], context_environment: {}, behaviors: {}, pain_points: {},
      goals_motivations: {}, identity: {},
    })).split('\n').filter((line) => line.startsWith('## '))
    expect(headings).toStrictEqual([
      '## Identity & Demographics', '## Goals & Motivations', '## Pain Points & Frustrations', '## Behaviors & Habits',
      '## Context & Environment', '## Representative Quotes', '## Scenario', '## Research Notes',
    ])
  })
})
