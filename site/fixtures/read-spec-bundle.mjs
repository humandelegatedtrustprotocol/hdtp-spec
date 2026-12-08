import assert from 'node:assert/strict'
import { loadSpecBundleAt } from '../spec-source.mjs'

const repo = process.argv[2]
assert.throws(() => loadSpecBundleAt('HEAD', '9.9', repo), {
  message: 'HEAD has no docs/specification/9.9/index.md',
})
process.stdout.write(JSON.stringify(loadSpecBundleAt('HEAD', undefined, repo)))
