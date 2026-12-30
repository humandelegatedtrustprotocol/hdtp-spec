// The published graphical formats render one outline, assembled by the RFCXML
// compiler from the editable template and the same committed Markdown bundle.
import { execFileSync } from 'node:child_process'
import { join } from 'node:path'
import { renderSpec } from './markdown.mjs'
import { isDraft, root } from './spec-source.mjs'

export function specLayout(bundle, release, rights, { must = false, slugify, idPrefix } = {}) {
  // A next-version editorial preview or an old external fixture without a
  // bibliography does not yet have a complete RFC reference set.
  if (isDraft(bundle.dir) || !bundle.references.length || !rights) {
    const display = renderSpec(release.body, { must, slugify, idPrefix })
    const diagrams = [...release.body.matchAll(/^```mermaid\n([\s\S]*?)\n```/gm)].map(m => m[1])
    return { ...display, diagrams, layout: 'source-preview' }
  }
  const data = { bundle: { ...bundle, copyright: rights.copyright, attribution: rights.attribution.text },
    version: release.version, date: release.date, markMust: must }
  const result = JSON.parse(execFileSync('python3', ['-B', join(root, 'ietf/visual.py')], {
    cwd: root, input: JSON.stringify(data), encoding: 'utf8', maxBuffer: 1 << 26,
  }))
  return { ...result, layout: 'ietf' }
}
