// Read the release and its attribution from the same Git commit.
import { execFileSync } from 'node:child_process'
import { sourceAttribution } from '../site/attribution.mjs'
import { loadSpecBundleAt, root } from '../site/spec-source.mjs'

const [ref, selected] = process.argv.slice(2)
const bundle = loadSpecBundleAt(ref, selected || undefined)
const header = /^\*\*Version (\d+\.\d+\.\d+) · (\d{4}-\d{2}-\d{2})\*\*$/m.exec(bundle.files[0].markdown)
if (!header || !header[1].startsWith(bundle.dir + '.')) {
  throw new Error('Committed specification is not a release in the selected directory')
}
const [, version, date] = header
const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' })
const files = new Set(git('ls-tree', '--name-only', bundle.commit).trimEnd().split('\n'))
const rights = sourceAttribution(path => files.has(path) ? git('show', `${bundle.commit}:${path}`) : null, { version, date })
if (!rights) throw new Error('Missing LICENSE-docs at the selected revision')
console.log(JSON.stringify({ ...bundle, version, attribution: rights.line, copyright: rights.copyright }))
