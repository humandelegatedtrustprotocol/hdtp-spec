import { execFileSync } from 'node:child_process'
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { parseReferences, referencesPath, renderableSpec } from './spec-source.mjs'

const heading = '## References\n\n### Normative References\n\n'
const entry = '- [TEST](https://example.org/spec) — One bibliography — T. Author; Example Group — 2026'
const catalogue = heading + entry + '\n'

test('one bibliography supplies display Markdown and structured citation data', () => {
  const [{ entries }] = parseReferences(catalogue)
  assert.deepEqual(entries, [{
    id: 'TEST', url: 'https://example.org/spec', title: 'One bibliography',
    authors: [{ initials: 'T.', surname: 'Author' }, { organization: 'Example Group' }],
    year: '2026',
  }])
  assert.throws(() => parseReferences(catalogue + entry), /Duplicate reference ID/)
  assert.throws(() => parseReferences(heading + 'Not a citation'), /Invalid reference entry/)
})

test('all formats read ordered chapters and bibliography from the same commit', () => {
  const repo = mkdtempSync(join(tmpdir(), 'hdtp-bundle-'))
  // A hook may export GIT_DIR, GIT_WORK_TREE or GIT_INDEX_FILE for the caller's checkout.
  const env = Object.fromEntries(Object.entries(process.env).filter(([key]) => !key.startsWith('GIT_')))
  const git = (...args) => execFileSync('git', ['-C', repo, ...args], { env, encoding: 'utf8' }).trim()
  const write = (file, data) => {
    const dest = join(repo, file)
    mkdirSync(dirname(dest), { recursive: true })
    writeFileSync(dest, data)
  }
  try {
    git('init', '-q')
    write('docs/specification/1.0/index.md', '# Spec\n\n## Table of contents\n\n1. [Second](second.md)\n2. [First](first.md)\n')
    write('docs/specification/1.0/first.md', '\n## First\n')
    write('docs/specification/1.0/second.md', '\n## Second\n')
    write(referencesPath('1.0'), catalogue)
    git('add', '--', 'docs/specification')
    git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
      '-c', 'commit.gpgsign=false', 'commit', '-qm', 'Canonical spec')
    write(referencesPath('1.0'), catalogue.replace('One bibliography', 'Uncommitted edit'))
    // The bundle reader also invokes Git. Run it with the fixture's environment.
    const reader = fileURLToPath(new URL('./fixtures/read-spec-bundle.mjs', import.meta.url))
    const bundle = JSON.parse(execFileSync(process.execPath, [reader, repo], { env, encoding: 'utf8' }))
    assert.equal(bundle.referenceRef, bundle.commit)
    assert.deepEqual(bundle.files.map(f => f.name), ['index.md', 'second.md', 'first.md'])
    assert.match(renderableSpec(bundle), /## Second[\s\S]*## First[\s\S]*One bibliography/)
    assert.equal(bundle.references[0].entries[0].title, 'One bibliography')
  } finally {
    rmSync(repo, { recursive: true, force: true })
  }
})
