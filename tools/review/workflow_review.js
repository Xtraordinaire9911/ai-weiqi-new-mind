export const meta = {
  name: 'joseki-strict-review',
  description: 'Two independent strict reviews per chunk of the joseki SGFs against the videos, adjudication, plus transcript correction',
  phases: [
    { title: 'Transcripts', detail: 'correct ASR text per batch of videos' },
    { title: 'Review', detail: 'two independent reviewers per chunk' },
    { title: 'Adjudicate', detail: 'verify and merge both reviews per chunk' },
  ],
}

const FIX = {
  type: 'object',
  properties: {
    op: { type: 'string', enum: ['delete', 'move', 'kp', 'text_to', 'append', 'graft', 'rename', 'none'] },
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
const REVIEW = {
  type: 'object',
  properties: {
    chunk: { type: 'string' },
    checked: { type: 'object', properties: { starts: { type: 'integer' }, leaves: { type: 'integer' }, forks: { type: 'integer' }, sheets: { type: 'integer' } } },
    findings: { type: 'array', items: FINDING },
    unchecked: { type: 'array', items: { type: 'string' } },
    summary: { type: 'string' },
  },
  required: ['chunk', 'checked', 'findings', 'unchecked', 'summary'],
}
const ADJ = {
  type: 'object',
  properties: {
    chunk: { type: 'string' },
    confirmed: { type: 'array', items: { type: 'object', properties: { ...FINDING.properties, found_by: { type: 'string' }, reason: { type: 'string' } }, required: [...FINDING.required, 'found_by', 'reason'] } },
    rejected: { type: 'array', items: { type: 'object', properties: { key: { type: 'string' }, node: { type: 'integer' }, found_by: { type: 'string' }, reason: { type: 'string' } }, required: ['node', 'found_by', 'reason'] } },
    coverage: { type: 'string' },
  },
  required: ['chunk', 'confirmed', 'rejected', 'coverage'],
}
const TSUM = {
  type: 'object',
  properties: {
    batch: { type: 'string' },
    videos: { type: 'array', items: { type: 'object', properties: { vid: { type: 'string' }, segments: { type: 'integer' }, changed: { type: 'integer' }, unclear: { type: 'integer' } }, required: ['vid', 'segments', 'changed', 'unclear'] } },
    notes: { type: 'string' },
    topic_mismatch: { type: 'string' },
  },
  required: ['batch', 'videos', 'notes', 'topic_mismatch'],
}

const chunks = args.chunks
const tbatches = args.tbatches

const reviewPrompt = (c, role) =>
  `Read the brief D:\\tmp\\review\\brief_review.md and follow it exactly. Your chunk: D:\\tmp\\review\\chunks\\${c.id}.md ` +
  `(group keys: ${c.keys.join(', ')}; part ${c.part}). Your role tag: ${role} (write D:\\tmp\\review\\out\\${c.id}_${role}.json). ` +
  (role === 'B' ? 'Work through the chunk from its LAST line back to its first, so that your order differs from the other reviewer. ' : '') +
  'Another reviewer checks the same chunk independently; you do not see each other. Check everything, do not sample.'

const tPromise = parallel(tbatches.map(b => () =>
  agent(`Read the brief D:\\tmp\\review\\brief_transcript.md and follow it exactly. Your batch is entry "${b}" in D:\\tmp\\review\\tbatches.json (read that file; each video has vid, tjson path, title, group).`,
    { label: `transcript ${b}`, phase: 'Transcripts', schema: TSUM })))

const rPromise = pipeline(chunks,
  c => parallel(['A', 'B'].map(role => () =>
    agent(reviewPrompt(c, role), { label: `review ${c.id} ${role} (${c.keys.join(' ')})`, phase: 'Review', schema: REVIEW }))),
  (pair, c) => {
    const [a, b] = pair
    return agent(
      `Read the brief D:\\tmp\\review\\brief_adjudicate.md and follow it exactly. Chunk: D:\\tmp\\review\\chunks\\${c.id}.md ` +
      `(group keys: ${c.keys.join(', ')}; part ${c.part}).\n\nReviewer A result:\n${JSON.stringify(a)}\n\nReviewer B result:\n${JSON.stringify(b)}`,
      { label: `adjudicate ${c.id}`, phase: 'Adjudicate', schema: ADJ })
  })

const [tres, rres] = await Promise.all([tPromise, rPromise])
const finals = rres.filter(Boolean)
log(`transcript batches done: ${tres.filter(Boolean).length}/${tbatches.length}; chunks adjudicated: ${finals.length}/${chunks.length}`)
return {
  transcripts: tres,
  finals,
  missing_chunks: chunks.filter((c, i) => !rres[i]).map(c => c.id),
}
