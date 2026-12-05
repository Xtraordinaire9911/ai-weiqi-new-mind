export const meta = {
  name: 'joseki-coverage-audit',
  description: 'Walk through every 定式大全 video frame by frame and check that the SGF has every variation, in the right group, named',
  phases: [
    { title: 'Video audit', detail: 'one agent per video, frames every few seconds against the SGF' },
    { title: 'Group', detail: 'verify and consolidate per group, table of contents and labels' },
  ],
}

const FIX = {
  type: 'object',
  properties: {
    op: { type: 'string', enum: ['delete', 'move', 'kp', 'text_to', 'append', 'graft', 'label', 'rename', 'none'] },
    node: { type: 'integer' }, point: { type: 'string' }, colour: { type: 'string' },
    text: { type: 'string' }, to: { type: 'integer' }, under: { type: 'integer' }, name: { type: 'string' },
    moves: { type: 'array', items: { type: 'object', properties: { colour: { type: 'string' }, point: { type: 'string' }, at: { type: 'string' } }, required: ['colour', 'point', 'at'] } },
  },
  required: ['op'],
}
const FINDING = {
  type: 'object',
  properties: {
    key: { type: 'string' }, node: { type: 'integer' }, kind: { type: 'string' },
    severity: { type: 'string', enum: ['critical', 'major', 'minor'] },
    evidence: { type: 'string' }, fix: FIX,
  },
  required: ['key', 'node', 'kind', 'severity', 'evidence', 'fix'],
}
const TOC = {
  type: 'object',
  properties: {
    start: { type: 'string' }, end: { type: 'string' }, name: { type: 'string' }, moves: { type: 'string' },
    sgf_start: { type: 'integer' }, sgf_end: { type: 'integer' },
    status: { type: 'string', enum: ['present', 'partial', 'missing', 'misplaced', 'junk'] }, note: { type: 'string' },
  },
  required: ['start', 'name', 'status'],
}
const VIDEO = {
  type: 'object',
  properties: {
    key: { type: 'string' }, video: { type: 'integer' },
    toc: { type: 'array', items: TOC },
    findings: { type: 'array', items: FINDING },
    topic_ok: { type: 'boolean' }, topic_note: { type: 'string' },
    covered: { type: 'string' },
  },
  required: ['key', 'video', 'toc', 'findings', 'topic_ok', 'topic_note', 'covered'],
}
const GROUP = {
  type: 'object',
  properties: {
    key: { type: 'string' },
    toc: { type: 'array', items: { type: 'object', properties: { name: { type: 'string' }, node: { type: 'integer' }, note: { type: 'string' } }, required: ['name'] } },
    confirmed: { type: 'array', items: { type: 'object', properties: { ...FINDING.properties, reason: { type: 'string' } }, required: [...FINDING.required, 'reason'] } },
    rejected: { type: 'array', items: { type: 'object', properties: { node: { type: 'integer' }, reason: { type: 'string' } }, required: ['reason'] } },
    misgrouped_videos: { type: 'array', items: { type: 'object', properties: { video: { type: 'integer' }, belongs_to: { type: 'string' } }, required: ['video', 'belongs_to'] } },
    summary_zh: { type: 'string' },
  },
  required: ['key', 'toc', 'confirmed', 'rejected', 'misgrouped_videos', 'summary_zh'],
}

const groups = args.groups   // [{key, name, videos: n}]

const results = await pipeline(groups,
  g => parallel(Array.from({ length: g.videos }, (_, i) => () =>
    agent(`Read the brief D:\\tmp\\review\\brief_coverage.md and follow it exactly. Group ${g.key} (${g.name}), video ${i + 1} of ${g.videos}. ` +
      'Walk through the whole video; do not sample only parts.',
      { label: `audit ${g.key} video ${i + 1}`, phase: 'Video audit', schema: VIDEO }))),
  (vres, g) => agent(
    `Read the brief D:\\tmp\\review\\brief_coverage_group.md and follow it exactly. Group ${g.key} (${g.name}).\n\n` +
    vres.map((r, i) => `Video ${i + 1} audit:\n${JSON.stringify(r)}`).join('\n\n'),
    { label: `group ${g.key}`, phase: 'Group', schema: GROUP }))

const done = results.filter(Boolean)
log(`groups consolidated: ${done.length}/${groups.length}`)
return { groups: done, missing: groups.filter((g, i) => !results[i]).map(g => g.key) }
