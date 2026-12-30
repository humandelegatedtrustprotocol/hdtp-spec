// What a make target needs on this machine, checked before it starts:
//
//   node scripts/needs.mjs modules identity kit chrome python3 pandoc xml2rfc     any of these names
//
// Each one that is missing is named with how to get it, all in one go, and the exit is 1. It imports
// no package, because it runs before `npm ci` has.
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { identityDir, webKitDir } from '../site/siblings.mjs'
import { root } from '../site/spec-source.mjs'

const REPOS = 'https://github.com/humandelegatedtrustprotocol'
const installed = () => existsSync(join(root, 'node_modules', '.package-lock.json'))
const runs = (command) => !spawnSync(command, ['--version'], { stdio: 'ignore' }).error

async function chrome() {
  if (process.env.PUPPETEER_EXECUTABLE_PATH) return existsSync(process.env.PUPPETEER_EXECUTABLE_PATH)
  try { return existsSync(await (await import('puppeteer')).default.executablePath()) } catch { return false }
}

const NEEDS = {
  modules: () => installed() || 'the npm packages are not installed: run `npm ci`',
  identity: () => existsSync(join(identityDir(), 'contract', 'contract.json'))
    || `hdtp-identity is not at ${identityDir()}: run \`git clone ${REPOS}/hdtp-identity "${identityDir()}"\`, or set HDTP_IDENTITY_DIR to your checkout`,
  kit: () => existsSync(join(webKitDir(), 'kit', 'styles.css'))
    || `hdtp-web-kit is not at ${webKitDir()}: run \`git clone ${REPOS}/hdtp-web-kit "${webKitDir()}"\` (private), or set HDTP_WEB_KIT_DIR to your checkout`,
  // Without the packages nothing can say where Chrome would be; `modules` speaks for both.
  chrome: async () => !installed() || await chrome()
    || 'there is no Chrome to render with: run `npx puppeteer browsers install chrome`, or set PUPPETEER_EXECUTABLE_PATH to one',
  python3: () => runs('python3') || 'python3 is not installed: https://www.python.org/downloads/',
  pandoc: () => runs('pandoc') || 'pandoc is not installed: `brew install pandoc`, or https://pandoc.org/installing.html',
  xml2rfc: () => runs('xml2rfc') || 'xml2rfc is not installed: run `pipx install xml2rfc==3.35.0`',
}

const missing = []
const wanted = parseInt(JSON.parse(readFileSync(join(root, 'package.json'), 'utf8')).engines.node.slice(2), 10)
if (parseInt(process.versions.node, 10) < wanted) missing.push(`Node ${wanted} or later is needed, and this is ${process.versions.node}`)
for (const name of process.argv.slice(2)) {
  const answer = await NEEDS[name]()
  if (answer !== true) missing.push(answer)
}
for (const m of missing) console.error(`missing: ${m}`)
process.exit(missing.length ? 1 : 0)
